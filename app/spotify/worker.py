"""Runs Spotify requests on a background thread so the video never waits on them."""

import logging
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Dict, Optional

from app.spotify.client import SpotifyClient


logger = logging.getLogger(__name__)


@dataclass
class _Command:
    """A Spotify command waiting to be sent."""
    run: Callable[[SpotifyClient], bool]
    on_success: Optional[Callable[[], None]]
    volume: Optional[int]
    submitted_at: float = field(default_factory=time.monotonic)


class SpotifyWorker:
    """
    Sends commands to Spotify and polls playback state on one background thread.

    Once started, the client should only be used through this worker.
    """

    # How soon to refresh playback state after a command that may change it
    REFRESH_SECONDS = 0.5

    # Commands older than this are dropped, so gestures made while Spotify was
    # unresponsive or rate limiting don't all fire at once later
    MAX_COMMAND_AGE_SECONDS = 5.0

    # Spotify can keep reporting the old volume briefly after a change
    VOLUME_SETTLE_SECONDS = 2.0

    def __init__(self, client: SpotifyClient, poll_interval: float = 1.5):
        """
        Initialize worker.

        Args:
            client: Authenticated Spotify client
            poll_interval: Seconds between playback state requests
        """
        self.client = client
        self.poll_interval = poll_interval

        self._condition = threading.Condition()
        self._pending: Deque[_Command] = deque()
        self._stopping = False
        self._thread: Optional[threading.Thread] = None

        self._track_info: Optional[Dict[str, str]] = None
        self._volume: Optional[int] = None
        self._volume_set_at: Optional[float] = None

    @property
    def track_info(self) -> Optional[Dict[str, str]]:
        """Most recently fetched track info, or None if nothing is playing."""
        return self._track_info

    @property
    def volume(self) -> Optional[int]:
        """Device volume (0-100), or None if unknown."""
        return self._volume

    def start(self) -> None:
        """Start the background thread."""
        self._thread = threading.Thread(target=self._run, name="spotify", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        """
        Stop the background thread.

        Args:
            timeout: Seconds to wait for a request in progress. The thread is a
                daemon, so it can't keep the app open past this.
        """
        with self._condition:
            self._stopping = True
            self._condition.notify()
        if self._thread:
            self._thread.join(timeout)

    def submit(
        self,
        run: Callable[[SpotifyClient], bool],
        on_success: Optional[Callable[[], None]] = None,
        volume: Optional[int] = None
    ) -> None:
        """
        Queue a command and return immediately.

        Args:
            run: Function that sends the command and returns True on success
            on_success: Called on the background thread if the command succeeds
            volume: The level this command sets, if it sets the volume. It
                replaces volume commands still waiting, since only the newest
                level matters.
        """
        with self._condition:
            if volume is not None:
                self._pending = deque(c for c in self._pending if c.volume is None)
                self._volume = volume
                self._volume_set_at = time.monotonic()
            self._pending.append(_Command(run, on_success, volume))
            self._condition.notify()

    def _run(self) -> None:
        """Send commands as they arrive, and poll in between."""
        next_poll = time.monotonic()
        while True:
            with self._condition:
                self._condition.wait_for(
                    lambda: self._stopping or self._pending,
                    timeout=max(0.0, next_poll - time.monotonic())
                )
                if self._stopping:
                    return
                command = self._pending.popleft() if self._pending else None

            # Nothing may escape, or the thread would die and controls with it
            try:
                if command:
                    self._execute(command)
                else:
                    self._poll()
            except Exception as e:
                logger.error(f"Spotify worker error: {type(e).__name__}: {e}")

            if not command:
                next_poll = time.monotonic() + self.poll_interval
            elif command.volume is None:
                next_poll = min(next_poll, time.monotonic() + self.REFRESH_SECONDS)

    def _execute(self, command: _Command) -> None:
        """Send one command, unless it has been waiting too long."""
        if time.monotonic() - command.submitted_at > self.MAX_COMMAND_AGE_SECONDS:
            logger.warning("Dropped a command that waited too long for Spotify")
            return
        if command.run(self.client) and command.on_success:
            command.on_success()

    def _poll(self) -> None:
        """Fetch playback state."""
        playback = self.client.get_current_playback()
        self._track_info = self.client.parse_track_info(playback)

        if playback and playback.get("device"):
            with self._condition:
                settled = (
                    self._volume_set_at is None
                    or time.monotonic() - self._volume_set_at > self.VOLUME_SETTLE_SECONDS
                )
                if settled:
                    self._volume = playback["device"].get("volume_percent")

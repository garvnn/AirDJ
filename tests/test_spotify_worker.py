"""Tests for the background Spotify worker, using a fake client."""

import threading
import time

import pytest
from app.spotify.client import SpotifyClient
from app.spotify.worker import SpotifyWorker


class FakeClient:
    """Stands in for SpotifyClient. Requests block while `online` is cleared."""

    parse_track_info = staticmethod(SpotifyClient.parse_track_info)

    def __init__(self, volume=40):
        self.online = threading.Event()
        self.online.set()
        self.polls = 0
        self.volumes = []
        self.reported_volume = volume

    def get_current_playback(self):
        self.polls += 1
        self.online.wait(5)
        return {
            "device": {"volume_percent": self.reported_volume},
            "is_playing": True,
            "item": {"name": "Song", "artists": [{"name": "Artist"}], "album": {"name": "Album"}},
        }

    def set_volume(self, volume):
        self.volumes.append(volume)
        return True


def wait_until(condition, timeout=2.0):
    """Wait for something to happen on the worker's thread."""
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.005)


@pytest.fixture
def client():
    return FakeClient()


@pytest.fixture
def worker(client):
    worker = SpotifyWorker(client)
    yield worker
    client.online.set()
    worker.stop()


class TestSpotifyWorker:
    """Test SpotifyWorker functionality."""

    def test_polls_on_an_interval(self, client, worker):
        """State is fetched right away, then only once per interval."""
        worker.poll_interval = 0.2
        worker.start()
        wait_until(lambda: worker.track_info)
        assert worker.track_info["name"] == "Song"
        assert worker.volume == 40
        time.sleep(0.5)
        assert 2 <= client.polls <= 4

    def test_submit_does_not_wait_for_spotify(self, client, worker):
        """Commands return at once while a request hangs, and run afterwards."""
        client.online.clear()
        worker.start()
        wait_until(lambda: client.polls == 1)

        done = threading.Event()
        started = time.monotonic()
        worker.submit(lambda c: True, done.set)
        assert time.monotonic() - started < 0.1
        assert not done.is_set()

        client.online.set()
        assert done.wait(2)

    def test_only_newest_waiting_volume_is_sent(self, client, worker):
        """Volume changes made while waiting collapse into the last one."""
        for volume in (45, 50, 55):
            worker.submit(lambda c, v=volume: c.set_volume(v), volume=volume)
        worker.start()
        wait_until(lambda: client.volumes)
        assert client.volumes == [55]

    def test_ignores_outdated_volume_after_a_change(self, client, worker):
        """A poll right after a change doesn't bring back the old volume."""
        worker.submit(lambda c: c.set_volume(70), volume=70)
        worker.start()
        wait_until(lambda: worker.track_info)
        assert worker.volume == 70

    def test_failed_command_is_not_reported(self, client, worker):
        """on_success only runs for commands that succeed."""
        calls = []
        worker.submit(lambda c: False, lambda: calls.append("failed"))
        worker.submit(lambda c: True, lambda: calls.append("ok"))
        worker.start()
        wait_until(lambda: calls)
        assert calls == ["ok"]

    def test_survives_errors(self, client, worker):
        """An unexpected error doesn't stop later commands."""
        done = threading.Event()
        worker.submit(lambda c: 1 / 0)
        worker.submit(lambda c: True, done.set)
        worker.start()
        assert done.wait(2)

    def test_drops_old_commands(self, client, worker):
        """Commands stuck behind a long wait aren't sent late."""
        worker.MAX_COMMAND_AGE_SECONDS = 0.05
        calls = []
        worker.submit(lambda c: calls.append("old") or True)
        time.sleep(0.1)
        worker.submit(lambda c: calls.append("new") or True)
        worker.start()
        wait_until(lambda: calls)
        assert calls == ["new"]

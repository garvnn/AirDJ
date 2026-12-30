"""Tests for the frame loop, without a camera or Spotify account."""

import time

import numpy as np
import pytest
from app.gestures.detector import GestureRecognizer
from app.gestures.mapper import GestureMapper
from app.main import AirDJ
from app.spotify.worker import SpotifyWorker
from app.ui.overlay import OverlayUI
from tests.test_gesture_detector import detector, make_hand  # noqa: F401 (fixture)


class SlowClient:
    """A Spotify client on a slow connection."""

    def __init__(self):
        self.skips = 0

    def get_current_playback(self):
        time.sleep(0.3)

    def parse_track_info(self, playback):
        return None

    def next_track(self):
        time.sleep(0.3)
        self.skips += 1
        return True


@pytest.fixture
def app(detector, monkeypatch):  # noqa: F811
    """AirDJ showing whatever hand is in `app.hand`."""
    app = AirDJ()
    app.hand = None
    app.hand_detector = detector
    monkeypatch.setattr(
        detector, "detect", lambda frame: ([app.hand] if app.hand else None, frame)
    )
    app.gesture_recognizer = GestureRecognizer()
    app.gesture_mapper = GestureMapper(rate_limit=0.1, hold_seconds=0.05)
    app.overlay_ui = OverlayUI()
    app.spotify_client = SlowClient()
    app.spotify_worker = SpotifyWorker(app.spotify_client)
    app.spotify_worker.start()
    yield app
    app.spotify_worker.stop()


def show(app, hand, seconds):
    """Process frames of a hand; return the slowest frame's time."""
    app.hand = hand
    slowest = 0.0
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        started = time.monotonic()
        app.process_frame(np.zeros((480, 640, 3), np.uint8))
        slowest = max(slowest, time.monotonic() - started)
        time.sleep(0.01)
    return slowest


def test_skips_twice_without_blocking_video(app):
    """Two fingers, twice, skips two tracks while frames keep flowing."""
    two_fingers = make_hand(2)
    slowest = max(
        show(app, two_fingers, 0.4),
        show(app, None, 0.5),
        show(app, two_fingers, 0.4),
        show(app, None, 0.8),
    )
    assert app.spotify_client.skips == 2
    assert app.overlay_ui.last_action == "next"
    assert slowest < 0.2

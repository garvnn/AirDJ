"""Tests for gesture mapping."""

from unittest.mock import Mock

import pytest
from app.gestures.mapper import GestureMapper, Action


class TestGestureMapper:
    """Test GestureMapper functionality."""
    
    def test_initialization(self):
        """Test mapper initialization."""
        mapper = GestureMapper(rate_limit=1.0, volume_step=5)
        assert mapper.volume_step == 5
        assert mapper.rate_limiter.interval == 1.0
        assert mapper.last_action is None
        assert mapper.last_gesture is None
    
    def test_map_gesture_fist_to_pause(self):
        """Test mapping fist gesture to pause action."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "fist",
            "finger_count": 0,
            "pinch_distance": 1.0
        }
        
        action, params = mapper.map_gesture(gesture_info)
        assert action == Action.PAUSE
        assert params == {}
    
    def test_map_gesture_open_hand_to_play(self):
        """Test mapping open hand to play action."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "open_hand",
            "finger_count": 5,
            "pinch_distance": 1.0
        }
        
        action, params = mapper.map_gesture(gesture_info)
        assert action == Action.PLAY
    
    def test_map_gesture_one_finger_to_previous(self):
        """Test mapping one finger to previous track."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "one_finger",
            "finger_count": 1,
            "pinch_distance": 1.0
        }
        
        action, params = mapper.map_gesture(gesture_info)
        assert action == Action.PREVIOUS
    
    def test_map_gesture_two_fingers_to_next(self):
        """Test mapping two fingers to next track."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "two_fingers",
            "finger_count": 2,
            "pinch_distance": 1.0
        }

        action, params = mapper.map_gesture(gesture_info)
        assert action == Action.NEXT

    def test_map_gesture_three_fingers_to_seek_backward(self):
        """Test mapping three fingers to seek backward."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "three_fingers",
            "finger_count": 3,
            "pinch_distance": 1.0
        }

        action, params = mapper.map_gesture(gesture_info)
        assert action == Action.SEEK_BACKWARD

    def test_map_gesture_four_fingers_to_seek_forward(self):
        """Test mapping four fingers to seek forward."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "four_fingers",
            "finger_count": 4,
            "pinch_distance": 1.0
        }

        action, params = mapper.map_gesture(gesture_info)
        assert action == Action.SEEK_FORWARD
    
    def test_no_detection_returns_none(self):
        """Test no action when gesture not detected."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": False,
            "gesture": None,
            "finger_count": 0,
            "pinch_distance": 1.0
        }
        
        action, params = mapper.map_gesture(gesture_info)
        assert action is None
        assert params is None
    
    def test_same_gesture_ignored(self):
        """Test same gesture ignored to avoid repeats."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "fist",
            "finger_count": 0,
            "pinch_distance": 1.0
        }
        
        # First time should work
        action1, _ = mapper.map_gesture(gesture_info)
        assert action1 == Action.PAUSE
        
        # Second time should be ignored
        action2, _ = mapper.map_gesture(gesture_info)
        assert action2 is None
    
    def test_reset(self):
        """Test resetting mapper state."""
        mapper = GestureMapper(hold_seconds=0)
        gesture_info = {
            "detected": True,
            "gesture": "fist",
            "finger_count": 0,
            "pinch_distance": 1.0
        }
        
        mapper.map_gesture(gesture_info)
        mapper.reset()
        
        assert mapper.last_action is None
        assert mapper.last_gesture is None


class TestGestureRecognizer:
    """Test gesture recognition logic."""
    
    def test_action_enum_values(self):
        """Test Action enum has expected values."""
        assert Action.PLAY.value == "play"
        assert Action.PAUSE.value == "pause"
        assert Action.NEXT.value == "next"
        assert Action.PREVIOUS.value == "previous"
        assert Action.SET_VOLUME.value == "set_volume"
        assert Action.SEEK_FORWARD.value == "seek_forward"
        assert Action.SEEK_BACKWARD.value == "seek_backward"


FRAME = 1 / 24


@pytest.fixture
def clock(monkeypatch):
    """Fake clock, so tests can play back seconds of video instantly."""
    class Clock:
        now = 1000.0

    monkeypatch.setattr("app.utils.timer.time.time", lambda: Clock.now)
    return Clock


def play(mapper, clock, gesture, seconds, y=0.5, volume=50):
    """Feed a gesture (None = no hand) for some time; return triggered actions."""
    start_y, end_y = y if isinstance(y, tuple) else (y, y)
    frames = max(1, round(seconds / FRAME))
    actions = []
    for i in range(frames):
        clock.now += FRAME
        hand_y = start_y + (end_y - start_y) * (i + 1) / frames
        action, params = mapper.map_gesture(
            {"detected": gesture is not None, "gesture": gesture, "center": (0.5, hand_y)},
            current_volume=volume
        )
        if action:
            actions.append((action, params))
    return actions


class TestHoldAndRepeat:
    """Test hold time and repeating gestures."""

    def test_poses_passed_through_are_ignored(self, clock):
        """Opening a fist triggers play, not the poses in between."""
        mapper = GestureMapper()
        assert play(mapper, clock, "fist", 2) == [(Action.PAUSE, {})]
        for gesture in ("one_finger", "two_fingers", "three_fingers", "four_fingers"):
            assert play(mapper, clock, gesture, 0.1) == []
        assert play(mapper, clock, "open_hand", 2) == [(Action.PLAY, {})]

    def test_repeats_after_hand_leaves(self, clock):
        """The same gesture works again once the hand has left the frame."""
        mapper = GestureMapper()
        assert play(mapper, clock, "two_fingers", 1) == [(Action.NEXT, {})]
        assert play(mapper, clock, None, 0.5) == []
        assert play(mapper, clock, "two_fingers", 1) == [(Action.NEXT, {})]

    def test_no_repeat_when_detection_drops_briefly(self, clock):
        """Losing the hand for a few frames doesn't trigger a held pose twice."""
        mapper = GestureMapper()
        assert play(mapper, clock, "two_fingers", 2) == [(Action.NEXT, {})]
        play(mapper, clock, None, 0.1)
        assert play(mapper, clock, "two_fingers", 2) == []


class TestVolumeMode:
    """Test pinch volume control."""

    def test_raising_hand_raises_volume(self, clock):
        """By default half the frame covers 0-100%, so 0.15 of it is 30%."""
        mapper = GestureMapper()
        assert play(mapper, clock, "pinch", 0.5) == []
        play(mapper, clock, "pinch", 1, y=(0.5, 0.35))
        play(mapper, clock, "pinch", 0.5, y=0.35)
        assert mapper.last_action == Action.SET_VOLUME
        assert abs(mapper.last_volume - 80) < mapper.volume_step

    def test_lowering_hand_lowers_volume_in_steps(self, clock):
        """Volume falls steadily, without a request per frame."""
        mapper = GestureMapper()
        play(mapper, clock, "pinch", 0.5)
        actions = play(mapper, clock, "pinch", 2, y=(0.5, 0.7))
        volumes = [params["volume"] for _, params in actions]
        assert volumes == sorted(volumes, reverse=True)
        assert 4 <= len(volumes) <= 8

    def test_still_hand_does_nothing(self, clock):
        """Holding a pinch in place leaves the volume alone."""
        mapper = GestureMapper()
        assert play(mapper, clock, "pinch", 3) == []

    def test_reverses_immediately_at_the_end_of_the_range(self, clock):
        """Moving past 100% doesn't have to be undone before volume drops."""
        mapper = GestureMapper()
        play(mapper, clock, "pinch", 0.5, y=0.9)
        play(mapper, clock, "pinch", 2, y=(0.9, 0.1))
        assert mapper.last_volume == 100
        play(mapper, clock, "pinch", 1, y=(0.1, 0.2))
        assert abs(mapper.last_volume - 80) < mapper.volume_step

    def test_releasing_pinch_triggers_nothing(self, clock):
        """The pose a hand relaxes into isn't a command, but the next one is."""
        mapper = GestureMapper()
        play(mapper, clock, "pinch", 1)
        assert play(mapper, clock, "open_hand", 3) == []
        assert play(mapper, clock, "fist", 1) == [(Action.PAUSE, {})]

    def test_brief_loss_of_pinch_keeps_volume_mode(self, clock):
        """A few misread frames don't end volume mode."""
        mapper = GestureMapper()
        play(mapper, clock, "pinch", 1)
        play(mapper, clock, "four_fingers", 0.1)
        assert mapper.volume_mode
        assert play(mapper, clock, "pinch", 1, y=(0.5, 0.3)) != []

    def test_unknown_volume_does_nothing(self, clock):
        """Devices that don't report a volume can't be adjusted from it."""
        mapper = GestureMapper()
        assert play(mapper, clock, "pinch", 2, y=(0.5, 0.1), volume=None) == []
        assert not mapper.volume_mode

    def test_execute_sets_volume(self):
        """SET_VOLUME is passed on to the client."""
        client = Mock()
        GestureMapper().execute_action(Action.SET_VOLUME, {"volume": 65}, client)
        client.set_volume.assert_called_once_with(65)

    def test_rejects_zero_range(self):
        """A zero range would divide by zero."""
        with pytest.raises(ValueError):
            GestureMapper(volume_range=0)

"""Tests for gesture mapping."""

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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        mapper = GestureMapper()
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
        assert Action.VOLUME_UP.value == "volume_up"
        assert Action.VOLUME_DOWN.value == "volume_down"
        assert Action.SEEK_FORWARD.value == "seek_forward"
        assert Action.SEEK_BACKWARD.value == "seek_backward"


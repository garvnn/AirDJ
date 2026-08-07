"""Maps gestures to actions with state management and rate limiting."""

import logging
from typing import Optional, Callable, Dict
from enum import Enum

from app.utils.timer import RateLimiter


logger = logging.getLogger(__name__)


class Action(Enum):
    """Available control actions."""
    PLAY = "play"
    PAUSE = "pause"
    NEXT = "next"
    PREVIOUS = "previous"
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    SEEK_FORWARD = "seek_forward"
    SEEK_BACKWARD = "seek_backward"
    NONE = "none"


class GestureMapper:
    """Maps gestures to actions with rate limiting and state management."""
    
    def __init__(
        self,
        rate_limit: float = 1.0,
        volume_step: int = 5,
        seek_seconds: int = 10
    ):
        """
        Initialize gesture mapper.

        Args:
            rate_limit: Minimum seconds between actions
            volume_step: Volume adjustment step (0-100)
            seek_seconds: Seek jump size in seconds
        """
        self.rate_limiter = RateLimiter(rate_limit)
        self.volume_step = volume_step
        self.seek_seconds = seek_seconds
        self.last_action: Optional[Action] = None
        self.last_gesture: Optional[str] = None

        # Gesture to action mapping
        self.gesture_map: Dict[str, Action] = {
            "fist": Action.PAUSE,
            "open_hand": Action.PLAY,
            "one_finger": Action.PREVIOUS,
            "two_fingers": Action.NEXT,
            "three_fingers": Action.SEEK_BACKWARD,
            "four_fingers": Action.SEEK_FORWARD,
            "pinch": Action.VOLUME_DOWN,  # Will be determined by movement
        }

        # Pinch state for volume control
        self.pinch_active = False
        self.last_pinch_distance = None

        logger.info(f"Gesture mapper initialized (rate_limit={rate_limit}s, volume_step={volume_step}, seek_seconds={seek_seconds})")
    
    def map_gesture(
        self,
        gesture_info: dict,
        force: bool = False
    ) -> tuple[Optional[Action], Optional[dict]]:
        """
        Map gesture to action with rate limiting.
        
        Args:
            gesture_info: Gesture information from detector
            force: Bypass rate limiting if True
            
        Returns:
            Tuple of (action, action_params) or (None, None)
        """
        if not gesture_info["detected"]:
            self.pinch_active = False
            self.last_pinch_distance = None
            return None, None
        
        gesture = gesture_info["gesture"]
        
        # Handle pinch gesture for volume control
        if gesture == "pinch":
            return self._handle_pinch(gesture_info, force)
        
        # Reset pinch state for other gestures
        self.pinch_active = False
        self.last_pinch_distance = None
        
        # Check if gesture changed (state machine to avoid repeats)
        if gesture == self.last_gesture and not force:
            return None, None
        
        # Check rate limiting
        if not force and not self.rate_limiter.can_act():
            return None, None
        
        # Map gesture to action
        action = self.gesture_map.get(gesture, Action.NONE)
        
        if action != Action.NONE:
            self.rate_limiter.record_action()
            self.last_action = action
            self.last_gesture = gesture
            logger.debug(f"Gesture '{gesture}' -> Action '{action.value}'")
            return action, {}
        
        return None, None
    
    def _handle_pinch(
        self,
        gesture_info: dict,
        force: bool
    ) -> tuple[Optional[Action], Optional[dict]]:
        """
        Handle pinch gesture for volume control.
        
        Args:
            gesture_info: Gesture information
            force: Bypass rate limiting
            
        Returns:
            Tuple of (action, action_params) or (None, None)
        """
        pinch_distance = gesture_info["pinch_distance"]
        
        # Initialize pinch tracking
        if not self.pinch_active:
            self.pinch_active = True
            self.last_pinch_distance = pinch_distance
            return None, None
        
        # Check if pinch distance changed significantly
        if self.last_pinch_distance is None:
            self.last_pinch_distance = pinch_distance
            return None, None
        
        distance_change = pinch_distance - self.last_pinch_distance
        threshold = 0.02  # Sensitivity threshold
        
        # Determine volume action based on pinch distance change
        action = None
        if distance_change > threshold:
            # Pinch opening -> volume up
            action = Action.VOLUME_UP
        elif distance_change < -threshold:
            # Pinch closing -> volume down
            action = Action.VOLUME_DOWN
        
        if action and (force or self.rate_limiter.can_act()):
            self.rate_limiter.record_action()
            self.last_action = action
            self.last_gesture = "pinch"
            self.last_pinch_distance = pinch_distance
            logger.debug(f"Pinch distance change: {distance_change:.3f} -> Action '{action.value}'")
            return action, {"step": self.volume_step}
        
        return None, None
    
    def execute_action(
        self,
        action: Action,
        action_params: dict,
        spotify_client
    ) -> bool:
        """
        Execute an action using the Spotify client.
        
        Args:
            action: Action to execute
            action_params: Action parameters
            spotify_client: Spotify client instance
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if action == Action.PLAY:
                return spotify_client.play()
            elif action == Action.PAUSE:
                return spotify_client.pause()
            elif action == Action.NEXT:
                return spotify_client.next_track()
            elif action == Action.PREVIOUS:
                return spotify_client.previous_track()
            elif action == Action.VOLUME_UP:
                step = action_params.get("step", self.volume_step)
                return spotify_client.adjust_volume(step)
            elif action == Action.VOLUME_DOWN:
                step = action_params.get("step", self.volume_step)
                return spotify_client.adjust_volume(-step)
            elif action == Action.SEEK_FORWARD:
                return spotify_client.seek_relative(self.seek_seconds)
            elif action == Action.SEEK_BACKWARD:
                return spotify_client.seek_relative(-self.seek_seconds)
            else:
                return False
        except Exception as e:
            logger.error(f"Error executing action {action}: {e}")
            return False
    
    def reset(self):
        """Reset mapper state."""
        self.last_action = None
        self.last_gesture = None
        self.pinch_active = False
        self.last_pinch_distance = None
        self.rate_limiter.reset()
        logger.debug("Gesture mapper reset")


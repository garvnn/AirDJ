"""Maps gestures to actions with state management and rate limiting."""

import logging
from typing import Optional, Dict
from enum import Enum

from app.utils.timer import DebounceTimer, RateLimiter


logger = logging.getLogger(__name__)


class Action(Enum):
    """Available control actions."""
    PLAY = "play"
    PAUSE = "pause"
    NEXT = "next"
    PREVIOUS = "previous"
    SET_VOLUME = "set_volume"
    SEEK_FORWARD = "seek_forward"
    SEEK_BACKWARD = "seek_backward"
    NONE = "none"


class GestureMapper:
    """
    Maps gestures to actions with rate limiting and state management.

    A pose must be held for `hold_seconds` before it triggers, so the poses a
    hand passes through on the way to another one are ignored. Each pose
    triggers once, and can trigger again after the hand leaves the frame or
    another pose triggers.

    Holding a pinch enters volume mode: raising or lowering the hand then sets
    the volume, starting from its current level, until the pinch is released.
    """

    # How long a hand (or, in volume mode, a pinch) must be missing before it
    # counts as gone. Rides out frames where detection briefly drops.
    RELEASE_SECONDS = 0.3

    # Minimum time between volume changes while the hand is moving
    VOLUME_INTERVAL_SECONDS = 0.25

    def __init__(
        self,
        rate_limit: float = 1.0,
        volume_step: int = 5,
        seek_seconds: int = 10,
        hold_seconds: float = 0.3,
        volume_range: float = 0.5
    ):
        """
        Initialize gesture mapper.

        Args:
            rate_limit: Minimum seconds between actions
            volume_step: Smallest volume change to send (0-100)
            seek_seconds: Seek jump size in seconds
            hold_seconds: How long a pose must be held before it triggers
            volume_range: Hand travel that covers 0-100% volume, as a fraction
                of the frame height
        """
        if volume_range <= 0:
            raise ValueError("volume_range must be greater than 0")

        self.rate_limiter = RateLimiter(rate_limit)
        self.volume_step = volume_step
        self.seek_seconds = seek_seconds
        self.volume_range = volume_range
        self.last_action: Optional[Action] = None
        self.last_gesture: Optional[str] = None

        # Gesture to action mapping (pinch is handled by volume mode)
        self.gesture_map: Dict[str, Action] = {
            "fist": Action.PAUSE,
            "open_hand": Action.PLAY,
            "one_finger": Action.PREVIOUS,
            "two_fingers": Action.NEXT,
            "three_fingers": Action.SEEK_BACKWARD,
            "four_fingers": Action.SEEK_FORWARD,
        }

        # Pose currently being held, and for how long
        self.held_gesture: Optional[str] = None
        self.hold_timer = DebounceTimer(hold_seconds)
        self.release_timer = DebounceTimer(self.RELEASE_SECONDS)

        # Volume mode state
        self.volume_mode = False
        self.volume_limiter = RateLimiter(self.VOLUME_INTERVAL_SECONDS)
        self.anchor_y = 0.0         # Hand height that corresponds to anchor_volume
        self.anchor_volume = 0.0
        self.last_volume = 0        # Last volume sent
        self.ignore_next_pose = False

        logger.info(f"Gesture mapper initialized (rate_limit={rate_limit}s, hold={hold_seconds}s, volume_step={volume_step}, seek_seconds={seek_seconds})")

    def map_gesture(
        self,
        gesture_info: dict,
        force: bool = False,
        current_volume: Optional[int] = None
    ) -> tuple[Optional[Action], Optional[dict]]:
        """
        Map gesture to action with rate limiting.

        Call this for every processed frame, including those without a hand,
        so the mapper can tell when a hand has left.

        Args:
            gesture_info: Gesture information from detector
            force: Bypass hold time, repeat check and rate limiting if True
            current_volume: Device volume (0-100), or None if unknown

        Returns:
            Tuple of (action, action_params) or (None, None)
        """
        gesture = gesture_info["gesture"] if gesture_info["detected"] else None

        if self.volume_mode:
            if gesture == "pinch":
                self.release_timer.reset()
                return self._track_volume(gesture_info["center"][1])
            self.release_timer.start()
            if not self.release_timer.check():
                return None, None
            # Pinch released. The hand relaxes into some other pose next, which
            # isn't meant as a command.
            self.volume_mode = False
            self.ignore_next_pose = True

        if gesture is None:
            self._set_held_gesture(None)
            self.release_timer.start()
            if self.release_timer.check():
                # Hand is gone, so the same gesture may trigger again
                self.last_gesture = None
                self.ignore_next_pose = False
            return None, None
        self.release_timer.reset()

        # Wait until the pose has been held long enough
        self._set_held_gesture(gesture)
        if not force and not self.hold_timer.check():
            return None, None

        if gesture == "pinch":
            self._enter_volume_mode(gesture_info["center"][1], current_volume)
            return None, None

        if self.ignore_next_pose:
            self.ignore_next_pose = False
            self.last_gesture = gesture
            return None, None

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

    def _set_held_gesture(self, gesture: Optional[str]) -> None:
        """Track the pose being held, restarting the hold timer if it changed."""
        if gesture != self.held_gesture:
            self.held_gesture = gesture
            self.hold_timer.reset()
        if gesture is not None:
            self.hold_timer.start()

    def _enter_volume_mode(self, hand_y: float, current_volume: Optional[int]) -> None:
        """Start tracking hand height, measured from the current volume."""
        if current_volume is None:
            if self.last_gesture != "pinch":
                logger.warning("Can't change volume: the Spotify device hasn't reported its volume")
            self.last_gesture = "pinch"
            return

        self.volume_mode = True
        self.anchor_y = hand_y
        self.anchor_volume = current_volume
        self.last_volume = current_volume
        self.last_gesture = "pinch"
        logger.debug(f"Volume mode started at {current_volume}%")

    def _track_volume(self, hand_y: float) -> tuple[Optional[Action], Optional[dict]]:
        """
        Turn hand height into a volume while in volume mode.

        Args:
            hand_y: Hand height, from 0.0 (top of frame) to 1.0 (bottom)

        Returns:
            Tuple of (action, action_params) or (None, None)
        """
        exact = self.anchor_volume + (self.anchor_y - hand_y) / self.volume_range * 100
        clamped = max(0.0, min(100.0, exact))
        if clamped != exact:
            # Past the end of the range: move the anchor along with the hand, so
            # reversing direction takes effect right away
            self.anchor_y = hand_y
            self.anchor_volume = clamped

        volume = round(clamped)
        changed = abs(volume - self.last_volume) >= self.volume_step
        reached_end = volume in (0, 100) and volume != self.last_volume
        if not (changed or reached_end) or not self.volume_limiter.can_act():
            return None, None

        self.volume_limiter.record_action()
        self.last_volume = volume
        self.last_action = Action.SET_VOLUME
        logger.debug(f"Hand height -> volume {volume}%")
        return Action.SET_VOLUME, {"volume": volume}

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
            elif action == Action.SET_VOLUME:
                return spotify_client.set_volume(action_params["volume"])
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
        self.volume_mode = False
        self.ignore_next_pose = False
        self._set_held_gesture(None)
        self.release_timer.reset()
        self.volume_limiter.reset()
        self.rate_limiter.reset()
        logger.debug("Gesture mapper reset")


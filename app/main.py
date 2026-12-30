"""AirDJ - Spotify Gesture Control."""

import os
import sys
import cv2
import time
import yaml
import signal
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

from app.utils.logging import setup_logger, EventLogger
from app.gestures.detector import HandDetector, GestureRecognizer
from app.gestures.mapper import Action, GestureMapper
from app.spotify.client import create_spotify_client_from_env
from app.spotify.worker import SpotifyWorker
from app.ui.overlay import OverlayUI


class AirDJ:
    """AirDJ - Spotify gesture control."""

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize AirDJ."""
        self.config = self._load_config(config_path)

        # Setup logging
        log_config = self.config.get("logging", {})
        self.logger = setup_logger(
            level=log_config.get("level", "INFO"),
            log_to_file=log_config.get("log_to_file", False),
            log_file=log_config.get("log_file", "airdj.log")
        )
        self.event_logger = EventLogger(self.logger)

        # Initialize components
        self.hand_detector: Optional[HandDetector] = None
        self.gesture_recognizer: Optional[GestureRecognizer] = None
        self.gesture_mapper: Optional[GestureMapper] = None
        self.spotify_client = None
        self.spotify_worker: Optional[SpotifyWorker] = None
        self.overlay_ui: Optional[OverlayUI] = None
        self.camera = None

        # State
        self.running = False
        self.show_instructions = True
        self.frame_count = 0
        self.fps = 0
        self.last_fps_time = time.time()

        self.logger.info("AirDJ initialized (Spotify gesture control)")

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            return config
        except FileNotFoundError:
            print(f"Warning: Config file '{config_path}' not found, using defaults")
            return {}
        except Exception as e:
            print(f"Error loading config: {e}")
            return {}

    def setup(self) -> bool:
        """Setup all components."""
        try:
            # Load environment variables
            load_dotenv()

            # Initialize gesture detection
            gesture_config = self.config.get("gestures", {})
            if gesture_config.get("enabled", True):
                self.hand_detector = HandDetector()
                self.gesture_recognizer = GestureRecognizer(
                    pinch_threshold=gesture_config.get("pinch_threshold", 0.05)
                )
                self.gesture_mapper = GestureMapper(
                    rate_limit=gesture_config.get("rate_limit_seconds", 1.0),
                    volume_step=gesture_config.get("volume_step", 5),
                    seek_seconds=gesture_config.get("seek_seconds", 10),
                    hold_seconds=gesture_config.get("hold_seconds", 0.3),
                    volume_range=gesture_config.get("volume_range", 0.5)
                )
                self.logger.info("Gesture detection enabled")

            # Initialize Spotify client
            self.spotify_client = create_spotify_client_from_env()
            if self.spotify_client:
                device = self.spotify_client.get_active_device()
                if device:
                    self.event_logger.system_event(f"Spotify device: {device['name']}")
                else:
                    self.logger.warning("No active Spotify device found. Please start Spotify.")
                self.spotify_worker = SpotifyWorker(self.spotify_client)
            else:
                self.logger.warning("Spotify client not initialized. Gesture controls will be disabled.")

            # Initialize UI overlay
            ui_config = self.config.get("ui", {})
            self.overlay_ui = OverlayUI(enabled=ui_config.get("use_overlay", True))

            # Initialize camera
            camera_index = ui_config.get("camera_index", 0)
            self.camera = cv2.VideoCapture(camera_index)

            if not self.camera.isOpened():
                self.logger.error(f"Failed to open camera {camera_index}")
                return False

            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            self.event_logger.system_event("Camera initialized")

            return True

        except Exception as e:
            self.event_logger.error("setup", e)
            return False

    def process_frame(self, frame):
        """Process a single frame for gesture detection."""
        # Process hands
        gesture_info = None
        if self.hand_detector and self.gesture_recognizer:
            hand_landmarks, frame = self.hand_detector.detect(frame)
            gesture_info = self.gesture_recognizer.get_gesture_info(
                hand_landmarks[0] if hand_landmarks else None,
                self.hand_detector
            )

            # Map gesture to action. This also runs without a hand in view, so
            # the mapper knows when a gesture may be repeated.
            if self.gesture_mapper and self.spotify_worker:
                action, params = self.gesture_mapper.map_gesture(
                    gesture_info,
                    current_volume=self.spotify_worker.volume
                )
                if action:
                    self._send_action(gesture_info["gesture"], action, params)

        # Get Spotify info
        spotify_info = None
        if self.spotify_worker:
            spotify_info = self.spotify_worker.track_info

        # Draw overlay
        if self.overlay_ui:
            frame = self.overlay_ui.draw(
                frame,
                gesture_info,
                spotify_info
            )

        return frame

    def _send_action(self, gesture: str, action: Action, params: dict) -> None:
        """Queue an action for Spotify, and show it once it succeeds."""
        volume = params.get("volume")
        label = action.value if volume is None else f"volume {volume}%"

        def on_success():
            self.event_logger.gesture_detected(gesture, label)
            if self.overlay_ui:
                self.overlay_ui.update_last_action(label)

        self.spotify_worker.submit(
            lambda client: self.gesture_mapper.execute_action(action, params, client),
            on_success,
            volume=volume
        )

    def run(self) -> None:
        """Run the main application loop."""
        if not self.setup():
            self.logger.error("Setup failed, exiting")
            return

        self.running = True
        self.event_logger.system_event("AirDJ started (Spotify gesture control)")

        # Setup signal handler for clean exit
        signal.signal(signal.SIGINT, self._signal_handler)

        ui_config = self.config.get("ui", {})
        show_video = ui_config.get("show_video", True)
        frame_skip = ui_config.get("frame_skip", 1)

        try:
            if self.spotify_worker:
                self.spotify_worker.start()

            while self.running:
                ret, frame = self.camera.read()

                if not ret:
                    self.logger.error("Failed to read frame")
                    break

                # Mirror the video so it moves the way you do
                frame = cv2.flip(frame, 1)

                # Frame rate calculation
                self.frame_count += 1
                current_time = time.time()
                if current_time - self.last_fps_time >= 1.0:
                    self.fps = self.frame_count / (current_time - self.last_fps_time)
                    self.frame_count = 0
                    self.last_fps_time = current_time

                # Process frame (with optional frame skipping)
                if self.frame_count % frame_skip == 0:
                    frame = self.process_frame(frame)

                # Show instructions overlay if enabled
                if self.show_instructions and self.overlay_ui:
                    frame = self.overlay_ui.draw_instructions(frame)

                # Display frame
                if show_video:
                    cv2.imshow("AirDJ - Spotify Gesture Control", frame)

                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27: # q or ESC
                    self.logger.info("Exit requested by user")
                    break
                elif key == ord('i'): # Toggle instructions
                    self.show_instructions = not self.show_instructions
                elif key == ord('r'): # Reset
                    self._reset_state()
                    self.logger.info("State reset")

        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        except Exception as e:
            self.event_logger.error("main loop", e)
        finally:
            self.cleanup()

    def _signal_handler(self, sig, frame):
        """Handle interrupt signals."""
        self.logger.info("Signal received, shutting down...")
        self.running = False

    def _reset_state(self):
        """Reset application state."""
        if self.gesture_mapper:
            self.gesture_mapper.reset()

    def cleanup(self) -> None:
        """Clean up resources."""
        self.event_logger.system_event("Shutting down")

        if self.spotify_worker:
            self.spotify_worker.stop()

        if self.camera:
            self.camera.release()

        if self.hand_detector:
            self.hand_detector.close()

        cv2.destroyAllWindows()

        self.logger.info("Cleanup complete")


def main():
    """Main entry point."""
    print("=" * 60)
    print("AirDJ - Spotify Gesture Control")
    print("=" * 60)
    print()
    print("Control Spotify with hand gestures:")
    print("  Fist (0 fingers)   -> Pause")
    print("  Open Hand (5)      -> Play")
    print("  One Finger         -> Previous")
    print("  Two Fingers        -> Next")
    print("  Three Fingers      -> Seek back 10s")
    print("  Four Fingers       -> Seek forward 10s")
    print("  Pinch + move       -> Volume (raise/lower hand)")
    print()
    print("Hold a pose briefly to trigger it.")
    print()
    print("Starting up...")
    print()

    # Check for config file
    config_path = "config.yaml"
    if not os.path.exists(config_path):
        print(f"Warning: {config_path} not found, using defaults")

    # Check for .env file
    if not os.path.exists(".env"):
        print("Warning: .env file not found")
        print("Please create .env with your Spotify credentials")
        print("See .env.example for template")
        print()
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting...")
            return

    # Create and run app
    app = AirDJ(config_path)
    app.run()


if __name__ == "__main__":
    main()
"""Minimal overlay UI for displaying status and actions."""

import cv2
import numpy as np
from typing import Optional, Tuple


class OverlayUI:
    """Draws status information on video feed."""
    
    def __init__(
        self,
        enabled: bool = True,
        font_scale: float = 0.7,
        thickness: int = 2
    ):
        """
        Initialize overlay UI.
        
        Args:
            enabled: Whether overlay is enabled
            font_scale: Font scale for text
            thickness: Text thickness
        """
        self.enabled = enabled
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        self.font_scale = font_scale
        self.thickness = thickness
        self.last_action: Optional[str] = None
        self.last_action_params: Optional[dict] = None
    
    def draw(
        self,
        frame: np.ndarray,
        gesture_info: Optional[dict] = None,
        spotify_info: Optional[dict] = None
    ) -> np.ndarray:
        """
        Draw overlay on frame.

        Args:
            frame: Video frame to draw on
            gesture_info: Gesture information
            spotify_info: Spotify status information

        Returns:
            Frame with overlay
        """
        if not self.enabled:
            return frame

        overlay_frame = frame.copy()

        # Draw last action (bottom-left)
        if self.last_action:
            self._draw_last_action(overlay_frame)

        # Draw gesture info (top-right)
        if gesture_info and gesture_info.get("detected"):
            self._draw_gesture_info(overlay_frame, gesture_info)

        # Draw Spotify info (bottom-right)
        if spotify_info:
            self._draw_spotify_info(overlay_frame, spotify_info)

        # Draw FPS counter
        self._draw_fps_counter(overlay_frame)

        return overlay_frame

    def _draw_last_action(self, frame: np.ndarray) -> None:
        """Draw last Spotify action."""
        h, w = frame.shape[:2]
        
        # Position (bottom-left)
        x, y = 20, h - 30
        
        action_text = f"Last: {self.last_action}"
        
        # Draw semi-transparent background
        text_size = cv2.getTextSize(action_text, self.font, self.font_scale * 0.6, self.thickness - 1)[0]
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (x - 5, y - text_size[1] - 5),
            (x + text_size[0] + 5, y + 5),
            (0, 0, 0),
            -1
        )
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Draw text
        cv2.putText(
            frame,
            action_text,
            (x, y),
            self.font,
            self.font_scale * 0.6,
            (255, 255, 255),
            self.thickness - 1
        )
    
    def _draw_gesture_info(self, frame: np.ndarray, gesture_info: dict) -> None:
        """Draw gesture detection info."""
        h, w = frame.shape[:2]
        
        # Position (top-right)
        gesture = gesture_info.get("gesture", "none")
        finger_count = gesture_info.get("finger_count", 0)
        
        gesture_text = f"Gesture: {gesture}"
        fingers_text = f"Fingers: {finger_count}"
        
        # Calculate text size
        text_size1 = cv2.getTextSize(gesture_text, self.font, self.font_scale * 0.5, self.thickness - 1)[0]
        text_size2 = cv2.getTextSize(fingers_text, self.font, self.font_scale * 0.5, self.thickness - 1)[0]
        max_width = max(text_size1[0], text_size2[0])
        
        x = w - max_width - 30
        y = 30
        
        # Draw gesture
        cv2.putText(
            frame,
            gesture_text,
            (x, y),
            self.font,
            self.font_scale * 0.5,
            (255, 200, 0),
            self.thickness - 1
        )
        
        # Draw finger count
        cv2.putText(
            frame,
            fingers_text,
            (x, y + 25),
            self.font,
            self.font_scale * 0.5,
            (255, 200, 0),
            self.thickness - 1
        )
    
    def _draw_spotify_info(self, frame: np.ndarray, spotify_info: dict) -> None:
        """Draw Spotify playback info."""
        h, w = frame.shape[:2]
        
        # Position (bottom-right)
        track_name = spotify_info.get("name", "No track")
        artist = spotify_info.get("artist", "Unknown")
        is_playing = spotify_info.get("is_playing", False)
        
        # Truncate long names
        max_len = 25
        if len(track_name) > max_len:
            track_name = track_name[:max_len] + "..."
        if len(artist) > max_len:
            artist = artist[:max_len] + "..."
        
        status_text = "▶" if is_playing else "⏸"
        track_text = f"{status_text} {track_name}"
        artist_text = f"   {artist}"
        
        # Calculate position
        text_size = cv2.getTextSize(track_text, self.font, self.font_scale * 0.5, self.thickness - 1)[0]
        x = w - text_size[0] - 20
        y = h - 50
        
        # Draw semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (x - 5, y - 40),
            (w - 10, h - 10),
            (0, 0, 0),
            -1
        )
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Draw text
        cv2.putText(
            frame,
            track_text,
            (x, y),
            self.font,
            self.font_scale * 0.5,
            (100, 255, 100),
            self.thickness - 1
        )
        
        cv2.putText(
            frame,
            artist_text,
            (x, y + 20),
            self.font,
            self.font_scale * 0.4,
            (150, 150, 150),
            self.thickness - 1
        )
    
    def _draw_fps_counter(self, frame: np.ndarray) -> None:
        """Draw FPS counter (placeholder for now)."""
        # FPS will be calculated in main loop
        pass
    
    def update_last_action(self, action: str, params: Optional[dict] = None) -> None:
        """
        Update last action display.
        
        Args:
            action: Action name
            params: Action parameters
        """
        self.last_action = action
        self.last_action_params = params
    
    def draw_instructions(self, frame: np.ndarray) -> np.ndarray:
        """
        Draw usage instructions overlay.
        
        Args:
            frame: Video frame
            
        Returns:
            Frame with instructions
        """
        h, w = frame.shape[:2]
        
        instructions = [
            "AirDJ Controls:",
            "  0 fingers = Pause",
            "  5 fingers = Play",
            "  1 finger  = Previous",
            "  2 fingers = Next",
            "  3 fingers = Seek back 10s",
            "  4 fingers = Seek forward 10s",
            "  Pinch, then raise/lower = Volume",
            "",
            "Press 'i' to hide this",
            "Press 'q' or ESC to quit"
        ]
        
        # Create semi-transparent overlay
        overlay = frame.copy()
        padding = 20
        line_height = 25
        y_start = h // 2 - (len(instructions) * line_height) // 2
        
        # Draw background
        cv2.rectangle(
            overlay,
            (w // 2 - 200, y_start - padding),
            (w // 2 + 200, y_start + len(instructions) * line_height + padding),
            (0, 0, 0),
            -1
        )
        cv2.addWeighted(overlay, 0.8, frame, 0.2, 0, frame)
        
        # Draw instructions
        for i, line in enumerate(instructions):
            y = y_start + i * line_height
            cv2.putText(
                frame,
                line,
                (w // 2 - 180, y),
                self.font,
                0.5,
                (255, 255, 255),
                1
            )
        
        return frame


"""Hand gesture detection using MediaPipe."""

import cv2
import mediapipe as mp
import numpy as np
from typing import Optional, Tuple, List
import logging


logger = logging.getLogger(__name__)


class HandDetector:
    """Detects hands and extracts gesture information using MediaPipe."""
    
    def __init__(
        self,
        max_num_hands: int = 1,
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.5
    ):
        """
        Initialize hand detector.
        
        Args:
            max_num_hands: Maximum number of hands to detect
            min_detection_confidence: Minimum confidence for detection
            min_tracking_confidence: Minimum confidence for tracking
        """
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.mp_draw = mp.solutions.drawing_utils
        logger.info("Hand detector initialized")
    
    def detect(self, frame: np.ndarray) -> Tuple[Optional[List], np.ndarray]:
        """
        Detect hands in frame.
        
        Args:
            frame: BGR image frame
            
        Returns:
            Tuple of (hand_landmarks, annotated_frame)
        """
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(frame_rgb)
        
        # Draw landmarks on frame
        annotated_frame = frame.copy()
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    annotated_frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS
                )
        
        return results.multi_hand_landmarks, annotated_frame
    
    def count_fingers(self, hand_landmarks) -> int:
        """
        Count extended fingers.
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            
        Returns:
            Number of extended fingers (0-5)
        """
        if not hand_landmarks:
            return 0
        
        landmarks = hand_landmarks.landmark
        
        # Finger tip and pip landmark indices
        # Thumb: 4, Index: 8, Middle: 12, Ring: 16, Pinky: 20
        finger_tips = [4, 8, 12, 16, 20]
        finger_pips = [3, 6, 10, 14, 18]  # PIP joints
        
        fingers_up = 0
        
        # Thumb (special case - check horizontal distance)
        if landmarks[finger_tips[0]].x < landmarks[finger_pips[0]].x:
            fingers_up += 1
        
        # Other fingers (check vertical distance)
        for i in range(1, 5):
            if landmarks[finger_tips[i]].y < landmarks[finger_pips[i]].y:
                fingers_up += 1
        
        return fingers_up
    
    def get_pinch_distance(self, hand_landmarks) -> float:
        """
        Calculate distance between thumb and index finger tips (pinch gesture).
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            
        Returns:
            Normalized distance (0.0-1.0+)
        """
        if not hand_landmarks:
            return 1.0
        
        landmarks = hand_landmarks.landmark
        
        # Thumb tip (4) and index finger tip (8)
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        
        # Calculate Euclidean distance
        distance = np.sqrt(
            (thumb_tip.x - index_tip.x) ** 2 +
            (thumb_tip.y - index_tip.y) ** 2 +
            (thumb_tip.z - index_tip.z) ** 2
        )
        
        return distance
    
    def get_hand_center(self, hand_landmarks) -> Tuple[float, float]:
        """
        Get center point of hand.
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            
        Returns:
            Tuple of (x, y) normalized coordinates
        """
        if not hand_landmarks:
            return (0.5, 0.5)
        
        landmarks = hand_landmarks.landmark
        
        # Average of all landmark positions
        x_sum = sum(lm.x for lm in landmarks)
        y_sum = sum(lm.y for lm in landmarks)
        count = len(landmarks)
        
        return (x_sum / count, y_sum / count)
    
    def close(self):
        """Release resources."""
        self.hands.close()
        logger.info("Hand detector closed")


class GestureRecognizer:
    """Recognizes high-level gestures from hand data."""
    
    def __init__(self, pinch_threshold: float = 0.05):
        """
        Initialize gesture recognizer.
        
        Args:
            pinch_threshold: Distance threshold for pinch detection
        """
        self.pinch_threshold = pinch_threshold
        self.last_gesture: Optional[str] = None
    
    def recognize(
        self,
        finger_count: int,
        pinch_distance: float
    ) -> Optional[str]:
        """
        Recognize gesture from hand data.
        
        Args:
            finger_count: Number of extended fingers
            pinch_distance: Distance between thumb and index finger
            
        Returns:
            Gesture name or None
        """
        # Check for pinch gesture first
        if pinch_distance < self.pinch_threshold:
            gesture = "pinch"
        # Check finger count
        elif finger_count == 0:
            gesture = "fist"
        elif finger_count == 1:
            gesture = "one_finger"
        elif finger_count == 2:
            gesture = "two_fingers"
        elif finger_count == 3:
            gesture = "three_fingers"
        elif finger_count == 4:
            gesture = "four_fingers"
        elif finger_count == 5:
            gesture = "open_hand"
        else:
            gesture = None
        
        self.last_gesture = gesture
        return gesture
    
    def get_gesture_info(
        self,
        hand_landmarks,
        detector: HandDetector
    ) -> dict:
        """
        Get complete gesture information.
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            detector: HandDetector instance
            
        Returns:
            Dictionary with gesture information
        """
        if not hand_landmarks:
            return {
                "detected": False,
                "finger_count": 0,
                "pinch_distance": 1.0,
                "gesture": None,
                "center": (0.5, 0.5)
            }
        
        finger_count = detector.count_fingers(hand_landmarks)
        pinch_distance = detector.get_pinch_distance(hand_landmarks)
        gesture = self.recognize(finger_count, pinch_distance)
        center = detector.get_hand_center(hand_landmarks)
        
        return {
            "detected": True,
            "finger_count": finger_count,
            "pinch_distance": pinch_distance,
            "gesture": gesture,
            "center": center
        }


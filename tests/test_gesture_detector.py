"""Tests for finger counting and pose recognition, using made-up landmarks."""

from types import SimpleNamespace

import pytest
from app.gestures.detector import GestureRecognizer, HandDetector


# (x, y) of an upright right hand, palm to camera, in unmirrored video: the
# thumb is on the right of the image. The wrist is at the origin, y points down.
KNUCKLES = {5: (0.05, -0.20), 9: (0.0, -0.21), 13: (-0.04, -0.20), 17: (-0.08, -0.17)}
TIPS = {5: 8, 9: 12, 13: 16, 17: 20}


def make_hand(fingers=0, thumb=False, mirrored=False, pinch=False):
    """Build landmarks with some fingers extended, counting from the index."""
    points = {i: (0.0, 0.0) for i in range(21)}
    points.update(KNUCKLES)
    for number, (knuckle, tip) in enumerate(TIPS.items()):
        x, y = KNUCKLES[knuckle]
        extended = number < fingers
        points[tip - 2] = (x, y - 0.08)
        points[tip] = (x, y - 0.18) if extended else (x, y + 0.08)

    points[3] = (0.11, -0.13)
    points[4] = (0.16, -0.17) if thumb else (0.05, -0.14)
    if pinch:
        points[8] = (0.08, -0.24)
        points[4] = (0.09, -0.23)

    side = -1 if mirrored else 1
    return SimpleNamespace(landmark=[
        SimpleNamespace(x=0.5 + side * points[i][0], y=0.8 + points[i][1], z=0.0)
        for i in range(21)
    ])


@pytest.fixture(scope="module")
def detector():
    detector = HandDetector()
    yield detector
    detector.close()


# Mirroring a right hand gives a left hand, so this covers both hands
@pytest.mark.parametrize("mirrored", [False, True])
class TestEitherHand:
    """Test that left and right hands are read the same way."""

    @pytest.mark.parametrize("fingers", [0, 1, 2, 3, 4])
    def test_count_without_thumb(self, detector, fingers, mirrored):
        """A folded thumb isn't counted."""
        assert detector.count_fingers(make_hand(fingers, mirrored=mirrored)) == fingers

    def test_count_open_hand(self, detector, mirrored):
        """An extended thumb is counted."""
        assert detector.count_fingers(make_hand(4, thumb=True, mirrored=mirrored)) == 5

    def test_fist_is_not_a_pinch(self, detector, mirrored):
        """In a fist the thumb is near the index fingertip, but it's no pinch."""
        hand = make_hand(0, mirrored=mirrored)
        assert detector.get_pinch_distance(hand) < 0.05
        assert GestureRecognizer().get_gesture_info(hand, detector)["gesture"] == "fist"

    def test_pinch(self, detector, mirrored):
        """Touching thumb and index fingertips is a pinch."""
        hand = make_hand(4, mirrored=mirrored, pinch=True)
        assert GestureRecognizer().get_gesture_info(hand, detector)["gesture"] == "pinch"


class TestGestureRecognizer:
    """Test pose recognition."""

    def test_pinch_does_not_flicker(self):
        """A pinch survives its fingers drifting slightly apart."""
        recognizer = GestureRecognizer(pinch_threshold=0.05)
        assert recognizer.recognize(5, 0.06) == "open_hand"
        assert recognizer.recognize(5, 0.04) == "pinch"
        assert recognizer.recognize(5, 0.06) == "pinch"
        assert recognizer.recognize(5, 0.08) == "open_hand"

    def test_no_hand(self, detector):
        """No hand gives no gesture."""
        info = GestureRecognizer().get_gesture_info(None, detector)
        assert info["detected"] is False
        assert info["gesture"] is None

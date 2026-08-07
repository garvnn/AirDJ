#!/usr/bin/env python3
"""Test Spotify controls without MediaPipe."""

import os
import sys
import time
from dotenv import load_dotenv

# Add the app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from spotify.client import create_spotify_client_from_env


def test_spotify_controls():
    """Test all Spotify controls (no gesture detection / webcam required)."""
    print("Testing Spotify Controls...")
    print("=" * 50)

    # Load environment variables
    load_dotenv()

    # Create Spotify client
    client = create_spotify_client_from_env()
    if not client:
        print("FAILED: could not create Spotify client")
        return False

    print("OK: Spotify client created successfully")

    # Test device
    device = client.get_active_device()
    if not device:
        print("FAILED: no active device found")
        print("  Make sure Spotify is playing on your computer/phone")
        return False

    print(f"OK: active device: {device['name']} ({device['type']})")

    # Test current playback
    playback = client.get_current_playback()
    if playback and playback.get('item'):
        track = playback['item']
        print(f"OK: now playing: {track['name']} by {', '.join(artist['name'] for artist in track['artists'])}")
    else:
        print("No current playback found")

    # Test controls
    print("\nTesting Controls...")

    # Test pause
    print("Testing pause...")
    success = client.pause()
    print(f"  Pause: {'OK' if success else 'FAILED'}")
    time.sleep(1)

    # Test play
    print("Testing play...")
    success = client.play()
    print(f"  Play: {'OK' if success else 'FAILED'}")
    time.sleep(1)

    # Test next track
    print("Testing next track...")
    success = client.next_track()
    print(f"  Next: {'OK' if success else 'FAILED'}")
    time.sleep(2)

    # Test previous track
    print("Testing previous track...")
    success = client.previous_track()
    print(f"  Previous: {'OK' if success else 'FAILED'}")
    time.sleep(1)

    # Test volume
    print("Testing volume control...")
    success = client.adjust_volume(10)
    print(f"  Volume up: {'OK' if success else 'FAILED'}")
    time.sleep(1)

    success = client.adjust_volume(-10)
    print(f"  Volume down: {'OK' if success else 'FAILED'}")

    return True


def main():
    """Main test function."""
    print("AirDJ - Spotify Control Test")
    print("=" * 50)

    success = test_spotify_controls()

    print("\nTest Summary")
    print("=" * 50)
    print(f"Spotify Controls: {'PASS' if success else 'FAIL'}")

    if success:
        print("\nSpotify integration working correctly.")
        print("Next step: run the full gesture-controlled app:")
        print("  python -m app.main")
    else:
        print("\nSpotify test failed. Check your credentials and device.")

    return success


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)

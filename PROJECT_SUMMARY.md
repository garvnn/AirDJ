# AirDJ - Project Summary

## Overview

AirDJ is a desktop app that controls Spotify playback with hand gestures, detected locally via a webcam.

**Privacy-First:** All processing is 100% local. No video leaves your machine.

---

## Implemented Features

### Core Functionality
- Real-time hand gesture detection (MediaPipe Hands, legacy Solutions API)
- Spotify playback control (Play/Pause/Next/Previous/Seek/Volume)
- Minimal OpenCV overlay UI
- Configurable thresholds and timing
- Debouncing and rate limiting
- Clean shutdown handling

### Gesture Mapping
- 0 fingers (fist) -> Pause
- 5 fingers (open hand) -> Play
- 1 finger -> Previous track
- 2 fingers -> Next track
- 3 fingers -> Seek back 10s
- 4 fingers -> Seek forward 10s
- Pinch, then raise or lower the hand -> Volume control
- Poses must be held briefly, so in-between poses are ignored
- State machine to avoid repeat actions until the hand leaves the frame
- Configurable rate limiting

### UI/UX
- Top-right: Gesture info and finger count
- Bottom-left: Last action
- Bottom-right: Now playing
- Instruction overlay (toggle with 'i')
- Keyboard controls (q/ESC/r)

---

## Project Structure

```
airdj/
├── app/
│   ├── main.py              # Main application loop
│   ├── gestures/
│   │   ├── detector.py      # MediaPipe hand detection
│   │   └── mapper.py        # Gesture -> action mapping
│   ├── spotify/
│   │   ├── client.py        # Spotify Web API client
│   │   └── worker.py        # Background thread for Spotify requests
│   ├── ui/
│   │   └── overlay.py       # OpenCV overlay
│   └── utils/
│       ├── timer.py         # Debounce/rate-limit
│       └── logging.py       # Structured logging
├── tests/
│   ├── test_timer.py
│   ├── test_gesture_detector.py
│   ├── test_gesture_mapper.py
│   ├── test_spotify_worker.py
│   └── test_main.py
├── test_spotify_only.py     # Manual Spotify-only smoke test (no webcam needed)
├── config.yaml              # Configuration
├── .env.example             # Spotify credentials template
├── requirements.txt         # Dependencies
├── README.md                # Full documentation
├── QUICKSTART.md             # 5-minute setup guide
├── CONTRIBUTING.md           # Contribution guidelines
└── run.py                    # Convenience launcher
```

---

## Testing

**Test Coverage:**
- Timer utilities (DebounceTimer, RateLimiter, SilenceWindow)
- Finger counting and pose recognition, on made-up landmarks for both hands
- Gesture mapping logic, including hold time, repeats, seek and volume
- Background Spotify worker and the frame loop, with a fake Spotify client

**Not covered by automated tests** (require a live webcam, Spotify account, or mocking that hasn't been built yet):
- Hand detection on real video
- Spotify client (`SpotifyClient`) — verify manually with `python test_spotify_only.py`
- Overlay rendering

**Run tests:**
```bash
pytest # All tests
pytest tests/test_timer.py -v # Specific file
```

---

## Technical Highlights

### Architecture
- **Two threads:** Video and gestures run in the main loop (~24 FPS); Spotify requests run in the background, so the video never waits on them
- **Modular components:** Clean separation of concerns
- **Type hints:** Throughout codebase for better IDE support
- **Structured logging:** EventLogger for key events

### Performance
- **Frame skip:** Configurable to reduce CPU usage
- **Rate limiting:** Prevents action spam
- **Graceful degradation:** Missing Spotify credentials disable gesture actions instead of crashing

### Error Handling
- **Graceful fallbacks:** Spotify errors are caught per-call and logged, not fatal
- **Safe cleanup:** Proper resource release on exit

---

## Not Yet Built (Roadmap)

- Configurable gesture remapping via `config.yaml`
- Hold-to-scrub continuous rewind/fast-forward
- Swipe-based seek (motion instead of static hand poses)
- Device switching by gesture
- System tray / minimized mode
- Automated tests for `SpotifyClient`
- CI (no GitHub Actions workflow exists yet)

---

## Tech Stack

- **Python 3.11/3.12** (MediaPipe's legacy Solutions API doesn't ship wheels for 3.13+)
- **OpenCV** - Video capture & UI
- **MediaPipe 0.10.21** - Hand detection
- **Spotipy** - Spotify Web API
- **python-dotenv** - Environment config
- **PyYAML** - Configuration management
- **pytest** - Testing framework

---

## Deployment Notes

### Requirements
- Python 3.11 or 3.12
- Webcam
- Spotify Premium account

### Performance Tips
- Adjust `frame_skip` in config for lower-end hardware
- Use `target_fps: 15` for slower machines
- Disable overlay with `use_overlay: false` for headless

---

## Credits

Built with:
- Google MediaPipe for hand-tracking ML models
- Spotipy for Spotify integration
- OpenCV community for computer vision tools

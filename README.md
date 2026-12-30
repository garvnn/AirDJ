# AirDJ - Touchless Spotify Control

AirDJ is a desktop app that lets you control Spotify playback with hand gestures — no keyboard, no mouse, no touching anything.

**Privacy First**: All processing happens locally on your machine. Your webcam feed never leaves your computer.

---

## Features

Control Spotify playback with intuitive hand gestures:
- **0 fingers (fist)** -> Pause
- **5 fingers (open hand)** -> Play
- **1 finger** -> Previous track
- **2 fingers** -> Next track
- **3 fingers** -> Seek back 10s
- **4 fingers** -> Seek forward 10s
- **Pinch and hold, then raise or lower your hand** -> Volume up or down

Either hand works. Hold a pose for about 0.3 seconds to trigger it. To repeat a gesture, lower your hand out of view and show it again. After you let go of a pinch, the first pose your hand relaxes into is ignored.

### Overlay UI
- **Top-right**: Current gesture and finger count
- **Bottom-left**: Last Spotify action
- **Bottom-right**: Now playing track info

---

## Quick Start

### Prerequisites
- **Python 3.11 or 3.12** (MediaPipe's legacy hand-tracking API, which this app uses, doesn't ship wheels for 3.13+)
- Webcam
- Spotify Premium account (required for playback control via the Web API)
- macOS, Linux, or Windows

### Installation

1. **Clone this repository**
```bash
git clone https://github.com/garvnn/AirDJ.git
cd airdj
```

2. **Create a virtual environment** (recommended)
```bash
python3.11 -m venv venv
source venv/bin/activate # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up Spotify API credentials**

   a. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard/)

   b. Click "Create an App"

   c. Fill in the app name and description

   d. Add `http://127.0.0.1:8888/callback` as a Redirect URI

   e. Copy your **Client ID** and **Client Secret**

5. **Create `.env` file**
```bash
cp .env.example .env
```

Edit `.env` and add your credentials:
```env
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

6. **Configure settings** (optional)

Edit `config.yaml` to customize:
- Volume step size
- Seek jump size
- Gesture rate limiting / pinch sensitivity
- Camera settings

---

## Usage

### Running the App

```bash
python -m app.main
```

**On first run**, you'll be prompted to authenticate with Spotify in your browser. Grant the requested permissions.

### Requirements
- **Spotify must be playing** on an active device (desktop app, phone, web player, etc.)
- Your **webcam** must be accessible
- Ensure good **lighting** for best hand detection

### Keyboard Controls
- **`i`** - Toggle instruction overlay
- **`r`** - Reset state (clear timers)
- **`q` or `ESC`** - Quit application

---

## Configuration

### `config.yaml` Options

```yaml
gestures:
  volume_step: 5 # Smallest volume change to send (0-100)
  volume_range: 0.5 # Hand travel for 0-100% volume (fraction of frame height)
  seek_seconds: 10 # Seek jump size (3 fingers = back, 4 fingers = forward)
  hold_seconds: 0.3 # How long to hold a pose before it triggers
  rate_limit_seconds: 1.0 # Minimum time between actions
  pinch_threshold: 0.05 # Sensitivity for pinch detection
  enabled: true

ui:
  use_overlay: true # Show status overlay
  show_video: true # Display video window
  camera_index: 0 # Webcam index
  target_fps: 24
  frame_skip: 1 # Process every Nth frame

logging:
  level: INFO # DEBUG, INFO, WARNING, ERROR
  log_to_file: false
  log_file: airdj.log
```

---

## Troubleshooting

### "No active Spotify device found"
- **Solution**: Open Spotify and start playing any track, then restart AirDJ

### "Camera not found" / Black screen
- **Check**: Another app might be using your webcam
- **Try**: Change `camera_index` in `config.yaml` (try 0, 1, 2)
- **macOS**: Grant camera permissions in System Preferences -> Security & Privacy

### Gestures not detected
- **Lighting**: Ensure good lighting on your hands
- **Distance**: Keep hand 1-3 feet from camera
- **Background**: Use a contrasting background
- **Hold time**: Hold the pose still for about 0.3 seconds (`hold_seconds`)
- **Rate limiting**: Wait 1 second between gestures

### `ModuleNotFoundError: No module named 'mediapipe'` or `AttributeError: module 'mediapipe' has no attribute 'solutions'`
- Make sure you're using **Python 3.11 or 3.12** and installed from `requirements.txt` (which pins `mediapipe==0.10.21`). Newer MediaPipe releases (0.10.30+, 1.0.0) removed the legacy `solutions` API this app relies on.

### Spotify authentication fails
- **Check**: Credentials in `.env` are correct
- **Scopes**: Ensure your app has `user-read-playback-state` and `user-modify-playback-state`
- **Cache**: Delete `.cache*` files and re-authenticate

### Volume control does nothing
- Some devices (notably phones) don't support remote volume control via the Spotify Web API. Try controlling from a desktop/web player device instead.

---

## Testing

Run the test suite:
```bash
pytest tests/
```

Run specific test file:
```bash
pytest tests/test_timer.py -v
```

There's also a standalone manual script for testing Spotify controls directly, without needing gesture detection or a webcam:
```bash
python test_spotify_only.py
```

---

## Architecture

```
app/
├── main.py              # Main application loop
├── gestures/
│   ├── detector.py      # MediaPipe hand detection
│   └── mapper.py        # Gesture -> action mapping
├── spotify/
│   ├── client.py        # Spotify Web API wrapper
│   └── worker.py        # Background thread for Spotify requests
├── ui/
│   └── overlay.py       # OpenCV overlay rendering
└── utils/
    ├── timer.py         # Debounce/rate-limit utilities
    └── logging.py       # Structured logging
```

---

## Future Enhancements (Roadmap)

- [ ] Configurable gesture remapping via `config.yaml`
- [ ] Hold-to-scrub continuous rewind/fast-forward
- [ ] Swipe-based seek (motion instead of static hand poses)
- [ ] Device switching by gesture
- [ ] System tray / minimized mode
- [ ] Packaged standalone executable (PyInstaller)

---

## Tech Stack

- **Python 3.11/3.12** - Core language
- **OpenCV** - Video capture and UI overlay
- **MediaPipe** (0.10.21) - Hand detection (Google ML)
- **Spotipy** - Spotify Web API client
- **python-dotenv** - Environment variable management
- **PyYAML** - Configuration management

---

## Contributing

This is an MVP project, but contributions are welcome! Areas for improvement:
- Better gesture recognition accuracy
- Migrating off MediaPipe's legacy Solutions API to the newer Tasks API
- UI/UX enhancements
- Performance optimizations
- Cross-platform compatibility fixes

---

## License

MIT License — see [LICENSE](LICENSE).

**Note**: This application requires a Spotify Premium account for playback control features.

---

## Acknowledgments

- **MediaPipe** by Google for hand-tracking ML models
- **Spotipy** for the excellent Spotify API wrapper
- **OpenCV** community for computer vision tools

---

## Support

For issues and questions:
1. Check the **Troubleshooting** section
2. Review `config.yaml` settings
3. Run with `DEBUG` logging to see detailed events

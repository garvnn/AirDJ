# AirDJ Quick Start Guide

## Get Running in 5 Minutes

### 1. Install Dependencies (1 min)
```bash
git clone https://github.com/garvnn/AirDJ.git
cd airdj
python3.11 -m venv venv
source venv/bin/activate # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

> Requires **Python 3.11 or 3.12** — MediaPipe's legacy hand-tracking API (pinned at `mediapipe==0.10.21`) doesn't ship wheels for 3.13+.

### 2. Setup Spotify (2 min)
1. Visit: https://developer.spotify.com/dashboard/
2. Create an app
3. Add redirect URI: `http://127.0.0.1:8888/callback`
4. Copy Client ID & Secret

### 3. Configure (1 min)
```bash
cp .env.example .env
# Edit .env with your credentials
```

### 4. Run! (1 min)
```bash
python -m app.main
# or
./run.py
```

**First run**: Browser opens for Spotify auth -> Grant permissions -> You're ready!

---

## Controls Cheat Sheet

### Hand Gestures -> Spotify
```
Fist (0 fingers)  -> Pause
Open Hand (5)      -> Play
One Finger         -> Previous Track
Two Fingers        -> Next Track
Three Fingers      -> Seek back 10s
Four Fingers       -> Seek forward 10s
Pinch, then move   -> Volume (raise/lower hand)
```

### Keyboard
```
i      -> Toggle instructions
r      -> Reset timers
q/ESC  -> Quit
```

---

## Gesture Tips

- Hold each pose for about 0.3 seconds
- To repeat a gesture, lower your hand out of view first

**For Best Detection:**
- Keep your hand 1-3 feet from the camera
- Ensure good lighting
- Use a plain, contrasting background

---

## Quick Config Tweaks

Edit `config.yaml`:

```yaml
gestures:
  volume_range: 0.3 # Less hand movement for the full volume range (default: 0.5)
  hold_seconds: 0.5 # Fewer accidental triggers (default: 0.3)
  seek_seconds: 15 # Bigger seek jumps (default: 10)
  rate_limit_seconds: 1.0 # Minimum time between gesture actions
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "No active device" | Start Spotify, play something |
| Camera not working | Check permissions, try `camera_index: 1` in config |
| Gestures not detected | Better lighting, keep hand 1-3 ft from camera |
| `mediapipe` import errors | Confirm you're on Python 3.11/3.12 and installed via `requirements.txt` |

---

## What to Expect

**CPU Usage:** ~10-30% (depending on your system)
**Camera:** 640x480 @ ~24 FPS
**Memory:** ~200-400 MB

**Works best with:** Good lighting, clean background, one hand clearly in frame

---

**Need More Help?** See full README.md for detailed documentation!

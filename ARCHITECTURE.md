# AirDJ Architecture

## System Architecture

```
+-----------------------------------------------------------+
|                        AirDJ App                           |
|                     (app/main.py)                          |
+-----------------------------------------------------------+
                            |
        +-------------------+-------------------+
        |                   |                   |
        v                   v                   v
+--------------+   +--------------+   +--------------+
|   Camera     |   |   Spotify    |   |   Display    |
|  (OpenCV)    |   |   Web API    |   |   Window     |
+--------------+   +--------------+   +--------------+
        |                   |                   |
        v                   v                   v
+--------------+   +--------------+   +--------------+
|   MediaPipe  |   |   Spotipy    |   |   OpenCV     |
|    Hands     |   |   Client     |   |   Overlay    |
+--------------+   +--------------+   +--------------+
```

## Module Dependencies

```
main.py
├── gestures/
│   ├── detector.py (MediaPipe Hands)
│   └── mapper.py (Actions, Rate Limiting)
├── spotify/
│   ├── client.py (OAuth, Playback Control, Seek)
│   └── worker.py (Background Thread for Requests and Polling)
├── ui/
│   └── overlay.py (Status Display)
└── utils/
    ├── timer.py (Utilities)
    └── logging.py (Event Tracking)
```

## Data Flow

### Camera Frame Processing Loop

```
Capture Frame
      |
      v
Process Frame (24 FPS)
      |
      +--> Hand Detect --> Finger Count / Pinch Distance / Gesture Type
      |
      v
Gesture Mapper ----> SpotifyWorker queue (returns immediately)
      |
      v
Update UI Overlay <---- latest track info from SpotifyWorker
```

### Spotify Thread

`SpotifyWorker` owns all Spotify requests once the main loop starts. It sends
queued commands in order and polls playback state every 1.5 seconds in between.
A slow or rate-limited request delays the next command, but never the video.

## Gesture Detection Pipeline

```
Raw Frame
    |
    v
MediaPipe Hands Detection
    |
    +-> Hand Landmarks (21 points)
    |
    v
Finger Counting Logic
    |
    +-> Compare tip/pip positions
    +-> Thumb: is the tip further from the pinky knuckle than its joint?
        (works for either hand)
    |
    v
Gesture Recognition
    |
    +-> fist, one_finger, two_fingers, three_fingers, four_fingers, open_hand
    +-> pinch distance calculation
    |
    v
Gesture Mapper
    |
    +-> Check pose was held long enough
    +-> Pinch: enter volume mode, hand height sets the volume
    +-> Check state (avoid repeats until the hand leaves)
    +-> Check rate limit
    +-> Map gesture to action
    |
    v
Execute Action (on the Spotify thread)
    |
    +-> Spotify API call (play/pause/next/previous/seek/volume)
```

## Timing & State Management

### Hold Time

`GestureMapper` uses a `DebounceTimer` to wait until a pose has been held for
`hold_seconds`. A second one tracks how long the hand (or a pinch, in volume
mode) has been missing, so a few dropped frames don't count as letting go.

### Rate Limiting

```python
class RateLimiter:
    interval: float          # Minimum seconds between actions
    last_action_time: float  # Timestamp of last action

    def can_act() -> bool:
        return (now - last_action_time) >= interval
```

## UI Overlay Layout

```
+----------------------------------------------------------+
|                                  Gesture: open_hand       |
|                                  Fingers: 5                |
|                                                            |
|                    VIDEO FEED                              |
|                  (with landmarks)                          |
|                                                            |
| Last: Play              Song Name                          |
|                          Artist Name                       |
+----------------------------------------------------------+

Legend:
- Top-right: Gesture info
- Bottom-left: Last Spotify action
- Bottom-right: Now playing info
```

## Configuration Flow

```
config.yaml
    |
    v
YAML Parser
    |
    +-> gestures: {...}
    +-> ui: {...}
    +-> logging: {...}
    |
    v
Component Initialization
    |
    +-> GestureMapper(rate_limit, volume_step, seek_seconds, hold_seconds, volume_range)
    +-> OverlayUI(enabled, font_scale)
```

## Startup Sequence

```
1. Load config.yaml
2. Load .env variables
3. Setup logging
4. Initialize components:
   - Camera (OpenCV)
   - Hand detector (MediaPipe)
   - Spotify client (OAuth)
5. Verify Spotify device
6. Enter main loop
```

## Main Loop (24 FPS)

```python
while running:
    # Capture frame
    frame = camera.read()

    # Process gestures
    hands = hand_detector.detect(frame)
    gesture = recognize_gesture(hands)
    action = map_gesture(gesture)
    if action:
        spotify_worker.submit(action)  # Doesn't wait

    # Update UI
    frame = overlay.draw(frame, gesture_info, spotify_worker.track_info)

    # Display
    cv2.imshow("AirDJ", frame)

    # Handle keyboard
    key = cv2.waitKey(1)
    if key == 'q': break
```

## Extension Points

### Adding New Gestures

```python
# 1. Add to gesture_map in mapper.py
self.gesture_map["custom_gesture"] = Action.CUSTOM

# 2. Implement in Spotify client
def custom_action(self):
    # Your logic here
    pass

# 3. Add to execute_action()
elif action == Action.CUSTOM:
    return spotify_client.custom_action()
```

## Performance Considerations

### CPU Usage Optimization
- Frame skipping (process every Nth frame)
- Lower camera resolution (640x480 default)
- Reduced FPS target (24 -> 15)

### Memory Management
- Single frame buffer
- No video recording/storage
- Lightweight overlay rendering

### Network Usage
- Spotify API: ~40 requests/minute for playback state, plus one or two per action
- No video streaming
- OAuth token caching

---

## Design Patterns Used

1. **Strategy**: Rate-limited action dispatch per gesture
2. **State Machine**: Gesture repeat prevention (pinch tracking, last-gesture debounce)
3. **Factory**: Create components from config
4. **Timer Pattern**: Debouncing and rate limiting

---

## Known Constraints

- **MediaPipe pin**: `app/gestures/detector.py` uses MediaPipe's legacy `mp.solutions.hands` API. MediaPipe removed this API starting at 0.10.30 (and in the 1.0.0 Tasks-API rewrite), so `requirements.txt` pins `mediapipe==0.10.21` — the last release with `solutions` support. That version only ships wheels for **Python 3.11/3.12**. Migrating `detector.py` to the new `mediapipe.tasks.python.vision.HandLandmarker` API would remove this constraint but is a real rewrite, not a dependency bump — tracked as a roadmap item in README.md.
- No persistence layer exists — the app is entirely in-memory/stateless between runs aside from Spotipy's own OAuth token cache (`.cache*`).

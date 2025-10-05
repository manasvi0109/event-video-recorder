# Event-Based Video Recording System

A video recording system that uses AI-based event detection to automatically capture and save video clips when specific events occur. Built for driver monitoring and fleet management applications.

## Quick Start

### Installation

1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

2. **Verify Installation**
```bash
python main.py --mode stats
```

### Basic Usage

**Start Recording (Webcam)**
```bash
python main.py --mode record
```
- Press `s` to manually trigger an event
- Press `q` to quit

**View Recorded Events**
```bash
python main.py --mode list
```

**Start Web Dashboard**
```bash
python src/api_server.py
```
Open browser: http://localhost:5000/

## Features

- Continuous video buffering (last 15 seconds)
- Automatic 30-second clip saving (15s before + 15s after event)
- Mock AI event detection with 6 event types
- GPS coordinate simulation
- Web dashboard for event management
- REST API for programmatic access

**Event Types:**
- Hard Brake
- Rapid Acceleration
- Phone Use
- Drowsiness
- No Seatbelt
- Distracted Driving

## How It Works

```
Video Source → Circular Buffer → Event Detection → Save Clip + Metadata
```

1. **Video Buffer**: Continuously stores last 15 seconds of video
2. **Event Detector**: Monitors frames for events (simulated AI)
3. **Event Handler**: Saves 30-second clips when event detected
4. **Metadata Manager**: Stores event info (type, timestamp, GPS) in JSON

## Project Structure

```
event-video-recorder/
├── main.py                    # Main application
├── requirements.txt           # Dependencies
├── data/
│   ├── clips/                 # Saved video clips
│   └── metadata.json          # Event metadata
└── src/
    ├── video_buffer.py        # Circular buffer implementation
    ├── event_detector.py      # AI event detection (mock)
    ├── metadata_manager.py    # Metadata storage
    └── api_server.py          # Web dashboard & API
```

## Commands Reference

### Recording Modes

**Record from webcam:**
```bash
python main.py --mode record
```

**Record from video file:**
```bash
python main.py --mode record --source video.mp4
```

**Custom buffer times:**
```bash
python main.py --mode record --pre-seconds 10 --post-seconds 20
```

### View Events

**List all events:**
```bash
python main.py --mode list
```

**View specific event:**
```bash
python main.py --mode view --event-id evt_1234567890
```

**Show statistics:**
```bash
python main.py --mode stats
```

### Web Dashboard

**Start server:**
```bash
python src/api_server.py
```

**Custom port:**
```bash
python src/api_server.py --port 8080
```

**Access:**
- Dashboard: http://localhost:5000/
- API: http://localhost:5000/api/events

## API Endpoints

- `GET /` - Web dashboard
- `GET /api/events` - List all events
- `GET /api/events/<id>` - Get specific event
- `GET /api/stats` - System statistics
- `GET /api/download/<id>` - Download video clip
- `DELETE /api/events/<id>` - Delete event

## Configuration

### Event Detection

Edit `src/event_detector.py`:
```python
# Change detection probability (default: 0.01)
detector = EventDetector(detection_mode='random', detection_probability=0.05)

# Change detection mode
detector = EventDetector(detection_mode='periodic')  # Triggers every N frames
```

### Buffer Settings

Edit `main.py`:
```python
# Change buffer duration (default: 15s before, 15s after)
system = EventRecordingSystem(pre_seconds=20, post_seconds=10)
```

## Technical Details

### Video Buffer
- Uses Python `deque` for efficient circular buffer
- Thread-safe with locks for concurrent access
- Automatic FPS detection from video source

### Event Detection
- Random mode: Simulates AI with configurable probability
- Periodic mode: Triggers events at regular intervals
- Manual mode: User-triggered events only

### Metadata Storage
- JSON format for easy inspection
- GPS coordinates simulated (Faridabad, Haryana area)
- Includes event type, timestamp, confidence score

## Troubleshooting

**Camera not detected:**
```bash
# Try different camera index
python main.py --mode record --source 1
```

**Port already in use:**
```bash
# Use different port
python src/api_server.py --port 8080
```

**No events showing:**
- Events are randomly detected (low probability by default)
- Press `s` during recording to manually trigger events
- Or use periodic mode for testing

## Requirements

- Python 3.8+
- OpenCV (cv2)
- NumPy
- Flask
- See `requirements.txt` for complete list

## Design Decisions

**Why mock AI detection?**
- Simplifies demo without requiring YOLO model
- Easy to replace with real AI model later
- Configurable for testing different scenarios

**Why JSON for metadata?**
- Human-readable format
- Easy to inspect and debug
- Simple to migrate to database later

**Why circular buffer?**
- Memory efficient (fixed size)
- Fast operations (O(1) append/pop)
- Perfect for continuous recording

## Future Enhancements

- Real YOLO integration for actual AI detection
- Database support (SQLite/PostgreSQL)
- Real GPS integration via hardware
- Multi-camera support
- Cloud storage integration
- Advanced analytics dashboard

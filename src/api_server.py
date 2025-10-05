"""
Flask API Server for Event-Based Video Recording System
Provides REST API for viewing and managing recorded events
"""

from flask import Flask, jsonify, request, send_file, render_template_string
import os
import sys
from pathlib import Path

sys.path.append('src')
from metadata_manager import MetadataManager

app = Flask(__name__)
metadata_manager = MetadataManager()

# HTML Template for simple web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Event Recording System</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        h1 {
            color: #333;
            border-bottom: 3px solid #4CAF50;
            padding-bottom: 10px;
        }
        .stats {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .event-card {
            background: white;
            padding: 20px;
            margin-bottom: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border-left: 4px solid #4CAF50;
        }
        .event-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }
        .event-type {
            background: #4CAF50;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: bold;
        }
        .event-details {
            color: #666;
            font-size: 14px;
        }
        .download-btn {
            background: #2196F3;
            color: white;
            padding: 8px 20px;
            text-decoration: none;
            border-radius: 5px;
            display: inline-block;
            margin-top: 10px;
        }
        .download-btn:hover {
            background: #0b7dda;
        }
        .gps-info {
            background: #f9f9f9;
            padding: 10px;
            border-radius: 5px;
            margin-top: 10px;
            font-size: 13px;
        }
        .refresh-btn {
            background: #4CAF50;
            color: white;
            padding: 10px 20px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
        }
        .refresh-btn:hover {
            background: #45a049;
        }
    </style>
</head>
<body>
    <h1>🎥 Event Recording System Dashboard</h1>
    
    <div class="stats">
        <h2>System Statistics</h2>
        <p><strong>Total Events:</strong> <span id="total-events">Loading...</span></p>
        <p><strong>Event Types:</strong> <span id="event-types">Loading...</span></p>
        <button class="refresh-btn" onclick="location.reload()">🔄 Refresh</button>
    </div>
    
    <h2>Recent Events</h2>
    <div id="events-container">Loading events...</div>
    
    <script>
        // Fetch and display statistics
        fetch('/api/stats')
            .then(response => response.json())
            .then(data => {
                document.getElementById('total-events').textContent = data.total_events;
                if (data.event_types) {
                    const types = Object.entries(data.event_types)
                        .map(([type, count]) => `${type} (${count})`)
                        .join(', ');
                    document.getElementById('event-types').textContent = types;
                } else {
                    document.getElementById('event-types').textContent = 'None';
                }
            });
        
        // Fetch and display events
        fetch('/api/events')
            .then(response => response.json())
            .then(data => {
                const container = document.getElementById('events-container');
                
                if (data.events.length === 0) {
                    container.innerHTML = '<p>No events recorded yet.</p>';
                    return;
                }
                
                container.innerHTML = data.events.map(event => `
                    <div class="event-card">
                        <div class="event-header">
                            <span class="event-type">${event.event_type}</span>
                            <span>${new Date(event.timestamp).toLocaleString()}</span>
                        </div>
                        <div class="event-details">
                            <strong>Event ID:</strong> ${event.id}<br>
                            <strong>Duration:</strong> ${event.duration} seconds<br>
                            <strong>Confidence:</strong> ${(event.confidence * 100).toFixed(1)}%
                        </div>
                        <div class="gps-info">
                            📍 GPS: ${event.gps.latitude.toFixed(4)}, ${event.gps.longitude.toFixed(4)} | 
                            Speed: ${event.gps.speed} km/h | Altitude: ${event.gps.altitude}m
                        </div>
                        <a href="/api/download/${event.id}" class="download-btn">📥 Download Video</a>
                    </div>
                `).join('');
            });
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """Serve the web interface"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/events', methods=['GET'])
def get_events():
    """
    Get all events with optional filtering
    
    Query Parameters:
        - type: Filter by event type
        - limit: Limit number of results
    """
    event_type = request.args.get('type')
    limit = request.args.get('limit', type=int)
    
    if event_type:
        events = metadata_manager.get_events_by_type(event_type)
    else:
        events = metadata_manager.get_all_events()
    
    # Sort by timestamp (most recent first)
    events = sorted(events, key=lambda x: x['timestamp'], reverse=True)
    
    if limit:
        events = events[:limit]
    
    return jsonify({
        'success': True,
        'count': len(events),
        'events': events
    })


@app.route('/api/events/<event_id>', methods=['GET'])
def get_event(event_id):
    """Get a specific event by ID"""
    event = metadata_manager.get_event(event_id)
    
    if event:
        return jsonify({
            'success': True,
            'event': event
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Event not found'
        }), 404


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get system statistics"""
    stats = metadata_manager.get_statistics()
    return jsonify(stats)


@app.route('/api/download/<event_id>', methods=['GET'])
def download_clip(event_id):
    """Download video clip for an event"""
    event = metadata_manager.get_event(event_id)
    
    if not event:
        return jsonify({
            'success': False,
            'error': 'Event not found'
        }), 404
    
    # Build an absolute path to the data directory based on the project root
    # (api_server.py lives in the `src/` folder, project root is parent of that)
    project_root = Path(__file__).resolve().parent.parent
    video_path = project_root / 'data' / Path(event['video_file'])

    if not video_path.exists():
        return jsonify({
            'success': False,
            'error': 'Video file not found'
        }), 404
    # send_file accepts path-like objects in modern Flask, but convert to str for
    # older compatibility
    return send_file(
        str(video_path),
        as_attachment=True,
        download_name=f"{event['event_type']}_{event_id}.mp4"
    )


@app.route('/api/events/<event_id>', methods=['DELETE'])
def delete_event(event_id):
    """Delete an event"""
    event = metadata_manager.get_event(event_id)
    
    if not event:
        return jsonify({
            'success': False,
            'error': 'Event not found'
        }), 404
    
    # Delete video file
    video_path = os.path.join('data', event['video_file'])
    if os.path.exists(video_path):
        os.remove(video_path)
    
    # Delete metadata
    success = metadata_manager.delete_event(event_id)
    
    return jsonify({
        'success': success,
        'message': 'Event deleted successfully' if success else 'Failed to delete event'
    })


@app.route('/api/events/type/<event_type>', methods=['GET'])
def get_events_by_type(event_type):
    """Get all events of a specific type"""
    events = metadata_manager.get_events_by_type(event_type)
    
    return jsonify({
        'success': True,
        'event_type': event_type,
        'count': len(events),
        'events': events
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Event Recording System API',
        'version': '1.0.0'
    })


def run_server(host='0.0.0.0', port=5000, debug=False):
    """
    Run the Flask API server
    
    Args:
        host: Host address
        port: Port number
        debug: Enable debug mode
    """
    print("\n" + "=" * 60)
    print("Event Recording System - API Server")
    print("=" * 60)
    print(f"\n📡 Server starting on http://{host}:{port}")
    print("\nAvailable endpoints:")
    print(f"  Web Interface:     http://localhost:{port}/")
    print(f"  All Events:        http://localhost:{port}/api/events")
    print(f"  Specific Event:    http://localhost:{port}/api/events/<id>")
    print(f"  Statistics:        http://localhost:{port}/api/stats")
    print(f"  Download Clip:     http://localhost:{port}/api/download/<id>")
    print(f"  Health Check:      http://localhost:{port}/api/health")
    print("\n" + "=" * 60 + "\n")
    
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Event Recording System API Server')
    parser.add_argument('--host', default='0.0.0.0', help='Host address')
    parser.add_argument('--port', type=int, default=5000, help='Port number')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    run_server(host=args.host, port=args.port, debug=args.debug)
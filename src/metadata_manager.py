"""
Metadata Manager for Event-Based Video Recording
Handles storage and retrieval of event metadata
"""

import json
import os
from datetime import datetime
from pathlib import Path
import random

class MetadataManager:
    def __init__(self, metadata_file='data/metadata.json'):
        """
        Initialize metadata manager

        Args:
            metadata_file: Path to JSON file for storing metadata
        """
        self.metadata_file = metadata_file
        self.events = []

        # Create data directory if it doesn't exist
        metadata_dir = os.path.dirname(metadata_file)
        if metadata_dir:  # Only create directory if path has a directory component
            os.makedirs(metadata_dir, exist_ok=True)

        # Load existing metadata
        self._load_metadata()
    
    def _load_metadata(self):
        """Load metadata from file"""
        if os.path.exists(self.metadata_file):
            try:
                with open(self.metadata_file, 'r') as f:
                    data = json.load(f)
                    self.events = data.get('events', [])
                print(f"✓ Loaded {len(self.events)} existing events")
            except Exception as e:
                print(f"⚠ Error loading metadata: {e}")
                self.events = []
        else:
            print("ℹ No existing metadata file found")
    
    def _save_metadata(self):
        """Save metadata to file"""
        try:
            with open(self.metadata_file, 'w') as f:
                json.dump({'events': self.events}, f, indent=2, default=str)
            return True
        except Exception as e:
            print(f"✗ Error saving metadata: {e}")
            return False
    
    def add_event(self, event_type, video_file, duration=30, additional_data=None):
        """
        Add a new event to metadata
        
        Args:
            event_type: Type of event (e.g., 'hard_brake')
            video_file: Path to saved video clip
            duration: Duration of clip in seconds
            additional_data: Any additional metadata
            
        Returns:
            event_id: Unique identifier for the event
        """
        timestamp = datetime.now()
        event_id = f"evt_{int(timestamp.timestamp())}"
        
        # Simulate GPS coordinates (Faridabad, Haryana area)
        gps_coords = self._simulate_gps()
        
        event_metadata = {
            'id': event_id,
            'event_type': event_type,
            'timestamp': timestamp.isoformat(),
            'video_file': video_file,
            'duration': duration,
            'gps': gps_coords,
            'confidence': random.uniform(0.75, 0.99)  # Mock confidence
        }
        
        # Add any additional data
        if additional_data:
            event_metadata.update(additional_data)
        
        self.events.append(event_metadata)
        self._save_metadata()
        
        print(f"✓ Event metadata saved: {event_id}")
        return event_id
    
    def _simulate_gps(self):
        """
        Simulate GPS coordinates (near Faridabad, Haryana)
        
        Returns:
            Dictionary with latitude and longitude
        """
        # Base coordinates: Faridabad, Haryana
        base_lat = 28.4089
        base_lon = 77.3178
        
        # Add small random offset to simulate movement
        lat_offset = random.uniform(-0.01, 0.01)
        lon_offset = random.uniform(-0.01, 0.01)
        
        return {
            'latitude': round(base_lat + lat_offset, 6),
            'longitude': round(base_lon + lon_offset, 6),
            'altitude': round(random.uniform(200, 250), 1),  # meters
            'speed': round(random.uniform(0, 80), 1)  # km/h
        }
    
    def get_event(self, event_id):
        """
        Retrieve a specific event by ID
        
        Args:
            event_id: Event identifier
            
        Returns:
            Event metadata dictionary or None
        """
        for event in self.events:
            if event['id'] == event_id:
                return event
        return None
    
    def get_all_events(self):
        """
        Get all events
        
        Returns:
            List of all event metadata
        """
        return self.events
    
    def get_events_by_type(self, event_type):
        """
        Get all events of a specific type
        
        Args:
            event_type: Type of event to filter
            
        Returns:
            List of matching events
        """
        return [e for e in self.events if e['event_type'] == event_type]
    
    def get_recent_events(self, count=10):
        """
        Get most recent events
        
        Args:
            count: Number of events to return
            
        Returns:
            List of recent events
        """
        return sorted(self.events, key=lambda x: x['timestamp'], reverse=True)[:count]
    
    def delete_event(self, event_id):
        """
        Delete an event from metadata
        
        Args:
            event_id: Event identifier
            
        Returns:
            True if deleted, False otherwise
        """
        initial_count = len(self.events)
        self.events = [e for e in self.events if e['id'] != event_id]
        
        if len(self.events) < initial_count:
            self._save_metadata()
            print(f"✓ Event {event_id} deleted")
            return True
        
        print(f"✗ Event {event_id} not found")
        return False
    
    def get_statistics(self):
        """
        Get statistics about events
        
        Returns:
            Dictionary with statistics
        """
        if not self.events:
            return {'total_events': 0}
        
        event_types = {}
        for event in self.events:
            event_type = event['event_type']
            event_types[event_type] = event_types.get(event_type, 0) + 1
        
        return {
            'total_events': len(self.events),
            'event_types': event_types,
            'first_event': self.events[0]['timestamp'] if self.events else None,
            'latest_event': self.events[-1]['timestamp'] if self.events else None
        }
    
    def export_csv(self, output_file='data/events.csv'):
        """
        Export events to CSV format
        
        Args:
            output_file: Path to output CSV file
        """
        try:
            import csv
            
            with open(output_file, 'w', newline='') as f:
                if not self.events:
                    print("No events to export")
                    return
                
                writer = csv.DictWriter(f, fieldnames=self.events[0].keys())
                writer.writeheader()
                writer.writerows(self.events)
            
            print(f"✓ Events exported to {output_file}")
        except Exception as e:
            print(f"✗ Error exporting to CSV: {e}")


def test_metadata_manager():
    """Test the metadata manager"""
    print("Testing Metadata Manager...\n")
    
    # Initialize manager
    manager = MetadataManager('test_metadata.json')
    
    # Add sample events
    print("Adding sample events...")
    event_ids = []
    
    for i in range(3):
        event_type = random.choice(['hard_brake', 'phone_use', 'drowsiness'])
        video_file = f'clips/test_clip_{i}.mp4'
        event_id = manager.add_event(event_type, video_file, duration=30)
        event_ids.append(event_id)
    
    print(f"\n✓ Added {len(event_ids)} events\n")
    
    # Get all events
    print("All events:")
    for event in manager.get_all_events():
        print(f"  - {event['id']}: {event['event_type']} at {event['timestamp']}")
    
    # Get statistics
    print("\nStatistics:")
    stats = manager.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Get specific event
    print(f"\nRetrieving event {event_ids[0]}:")
    event = manager.get_event(event_ids[0])
    print(json.dumps(event, indent=2, default=str))
    
    # Export to CSV
    print("\nExporting to CSV...")
    manager.export_csv('test_events.csv')
    
    print("\n✓ Test completed!")


if __name__ == "__main__":
    test_metadata_manager()
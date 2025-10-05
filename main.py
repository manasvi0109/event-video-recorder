"""
Main Application: Event-Based Video Recording System
Integrates video buffering, event detection, and metadata management
"""

import cv2
import sys
import os
import argparse
from datetime import datetime
import time
# For console keypress detection on Windows
try:
    import msvcrt
except Exception:
    msvcrt = None
import threading

# Import our modules
sys.path.append('src')
from video_buffer import VideoBuffer
from event_detector import EventDetector
from metadata_manager import MetadataManager


class EventRecordingSystem:
    def __init__(self, video_source=0, pre_seconds=15, post_seconds=15):
        """
        Initialize the event recording system
        
        Args:
            video_source: Video source (0 for webcam, or path to video file)
            pre_seconds: Seconds to capture before event
            post_seconds: Seconds to capture after event
        """
        print("=" * 60)
        print("Event-Based Video Recording System")
        print("=" * 60)
        
        self.video_source = video_source
        self.pre_seconds = pre_seconds
        self.post_seconds = post_seconds
        
        # Initialize components
        print("\n[1/3] Initializing video buffer...")
        self.video_buffer = VideoBuffer(
            pre_event_seconds=pre_seconds,
            post_event_seconds=post_seconds,
            fps=30
        )
        
        print("[2/3] Initializing event detector...")
        self.event_detector = EventDetector(detection_mode='random')
        
        print("[3/3] Initializing metadata manager...")
        self.metadata_manager = MetadataManager()
        
        # Create clips directory
        os.makedirs('data/clips', exist_ok=True)
        
        self.running = False
        self.event_count = 0
        # Thread management for saving clips
        self._save_lock = threading.Lock()
        self._save_thread = None
        
        print("\n✓ System initialization complete!\n")
    
    def start(self):
        """Start the recording system"""
        try:
            print("Starting video capture...")
            self.video_buffer.start_capture(self.video_source)
            
            print("\n" + "=" * 60)
            print("SYSTEM ACTIVE - Monitoring for events")
            print("=" * 60)
            print("\nControls:")
            print("  - Press 'q' to quit")
            print("  - Press 's' to manually trigger an event")
            print("  - Press 'i' to show system info")
            print("\nWaiting for events...\n")
            
            self.running = True
            try:
                self._main_loop()
            except KeyboardInterrupt:
                # Allow Ctrl+C to stop the system gracefully
                print("\nKeyboard interrupt received. Shutting down...")
                self.running = False
            
        except Exception as e:
            print(f"\n✗ Error: {e}")
        finally:
            self.cleanup()
    
    def _main_loop(self):
        """Main processing loop"""
        frame_count = 0
        last_status_update = time.time()
        
        while self.running:
            # Capture frame
            try:
                ret, frame = self.video_buffer.add_frame()
            except KeyboardInterrupt:
                print("\nKeyboard interrupt received during frame capture. Shutting down...")
                self.running = False
                break

            if not ret:
                print("\n✗ Failed to capture frame. Stopping...")
                break
            
            frame_count += 1
            
            # Check for events
            event_detected, event_type = self.event_detector.detect_event(frame)
            
            if event_detected:
                self._handle_event(event_type, frame_count)
            
            # Display frame
            display_frame = self._add_overlay(frame, frame_count)
            cv2.imshow('Event Recording System', display_frame)
            
            # Periodic status update
            if time.time() - last_status_update > 5:
                self._print_status()
                last_status_update = time.time()
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("\n\nShutting down...")
                self.running = False
            elif key == ord('s'):
                print("\n[MANUAL TRIGGER] Simulating event...")
                self._handle_event('manual_trigger', frame_count)
            elif key == ord('i'):
                self._show_system_info()
            elif key == ord('d'):
                # Dump capture diagnostics
                info = self.video_buffer.capture_info()
                print("\nCapture diagnostics:")
                for k, v in info.items():
                    print(f"  - {k}: {v}")

            # Also check for console key presses (useful if the GUI window is not focused)
            if msvcrt:
                try:
                    if msvcrt.kbhit():
                        ch = msvcrt.getwch()
                        if ch.lower() == 'q':
                            print("\n\nShutting down (console)...")
                            self.running = False
                        elif ch.lower() == 's':
                            print("\n[MANUAL TRIGGER] Simulating event... (console)")
                            self._handle_event('manual_trigger', frame_count)
                        elif ch.lower() == 'i':
                            self._show_system_info()
                except Exception:
                    pass
    
    def _handle_event(self, event_type, frame_count):
        """
        Handle detected event
        
        Args:
            event_type: Type of event detected
            frame_count: Current frame number
        """
        self.event_count += 1
        timestamp = datetime.now()
        
        print(f"\n{'=' * 60}")
        print(f"🚨 EVENT #{self.event_count}: {event_type}")
        print(f"   Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Frame: #{frame_count}")
        print(f"{'=' * 60}")
        
        # Generate output filename
        filename = f"evt_{int(timestamp.timestamp())}_{event_type}.mp4"
        output_path = os.path.join('data/clips', filename)

        # Save video clip in background so main loop can keep handling keys
        print("📹 Saving video clip (background)...")

        def _save_and_record():
            try:
                success = self.video_buffer.save_event_clip(output_path, {'type': event_type})

                # If the user requested stop while saving (pressed 'q'), propagate to main loop
                if getattr(self.video_buffer, 'stop_requested', False):
                    print("Stopping main loop due to user request during save...")
                    self.running = False

                if success:
                    # Add metadata
                    relative_path = f"clips/{filename}"
                    event_id = self.metadata_manager.add_event(
                        event_type=event_type,
                        video_file=relative_path,
                        duration=self.pre_seconds + self.post_seconds,
                        additional_data={
                            'frame_number': frame_count,
                            'detection_method': self.event_detector.detection_mode
                        }
                    )

                    print(f"✓ Event saved: {event_id}")
                    print(f"✓ Video: {output_path}")
                else:
                    print("✗ Failed to save video clip")
            finally:
                # release the save lock when finished
                with self._save_lock:
                    self._save_thread = None

        # Prevent concurrent saves
        with self._save_lock:
            if self._save_thread and self._save_thread.is_alive():
                print("A save is already in progress; skipping this event save.")
                return
            t = threading.Thread(target=_save_and_record, daemon=True)
            self._save_thread = t
            t.start()
        
        print(f"{'=' * 60}\n")
    
    def _add_overlay(self, frame, frame_count):
        """
        Add informational overlay to frame
        
        Args:
            frame: Video frame
            frame_count: Current frame number
            
        Returns:
            Frame with overlay
        """
        display_frame = frame.copy()
        
        # Add text overlay
        font = cv2.FONT_HERSHEY_SIMPLEX
        
        # System status
        status_text = f"RECORDING | Frame: {frame_count} | Events: {self.event_count}"
        cv2.putText(display_frame, status_text, (10, 30), 
                   font, 0.6, (0, 255, 0), 2)
        
        # Buffer status
        buffer_status = self.video_buffer.get_buffer_status()
        buffer_text = f"Buffer: {buffer_status['frames_in_buffer']}/{buffer_status['max_buffer_size']}"
        cv2.putText(display_frame, buffer_text, (10, 60), 
                   font, 0.6, (255, 255, 0), 2)
        
        # Timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cv2.putText(display_frame, timestamp, (10, display_frame.shape[0] - 20), 
                   font, 0.6, (255, 255, 255), 2)
        
        return display_frame
    
    def _print_status(self):
        """Print system status"""
        buffer_status = self.video_buffer.get_buffer_status()
        print(f"[Status] Events: {self.event_count} | "
              f"Buffer: {buffer_status['frames_in_buffer']}/{buffer_status['max_buffer_size']} frames")
    
    def _show_system_info(self):
        """Display system information"""
        print("\n" + "=" * 60)
        print("SYSTEM INFORMATION")
        print("=" * 60)
        
        # Buffer info
        buffer_status = self.video_buffer.get_buffer_status()
        print(f"\nVideo Buffer:")
        print(f"  - Buffer size: {buffer_status['max_buffer_size']} frames")
        print(f"  - Buffer duration: {buffer_status['buffer_duration_seconds']:.1f} seconds")
        print(f"  - Current fill: {buffer_status['frames_in_buffer']} frames")
        
        # Event stats
        stats = self.metadata_manager.get_statistics()
        print(f"\nEvent Statistics:")
        print(f"  - Total events: {stats['total_events']}")
        if 'event_types' in stats:
            print(f"  - Event types:")
            for event_type, count in stats['event_types'].items():
                print(f"    • {event_type}: {count}")
        
        print(f"\nCurrent Session:")
        print(f"  - Events detected: {self.event_count}")
        print(f"  - Detection mode: {self.event_detector.detection_mode}")
        
        print("=" * 60 + "\n")
    
    def cleanup(self):
        """Cleanup resources"""
        print("\nCleaning up...")
        self.video_buffer.release()
        
        # Show final statistics
        print("\n" + "=" * 60)
        print("SESSION SUMMARY")
        print("=" * 60)
        print(f"Events recorded: {self.event_count}")
        
        stats = self.metadata_manager.get_statistics()
        print(f"Total events in database: {stats['total_events']}")
        
        print("\n✓ System shutdown complete")
        print("=" * 60 + "\n")


def list_events(metadata_manager):
    """List all recorded events"""
    events = metadata_manager.get_all_events()
    
    if not events:
        print("No events recorded yet.")
        return
    
    print("\n" + "=" * 80)
    print("RECORDED EVENTS")
    print("=" * 80)
    
    for i, event in enumerate(events, 1):
        print(f"\n{i}. Event ID: {event['id']}")
        print(f"   Type: {event['event_type']}")
        print(f"   Timestamp: {event['timestamp']}")
        print(f"   GPS: ({event['gps']['latitude']}, {event['gps']['longitude']})")
        print(f"   Video: {event['video_file']}")
        print(f"   Duration: {event['duration']}s")
    
    print("\n" + "=" * 80)
    print(f"Total: {len(events)} events\n")


def view_event(metadata_manager, event_id):
    """View details of a specific event"""
    event = metadata_manager.get_event(event_id)
    
    if not event:
        print(f"Event {event_id} not found.")
        return
    
    print("\n" + "=" * 60)
    print(f"EVENT DETAILS: {event_id}")
    print("=" * 60)
    
    for key, value in event.items():
        if key == 'gps':
            print(f"\nGPS Coordinates:")
            for k, v in value.items():
                print(f"  {k}: {v}")
        else:
            print(f"{key}: {value}")
    
    print("=" * 60 + "\n")
    
    # Try to play the video
    video_path = os.path.join('data', event['video_file'])
    if os.path.exists(video_path):
        print(f"Playing video: {video_path}")
        print("Press 'q' to close video\n")
        
        cap = cv2.VideoCapture(video_path)
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            cv2.imshow(f'Event: {event_id}', frame)
            if cv2.waitKey(25) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
    else:
        print(f"Video file not found: {video_path}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Event-Based Video Recording System'
    )
    
    parser.add_argument(
        '--mode',
        choices=['record', 'list', 'view', 'stats'],
        default='record',
        help='Operation mode'
    )
    
    parser.add_argument(
        '--source',
        default='0',
        help='Video source (0 for webcam, or path to video file)'
    )
    
    parser.add_argument(
        '--event-id',
        help='Event ID for view mode'
    )
    
    parser.add_argument(
        '--pre-seconds',
        type=int,
        default=15,
        help='Seconds to capture before event'
    )
    
    parser.add_argument(
        '--post-seconds',
        type=int,
        default=15,
        help='Seconds to capture after event'
    )
    
    args = parser.parse_args()
    
    # Convert source to int if it's a number
    try:
        source = int(args.source)
    except ValueError:
        source = args.source
    
    if args.mode == 'record':
        # Start recording system
        system = EventRecordingSystem(
            video_source=source,
            pre_seconds=args.pre_seconds,
            post_seconds=args.post_seconds
        )
        system.start()
    
    elif args.mode == 'list':
        # List all events
        metadata_manager = MetadataManager()
        list_events(metadata_manager)
    
    elif args.mode == 'view':
        # View specific event
        if not args.event_id:
            print("Error: --event-id required for view mode")
            return
        
        metadata_manager = MetadataManager()
        view_event(metadata_manager, args.event_id)
    
    elif args.mode == 'stats':
        # Show statistics
        metadata_manager = MetadataManager()
        stats = metadata_manager.get_statistics()
        
        print("\n" + "=" * 60)
        print("SYSTEM STATISTICS")
        print("=" * 60)
        
        for key, value in stats.items():
            if isinstance(value, dict):
                print(f"\n{key}:")
                for k, v in value.items():
                    print(f"  {k}: {v}")
            else:
                print(f"{key}: {value}")
        
        print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
"""
Video Buffer System for Event-Based Recording
Maintains a circular buffer of video frames for pre-event capture
"""

import cv2
import numpy as np
from collections import deque
from datetime import datetime
import threading
import time
# For console keypress detection on Windows
try:
    import msvcrt
except Exception:
    msvcrt = None

class VideoBuffer:
    def __init__(self, pre_event_seconds=15, post_event_seconds=15, fps=30):
        """
        Initialize video buffer
        
        Args:
            pre_event_seconds: Seconds to capture before event
            post_event_seconds: Seconds to capture after event
            fps: Frames per second of video
        """
        self.pre_event_seconds = pre_event_seconds
        self.post_event_seconds = post_event_seconds
        self.fps = fps
        
        # Calculate buffer size (frames)
        self.buffer_size = int(pre_event_seconds * fps)
        
        # Circular buffer to store frames
        self.frame_buffer = deque(maxlen=self.buffer_size)
        
        # Video capture object
        self.cap = None
        self.is_recording = False
        self.lock = threading.Lock()
        # Flag set when user requests quit (e.g., pressing 'q' during save)
        self.stop_requested = False
        
    def start_capture(self, source=0):
        """
        Start video capture from source
        
        Args:
            source: Video source (0 for webcam, or video file path)
        """
        self.cap = cv2.VideoCapture(source)

        # Basic checks and diagnostics
        opened = self.cap.isOpened()
        print(f"Video source: {source} | opened: {opened}")
        if not opened:
            raise Exception(f"Failed to open video source: {source}")

        # Get some capture properties for debugging
        try:
            actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        except Exception:
            actual_fps = 0
            width = 0
            height = 0
            frame_count = 0

        if actual_fps and actual_fps > 0:
            self.fps = actual_fps
            self.buffer_size = int(self.pre_event_seconds * self.fps)
            self.frame_buffer = deque(maxlen=self.buffer_size)

        print(f"Video capture started - FPS: {self.fps}, Buffer size: {self.buffer_size} frames, "
              f"resolution: {width}x{height}, total_frames: {frame_count}")
        
    def add_frame(self):
        """
        Capture and add a frame to buffer
        Returns: (success, frame)
        """
        if self.cap is None or not self.cap.isOpened():
            return False, None
        
        ret, frame = self.cap.read()

        if ret:
            timestamp = datetime.now()
            with self.lock:
                try:
                    self.frame_buffer.append({
                        'frame': frame.copy(),
                        'timestamp': timestamp
                    })
                except Exception:
                    # If copying/appending fails, still return the frame so caller can inspect
                    pass
        else:
            # Helpful debug message when reads fail (e.g., camera disconnected or file ended)
            # Avoid spamming logs by only printing occasionally
            print("[video_buffer] Warning: cap.read() returned False - no frame captured")
            # If read fails repeatedly, sleep briefly to avoid busy looping
            time.sleep(0.01)

        return ret, frame

    def capture_info(self):
        """Return diagnostics about the underlying capture device"""
        if not self.cap:
            return {
                'opened': False
            }

        try:
            return {
                'opened': self.cap.isOpened(),
                'fps': self.cap.get(cv2.CAP_PROP_FPS),
                'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0),
                'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0),
                'frame_count': int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            }
        except Exception:
            return {'opened': self.cap.isOpened()}
    
    def save_event_clip(self, output_path, event_data):
        """
        Save video clip for an event (pre + post event seconds)
        
        Args:
            output_path: Path to save video file
            event_data: Dictionary with event information
        """
        print(f"Saving event clip to {output_path}...")
        
        # Get pre-event frames from buffer
        with self.lock:
            pre_event_frames = list(self.frame_buffer)
        
        if not pre_event_frames:
            print("Warning: Buffer is empty!")
            return False
        
        # Get frame dimensions
        height, width = pre_event_frames[0]['frame'].shape[:2]
        
        # Initialize video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, self.fps, (width, height))
        
        # Write pre-event frames
        for frame_data in pre_event_frames:
            out.write(frame_data['frame'])
        
        # Capture post-event frames
        post_event_frame_count = int(self.post_event_seconds * self.fps)
        frames_captured = 0

        print(f"Capturing {post_event_frame_count} post-event frames...")

        try:
            while frames_captured < post_event_frame_count:
                # Read next frame; this may block briefly depending on source
                ret, frame = self.cap.read()
                if not ret:
                    print("Warning: Video source ended during post-event capture")
                    break

                # Allow the user to press 'q' to request shutdown while saving
                try:
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        print("User requested quit during post-event capture")
                        self.stop_requested = True
                        break
                except Exception:
                    # If GUI isn't available or waitKey fails, ignore
                    pass

                # Also allow console keypress ('q') to stop when GUI isn't focused
                if msvcrt:
                    try:
                        if msvcrt.kbhit():
                            ch = msvcrt.getwch()
                            if ch.lower() == 'q':
                                print("User requested quit during post-event capture (console)")
                                self.stop_requested = True
                                break
                    except Exception:
                        pass

                out.write(frame)
                frames_captured += 1

                # Also add to buffer for continuous recording
                timestamp = datetime.now()
                with self.lock:
                    # protect against small race where frame is None
                    try:
                        self.frame_buffer.append({
                            'frame': frame.copy(),
                            'timestamp': timestamp
                        })
                    except Exception:
                        # If copying fails, just continue
                        pass

        except KeyboardInterrupt:
            # Allow graceful interrupt while saving clip
            print("Interrupted during post-event capture (KeyboardInterrupt). Stopping capture early.")
        except Exception as e:
            print(f"Error during post-event capture: {e}")
        finally:
            # Ensure writer is released
            try:
                out.release()
            except Exception:
                pass

        total_frames = len(pre_event_frames) + frames_captured
        duration = total_frames / self.fps if self.fps > 0 else 0

        print(f"✓ Clip saved: {total_frames} frames ({duration:.1f}s)")
        return True
    
    def get_buffer_status(self):
        """Get current buffer status"""
        with self.lock:
            buffer_count = len(self.frame_buffer)
        
        return {
            'frames_in_buffer': buffer_count,
            'max_buffer_size': self.buffer_size,
            'buffer_duration_seconds': buffer_count / self.fps if self.fps > 0 else 0,
            'is_full': buffer_count == self.buffer_size
        }
    
    def release(self):
        """Release video capture resources"""
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        print("Video capture released")


def test_video_buffer():
    """Test function for video buffer"""
    buffer = VideoBuffer(pre_event_seconds=5, post_event_seconds=5, fps=30)
    
    # Use webcam (0) or provide path to video file
    buffer.start_capture(0)
    
    print("Filling buffer... (press 'q' to quit, 's' to simulate event)")
    
    while True:
        ret, frame = buffer.add_frame()
        
        if not ret:
            print("Failed to capture frame")
            break
        
        # Display frame
        cv2.imshow('Video Buffer', frame)
        
        # Show buffer status
        status = buffer.get_buffer_status()
        print(f"\rBuffer: {status['frames_in_buffer']}/{status['buffer_size']} frames", end='')
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            break
        elif key == ord('s'):
            # Simulate event
            print("\n[EVENT DETECTED] Saving clip...")
            event_data = {'type': 'test_event', 'timestamp': datetime.now()}
            buffer.save_event_clip('test_clip.mp4', event_data)
    
    buffer.release()


if __name__ == "__main__":
    test_video_buffer()
"""
Event Detector for Video Recording System
Simulates AI-based event detection for driver monitoring
"""

import random
import time
import cv2
import numpy as np


class EventDetector:
    def __init__(self, detection_mode='random', detection_probability=0.01):
        """
        Initialize event detector

        Args:
            detection_mode: Mode of detection ('random', 'periodic', 'manual')
            detection_probability: Probability of detecting an event per frame (for random mode)
        """
        self.detection_mode = detection_mode
        self.detection_probability = detection_probability

        # Event types that can be detected
        self.event_types = [
            'hard_brake',
            'rapid_acceleration',
            'phone_use',
            'drowsiness',
            'no_seatbelt',
            'distracted_driving'
        ]

        # For periodic mode
        self.frame_count = 0
        self.frames_between_events = 300  # Trigger event every N frames

        # For tracking last event time
        self.last_event_time = time.time()
        self.min_time_between_events = 10  # Minimum seconds between events

        print(f"Event detector initialized - Mode: {detection_mode}")

    def detect_event(self, frame):
        """
        Detect events in the given frame

        Args:
            frame: Video frame (numpy array)

        Returns:
            (event_detected, event_type): Tuple of boolean and event type string
        """
        self.frame_count += 1

        # Check minimum time between events
        current_time = time.time()
        if current_time - self.last_event_time < self.min_time_between_events:
            return False, None

        event_detected = False
        event_type = None

        if self.detection_mode == 'random':
            event_detected, event_type = self._random_detection()
        elif self.detection_mode == 'periodic':
            event_detected, event_type = self._periodic_detection()
        elif self.detection_mode == 'manual':
            # Manual mode - events triggered externally
            event_detected = False
        else:
            # Default to random
            event_detected, event_type = self._random_detection()

        if event_detected:
            self.last_event_time = current_time

        return event_detected, event_type

    def _random_detection(self):
        """
        Random event detection (simulates AI detection)

        Returns:
            (event_detected, event_type)
        """
        if random.random() < self.detection_probability:
            event_type = random.choice(self.event_types)
            return True, event_type
        return False, None

    def _periodic_detection(self):
        """
        Periodic event detection (triggers every N frames)

        Returns:
            (event_detected, event_type)
        """
        if self.frame_count % self.frames_between_events == 0:
            event_type = random.choice(self.event_types)
            return True, event_type
        return False, None

    def trigger_manual_event(self, event_type=None):
        """
        Manually trigger an event

        Args:
            event_type: Type of event to trigger (random if None)

        Returns:
            event_type: The triggered event type
        """
        if event_type is None or event_type not in self.event_types:
            event_type = random.choice(self.event_types)

        self.last_event_time = time.time()
        return event_type

    def set_detection_probability(self, probability):
        """
        Set the detection probability for random mode

        Args:
            probability: Float between 0 and 1
        """
        self.detection_probability = max(0.0, min(1.0, probability))
        print(f"Detection probability set to {self.detection_probability}")

    def set_frames_between_events(self, frames):
        """
        Set frames between events for periodic mode

        Args:
            frames: Number of frames between events
        """
        self.frames_between_events = max(1, frames)
        print(f"Frames between events set to {self.frames_between_events}")

    def get_event_types(self):
        """
        Get list of possible event types

        Returns:
            List of event type strings
        """
        return self.event_types.copy()

    def get_statistics(self):
        """
        Get detector statistics

        Returns:
            Dictionary with statistics
        """
        return {
            'detection_mode': self.detection_mode,
            'frames_processed': self.frame_count,
            'detection_probability': self.detection_probability,
            'frames_between_events': self.frames_between_events,
            'available_event_types': self.event_types
        }


def test_event_detector():
    """Test the event detector"""
    print("Testing Event Detector...\n")

    # Test random mode
    print("Testing Random Detection Mode:")
    detector = EventDetector(detection_mode='random', detection_probability=0.1)

    # Simulate processing frames
    events_detected = 0
    for i in range(100):
        # Create dummy frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)

        event_detected, event_type = detector.detect_event(frame)

        if event_detected:
            events_detected += 1
            print(f"  Frame {i}: Event detected - {event_type}")

    print(f"\n✓ Random mode test complete: {events_detected} events in 100 frames\n")

    # Test periodic mode
    print("Testing Periodic Detection Mode:")
    detector2 = EventDetector(detection_mode='periodic')
    detector2.set_frames_between_events(20)
    detector2.min_time_between_events = 0  # Disable time check for testing

    events_detected = 0
    for i in range(100):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        event_detected, event_type = detector2.detect_event(frame)

        if event_detected:
            events_detected += 1
            print(f"  Frame {i}: Event detected - {event_type}")

    print(f"\n✓ Periodic mode test complete: {events_detected} events in 100 frames\n")

    # Test manual trigger
    print("Testing Manual Trigger:")
    detector3 = EventDetector(detection_mode='manual')
    event_type = detector3.trigger_manual_event('phone_use')
    print(f"  Manually triggered event: {event_type}")

    # Get statistics
    print("\nDetector Statistics:")
    stats = detector3.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")

    print("\n✓ All tests completed!")


if __name__ == "__main__":
    test_event_detector()

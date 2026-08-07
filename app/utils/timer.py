"""Timer utilities for debouncing and rate limiting."""

import time
from typing import Optional


class DebounceTimer:
    """Timer for debouncing events that require sustained conditions."""
    
    def __init__(self, duration: float):
        """
        Initialize debounce timer.
        
        Args:
            duration: Time in seconds that condition must persist
        """
        self.duration = duration
        self.start_time: Optional[float] = None
        self.is_active = False
    
    def start(self) -> None:
        """Start or continue the timer."""
        if self.start_time is None:
            self.start_time = time.time()
    
    def reset(self) -> None:
        """Reset the timer."""
        self.start_time = None
        self.is_active = False
    
    def check(self) -> bool:
        """
        Check if timer has exceeded duration.
        
        Returns:
            True if duration has elapsed, False otherwise
        """
        if self.start_time is None:
            return False
        
        elapsed = time.time() - self.start_time
        if elapsed >= self.duration:
            self.is_active = True
            return True
        return False
    
    def elapsed(self) -> float:
        """
        Get elapsed time since timer started.
        
        Returns:
            Elapsed seconds, or 0 if not started
        """
        if self.start_time is None:
            return 0.0
        return time.time() - self.start_time


class RateLimiter:
    """Rate limiter to prevent actions from occurring too frequently."""
    
    def __init__(self, interval: float):
        """
        Initialize rate limiter.
        
        Args:
            interval: Minimum time in seconds between allowed actions
        """
        self.interval = interval
        self.last_action_time: Optional[float] = None
    
    def can_act(self) -> bool:
        """
        Check if enough time has passed since last action.
        
        Returns:
            True if action is allowed, False otherwise
        """
        if self.last_action_time is None:
            return True
        
        elapsed = time.time() - self.last_action_time
        return elapsed >= self.interval
    
    def record_action(self) -> None:
        """Record that an action occurred."""
        self.last_action_time = time.time()
    
    def reset(self) -> None:
        """Reset the rate limiter."""
        self.last_action_time = None


class SilenceWindow:
    """Timer for maintaining a silence period after an event."""
    
    def __init__(self, duration: float):
        """
        Initialize silence window.
        
        Args:
            duration: Duration of silence in seconds
        """
        self.duration = duration
        self.silence_until: Optional[float] = None
    
    def activate(self) -> None:
        """Activate the silence window."""
        self.silence_until = time.time() + self.duration
    
    def is_silenced(self) -> bool:
        """
        Check if currently in silence window.
        
        Returns:
            True if silenced, False otherwise
        """
        if self.silence_until is None:
            return False
        
        return time.time() < self.silence_until
    
    def reset(self) -> None:
        """Reset the silence window."""
        self.silence_until = None
    
    def remaining(self) -> float:
        """
        Get remaining silence time.
        
        Returns:
            Remaining seconds, or 0 if not silenced
        """
        if self.silence_until is None:
            return 0.0
        
        remaining = self.silence_until - time.time()
        return max(0.0, remaining)


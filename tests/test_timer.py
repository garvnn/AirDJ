"""Tests for timer utilities."""

import time
import pytest
from app.utils.timer import DebounceTimer, RateLimiter, SilenceWindow


class TestDebounceTimer:
    """Test DebounceTimer functionality."""
    
    def test_initialization(self):
        """Test timer initialization."""
        timer = DebounceTimer(duration=2.0)
        assert timer.duration == 2.0
        assert timer.start_time is None
        assert timer.is_active is False
    
    def test_start_timer(self):
        """Test starting the timer."""
        timer = DebounceTimer(duration=1.0)
        timer.start()
        time.sleep(0.01)
        assert timer.start_time is not None
        assert timer.elapsed() > 0
    
    def test_check_before_duration(self):
        """Test check returns False before duration elapsed."""
        timer = DebounceTimer(duration=1.0)
        timer.start()
        time.sleep(0.1)
        assert timer.check() is False
        assert timer.is_active is False
    
    def test_check_after_duration(self):
        """Test check returns True after duration elapsed."""
        timer = DebounceTimer(duration=0.1)
        timer.start()
        time.sleep(0.15)
        assert timer.check() is True
        assert timer.is_active is True
    
    def test_reset(self):
        """Test resetting the timer."""
        timer = DebounceTimer(duration=1.0)
        timer.start()
        timer.reset()
        assert timer.start_time is None
        assert timer.is_active is False
        assert timer.elapsed() == 0.0
    
    def test_elapsed_not_started(self):
        """Test elapsed returns 0 when not started."""
        timer = DebounceTimer(duration=1.0)
        assert timer.elapsed() == 0.0


class TestRateLimiter:
    """Test RateLimiter functionality."""
    
    def test_initialization(self):
        """Test rate limiter initialization."""
        limiter = RateLimiter(interval=1.0)
        assert limiter.interval == 1.0
        assert limiter.last_action_time is None
    
    def test_can_act_initially(self):
        """Test can act when no previous action."""
        limiter = RateLimiter(interval=1.0)
        assert limiter.can_act() is True
    
    def test_cannot_act_within_interval(self):
        """Test cannot act within rate limit interval."""
        limiter = RateLimiter(interval=0.5)
        limiter.record_action()
        time.sleep(0.1)
        assert limiter.can_act() is False
    
    def test_can_act_after_interval(self):
        """Test can act after interval elapsed."""
        limiter = RateLimiter(interval=0.1)
        limiter.record_action()
        time.sleep(0.15)
        assert limiter.can_act() is True
    
    def test_reset(self):
        """Test resetting the rate limiter."""
        limiter = RateLimiter(interval=1.0)
        limiter.record_action()
        limiter.reset()
        assert limiter.last_action_time is None
        assert limiter.can_act() is True


class TestSilenceWindow:
    """Test SilenceWindow functionality."""
    
    def test_initialization(self):
        """Test silence window initialization."""
        window = SilenceWindow(duration=10.0)
        assert window.duration == 10.0
        assert window.silence_until is None
    
    def test_not_silenced_initially(self):
        """Test not silenced before activation."""
        window = SilenceWindow(duration=10.0)
        assert window.is_silenced() is False
        assert window.remaining() == 0.0
    
    def test_silenced_after_activation(self):
        """Test silenced immediately after activation."""
        window = SilenceWindow(duration=1.0)
        window.activate()
        assert window.is_silenced() is True
        assert window.remaining() > 0.0
    
    def test_not_silenced_after_duration(self):
        """Test not silenced after duration expires."""
        window = SilenceWindow(duration=0.1)
        window.activate()
        time.sleep(0.15)
        assert window.is_silenced() is False
        assert window.remaining() == 0.0
    
    def test_remaining_time(self):
        """Test remaining time calculation."""
        window = SilenceWindow(duration=1.0)
        window.activate()
        remaining = window.remaining()
        assert 0.0 < remaining <= 1.0
    
    def test_reset(self):
        """Test resetting the silence window."""
        window = SilenceWindow(duration=10.0)
        window.activate()
        window.reset()
        assert window.silence_until is None
        assert window.is_silenced() is False


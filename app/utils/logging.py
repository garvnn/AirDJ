"""Logging configuration for AirDJ."""

import logging
import sys
from typing import Optional


def setup_logger(
    name: str = "airdj",
    level: str = "INFO",
    log_to_file: bool = False,
    log_file: str = "airdj.log"
) -> logging.Logger:
    """
    Configure and return a logger instance.
    
    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_to_file: Whether to log to file
        log_file: Path to log file if log_to_file is True
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_to_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


class EventLogger:
    """Structured event logger for key application events."""
    
    def __init__(self, logger: logging.Logger):
        """
        Initialize event logger.
        
        Args:
            logger: Base logger instance
        """
        self.logger = logger
    
    def gesture_detected(self, gesture: str, action: str) -> None:
        """Log a gesture detection event."""
        self.logger.info(f"Gesture detected: {gesture} -> Action: {action}")
    
    def alert_triggered(self, alert_type: str, message: str) -> None:
        """Log an alert being triggered."""
        self.logger.warning(f"Alert [{alert_type}]: {message}")
    
    def spotify_action(self, action: str, success: bool = True, error: Optional[str] = None) -> None:
        """Log a Spotify action."""
        if success:
            self.logger.info(f"Spotify: {action}")
        else:
            self.logger.error(f"Spotify error [{action}]: {error}")
    
    def system_event(self, event: str) -> None:
        """Log a system event."""
        self.logger.info(f"System: {event}")
    
    def error(self, context: str, error: Exception) -> None:
        """Log an error with context."""
        self.logger.error(f"Error in {context}: {type(error).__name__}: {str(error)}")


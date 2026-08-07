"""Cross-platform text-to-speech for alerts."""

import platform
import subprocess
import logging
from typing import Optional


logger = logging.getLogger(__name__)


class TTSEngine:
    """Cross-platform text-to-speech engine."""
    
    def __init__(self, enabled: bool = True, volume: float = 0.7):
        """
        Initialize TTS engine.
        
        Args:
            enabled: Whether TTS is enabled
            volume: Volume level (0.0-1.0, platform-dependent)
        """
        self.enabled = enabled
        self.volume = max(0.0, min(1.0, volume))
        self.platform = platform.system()
        
        logger.info(f"TTS engine initialized for platform: {self.platform}")
    
    def yell(self, message: str) -> bool:
        """
        Speak a message using platform-specific TTS.
        
        Args:
            message: Text to speak
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.debug(f"TTS disabled, skipping: {message}")
            return False
        
        try:
            if self.platform == "Darwin":  # macOS
                return self._speak_macos(message)
            elif self.platform == "Linux":
                return self._speak_linux(message)
            elif self.platform == "Windows":
                return self._speak_windows(message)
            else:
                logger.warning(f"Unsupported platform for TTS: {self.platform}")
                return False
        except Exception as e:
            logger.error(f"TTS error: {e}")
            return False
    
    def _speak_macos(self, message: str) -> bool:
        """Speak using macOS 'say' command."""
        try:
            # macOS 'say' command with voice rate
            subprocess.run(
                ["say", "-v", "Samantha", "-r", "200", message],
                check=True,
                capture_output=True
            )
            logger.debug(f"macOS TTS: {message}")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"macOS TTS failed: {e}")
            return False
        except FileNotFoundError:
            logger.error("'say' command not found on macOS")
            return False
    
    def _speak_linux(self, message: str) -> bool:
        """Speak using Linux 'spd-say' command."""
        try:
            # Try spd-say first (speech-dispatcher)
            subprocess.run(
                ["spd-say", message],
                check=True,
                capture_output=True
            )
            logger.debug(f"Linux TTS (spd-say): {message}")
            return True
        except FileNotFoundError:
            # Fallback to espeak if available
            try:
                subprocess.run(
                    ["espeak", message],
                    check=True,
                    capture_output=True
                )
                logger.debug(f"Linux TTS (espeak): {message}")
                return True
            except FileNotFoundError:
                logger.warning("No TTS engine found (install speech-dispatcher or espeak)")
                return False
        except subprocess.CalledProcessError as e:
            logger.error(f"Linux TTS failed: {e}")
            return False
    
    def _speak_windows(self, message: str) -> bool:
        """Speak using Windows PowerShell."""
        try:
            # Use PowerShell's built-in TTS
            ps_command = f'Add-Type -AssemblyName System.Speech; $speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; $speak.Rate = 2; $speak.Speak("{message}")'
            subprocess.run(
                ["powershell", "-Command", ps_command],
                check=True,
                capture_output=True,
                timeout=10
            )
            logger.debug(f"Windows TTS: {message}")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Windows TTS failed: {e}")
            # Fallback to system beep
            try:
                import winsound
                winsound.Beep(1000, 500)  # 1000 Hz for 500ms
                logger.debug("Windows beep fallback")
                return True
            except Exception:
                return False
        except subprocess.TimeoutExpired:
            logger.error("Windows TTS timeout")
            return False
        except Exception as e:
            logger.error(f"Windows TTS error: {e}")
            return False
    
    def test(self) -> bool:
        """
        Test TTS functionality.
        
        Returns:
            True if TTS works, False otherwise
        """
        return self.yell("AirDJ text to speech test")


def create_tts_engine(config: dict) -> TTSEngine:
    """
    Create TTS engine from configuration.
    
    Args:
        config: Audio configuration dictionary
        
    Returns:
        Initialized TTS engine
    """
    return TTSEngine(
        enabled=config.get("enabled", True),
        volume=config.get("volume", 0.7)
    )


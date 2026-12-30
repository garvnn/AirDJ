"""Spotify Web API client for playback control."""

import os
import logging
from typing import Optional, Dict, Any
import spotipy
from spotipy.oauth2 import SpotifyOAuth


logger = logging.getLogger(__name__)


class SpotifyClient:
    """Controls Spotify playback via Web API."""
    
    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        scope: str = "user-read-playback-state user-modify-playback-state"
    ):
        """
        Initialize Spotify client.
        
        Args:
            client_id: Spotify app client ID
            client_secret: Spotify app client secret
            redirect_uri: OAuth redirect URI
            scope: Permission scopes
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scope = scope
        
        self.sp: Optional[spotipy.Spotify] = None
        self.current_device_id: Optional[str] = None
        self.current_volume: int = 50
        
        logger.info("Spotify client initialized")
    
    def authenticate(self) -> bool:
        """
        Authenticate with Spotify.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            auth_manager = SpotifyOAuth(
                client_id=self.client_id,
                client_secret=self.client_secret,
                redirect_uri=self.redirect_uri,
                scope=self.scope,
                open_browser=True
            )
            
            self.sp = spotipy.Spotify(auth_manager=auth_manager)
            
            # Test authentication
            user = self.sp.current_user()
            logger.info(f"Authenticated as: {user['display_name']}")
            
            return True
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return False
    
    def get_active_device(self) -> Optional[Dict[str, Any]]:
        """
        Get currently active Spotify device.
        
        Returns:
            Device info dict or None
        """
        if not self.sp:
            return None
        
        try:
            devices = self.sp.devices()
            
            if not devices or not devices.get('devices'):
                logger.warning("No Spotify devices found")
                return None
            
            # Find active device
            for device in devices['devices']:
                if device['is_active']:
                    self.current_device_id = device['id']
                    logger.info(f"Active device: {device['name']} ({device['type']})")
                    return device
            
            # If no active device, use first available
            device = devices['devices'][0]
            self.current_device_id = device['id']
            logger.info(f"Using first available device: {device['name']} ({device['type']})")
            return device
            
        except Exception as e:
            logger.error(f"Error getting devices: {e}")
            return None
    
    def get_current_playback(self) -> Optional[Dict[str, Any]]:
        """
        Get current playback state.
        
        Returns:
            Playback info dict or None
        """
        if not self.sp:
            return None
        
        try:
            playback = self.sp.current_playback()
            if playback and playback.get('device'):
                self.current_volume = playback['device'].get('volume_percent', 50)
            return playback
        except Exception as e:
            logger.error(f"Error getting playback: {e}")
            return None
    
    def play(self) -> bool:
        """
        Resume playback.
        
        Returns:
            True if successful, False otherwise
        """
        if not self.sp:
            logger.error("Spotify client not authenticated")
            return False
        
        try:
            self.sp.start_playback(device_id=self.current_device_id)
            logger.info("Playback started")
            return True
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 404:
                logger.error("No active device found")
            elif e.http_status == 403:
                logger.warning("Premium required or playback already active")
            else:
                logger.error(f"Spotify error: {e}")
            return False
        except Exception as e:
            logger.error(f"Play error: {e}")
            return False
    
    def pause(self) -> bool:
        """
        Pause playback.
        
        Returns:
            True if successful, False otherwise
        """
        if not self.sp:
            logger.error("Spotify client not authenticated")
            return False
        
        try:
            self.sp.pause_playback(device_id=self.current_device_id)
            logger.info("Playback paused")
            return True
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 404:
                logger.error("No active device found")
            elif e.http_status == 403:
                logger.warning("Premium required or already paused")
            else:
                logger.error(f"Spotify error: {e}")
            return False
        except Exception as e:
            logger.error(f"Pause error: {e}")
            return False
    
    def next_track(self) -> bool:
        """
        Skip to next track.
        
        Returns:
            True if successful, False otherwise
        """
        if not self.sp:
            logger.error("Spotify client not authenticated")
            return False
        
        try:
            self.sp.next_track(device_id=self.current_device_id)
            logger.info("Skipped to next track")
            return True
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 404:
                logger.error("No active device found")
            elif e.http_status == 403:
                logger.warning("Premium required")
            else:
                logger.error(f"Spotify error: {e}")
            return False
        except Exception as e:
            logger.error(f"Next track error: {e}")
            return False
    
    def previous_track(self) -> bool:
        """
        Skip to previous track.
        
        Returns:
            True if successful, False otherwise
        """
        if not self.sp:
            logger.error("Spotify client not authenticated")
            return False
        
        try:
            self.sp.previous_track(device_id=self.current_device_id)
            logger.info("Skipped to previous track")
            return True
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 404:
                logger.error("No active device found")
            elif e.http_status == 403:
                logger.warning("Premium required")
            else:
                logger.error(f"Spotify error: {e}")
            return False
        except Exception as e:
            logger.error(f"Previous track error: {e}")
            return False
    
    def set_volume(self, volume: int) -> bool:
        """
        Set volume to specific level.
        
        Args:
            volume: Volume level (0-100)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.sp:
            logger.error("Spotify client not authenticated")
            return False
        
        # Clamp volume to valid range
        volume = max(0, min(100, volume))
        
        try:
            self.sp.volume(volume, device_id=self.current_device_id)
            self.current_volume = volume
            logger.info(f"Volume set to {volume}%")
            return True
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 404:
                logger.error("No active device found")
            elif e.http_status == 403:
                logger.warning("Device doesn't support volume control")
            else:
                logger.error(f"Spotify error: {e}")
            return False
        except Exception as e:
            logger.error(f"Volume error: {e}")
            return False
    
    def adjust_volume(self, delta: int) -> bool:
        """
        Adjust volume by delta.
        
        Args:
            delta: Volume change (-100 to 100)
            
        Returns:
            True if successful, False otherwise
        """
        # Get current volume first
        playback = self.get_current_playback()
        if playback and playback.get('device'):
            self.current_volume = playback['device'].get('volume_percent', self.current_volume)
        
        new_volume = self.current_volume + delta
        return self.set_volume(new_volume)
    
    def seek_relative(self, delta_seconds: int) -> bool:
        """
        Seek forward or backward within the current track.

        Args:
            delta_seconds: Seconds to jump (negative seeks backward)

        Returns:
            True if successful, False otherwise
        """
        if not self.sp:
            logger.error("Spotify client not authenticated")
            return False

        playback = self.get_current_playback()
        if not playback or not playback.get('item'):
            logger.error("No track currently playing to seek")
            return False

        progress_ms = playback.get('progress_ms', 0)
        duration_ms = playback['item'].get('duration_ms', 0)
        new_position_ms = max(0, min(duration_ms, progress_ms + delta_seconds * 1000))

        try:
            self.sp.seek_track(new_position_ms, device_id=self.current_device_id)
            logger.info(f"Seeked to {new_position_ms // 1000}s ({delta_seconds:+d}s)")
            return True
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 404:
                logger.error("No active device found")
            elif e.http_status == 403:
                logger.warning("Premium required or seek not supported")
            else:
                logger.error(f"Spotify error: {e}")
            return False
        except Exception as e:
            logger.error(f"Seek error: {e}")
            return False

    def get_current_track_info(self) -> Optional[Dict[str, str]]:
        """
        Get information about currently playing track.
        
        Returns:
            Dict with track info or None
        """
        return self.parse_track_info(self.get_current_playback())

    @staticmethod
    def parse_track_info(playback: Optional[Dict[str, Any]]) -> Optional[Dict[str, str]]:
        """
        Extract track information from a playback state.

        Args:
            playback: Playback info from get_current_playback()

        Returns:
            Dict with track info or None
        """
        if not playback or not playback.get('item'):
            return None

        track = playback['item']
        return {
            "name": track['name'],
            "artist": ", ".join(artist['name'] for artist in track['artists']),
            "album": track['album']['name'],
            "is_playing": playback['is_playing']
        }
    
    def ensure_device(self) -> bool:
        """
        Ensure an active device is available.
        
        Returns:
            True if device available, False otherwise
        """
        device = self.get_active_device()
        return device is not None


def create_spotify_client_from_env() -> Optional[SpotifyClient]:
    """
    Create Spotify client from environment variables.
    
    Returns:
        Initialized SpotifyClient or None if env vars missing
    """
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")
    
    if not client_id or not client_secret:
        logger.error("Spotify credentials not found in environment")
        return None
    
    client = SpotifyClient(client_id, client_secret, redirect_uri)
    
    if not client.authenticate():
        logger.error("Failed to authenticate with Spotify")
        return None
    
    return client


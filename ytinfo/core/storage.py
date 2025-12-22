"""State storage management for ytinfo"""
import json
import logging
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Setup logger
logger = logging.getLogger(__name__)


class Storage:
    """Manages the state file for tracking YouTube series"""

    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize storage manager

        Args:
            config_dir: Directory to store state.json (default: ~/.config/ytinfo)
        """
        if config_dir is None:
            # Check environment variable first, then use default
            env_path = os.environ.get("YTINFO_CONFIG_DIR")
            if env_path:
                config_dir = Path(env_path)
            else:
                config_dir = Path.home() / ".config" / "ytinfo"
        self.config_dir = config_dir
        self.state_file = config_dir / "state.json"
        self.state: Dict[str, Any] = {"channels": {}}
        self._ensure_config_dir()
        self.load()

    def _ensure_config_dir(self) -> None:
        """Create config directory if it doesn't exist"""
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def load(self) -> None:
        """Load state file"""
        if self.state_file.exists():
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.state = data if isinstance(data, dict) else {"channels": {}}
                    if "channels" not in self.state:
                        self.state["channels"] = {}
            except (json.JSONDecodeError, OSError) as e:
                # Log error details and backup corrupt file
                logger.error(f"Failed to load state file: {e}, file: {self.state_file}")

                # Create backup of corrupt file
                if self.state_file.exists():
                    backup_file = str(self.state_file) + f".backup.{int(time.time())}"
                    try:
                        shutil.copy(self.state_file, backup_file)
                        logger.info(f"Backup of corrupt file created: {backup_file}")
                        print(f"Warning: Could not load state file. A backup has been saved to: {backup_file}")
                    except OSError as backup_error:
                        logger.error(f"Failed to create backup file: {backup_error}")
                        print(f"Warning: Could not load state file and failed to create backup.")

                print("Processing will continue with empty state.")
                self.state = {"channels": {}}

    def save(self) -> None:
        """Save state to file atomically using temporary file + rename"""
        # Use atomic write pattern: write to temp file, then rename
        # This ensures the original file is never truncated during write
        temp_file = Path(str(self.state_file) + ".tmp")

        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)  # Ensure dir exists

            # Write to temporary file first
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2, ensure_ascii=False)
                f.flush()  # Force write to disk

            # Atomically replace the original file
            # os.replace() is atomic on POSIX systems (Linux/macOS)
            # On Windows, it's atomic for files within the same filesystem
            os.replace(temp_file, self.state_file)

            logger.debug(f"State file saved atomically: {self.state_file}")

        except OSError as e:
            # Clean up temporary file if it exists
            if temp_file.exists():
                try:
                    temp_file.unlink()
                except OSError:
                    pass  # Ignore cleanup errors
            raise RuntimeError(f"Failed to save state file: {e}")
        except Exception as e:
            # Unexpected error - ensure temp file is cleaned up
            if temp_file.exists():
                try:
                    temp_file.unlink()
                except OSError:
                    pass
            logger.error(f"Unexpected error saving state file: {e}")
            raise RuntimeError(f"Failed to save state file: {e}")

    def get_channel(self, channel_name: str) -> Optional[Dict[str, Any]]:
        """Get channel data"""
        return self.state["channels"].get(channel_name)

    def get_series(self, channel_name: str, series_name: str) -> Optional[Dict[str, Any]]:
        """Get series data"""
        channel = self.get_channel(channel_name)
        if not channel or "series" not in channel:
            return None
        return channel["series"].get(series_name)

    def create_or_update_channel(
        self, channel_name: str, channel_id: str
    ) -> Dict[str, Any]:
        """Create or update a channel entry"""
        if channel_name not in self.state["channels"]:
            self.state["channels"][channel_name] = {
                "channel_id": channel_id,
                "last_scanned": None,
                "series": {},
            }
        channel = self.state["channels"][channel_name]

        # Update channel ID if provided
        if "channel_id" not in channel or not channel["channel_id"]:
            channel["channel_id"] = channel_id

        return channel

    def create_or_update_series(
        self, channel_name: str, series_name: str, pattern: str
    ) -> Dict[str, Any]:
        """Create or update a series entry"""
        channel = self.get_channel(channel_name)
        if not channel:
            raise ValueError(f"Channel '{channel_name}' not found")

        if series_name not in channel["series"]:
            channel["series"][series_name] = {
                "pattern": pattern,
                "last_updated": None,
                "video_count": 0,
                "videos": [],
            }

        series = channel["series"][series_name]

        # Update pattern if provided
        if pattern:
            series["pattern"] = pattern

        return series

    def save_videos(
        self,
        channel_name: str,
        series_name: str,
        videos: List[Dict[str, Any]],
    ) -> int:
        """
        Save videos to series, returning number of new videos added

        Args:
            channel_name: Channel name (e.g., @MechanicalMarie)
            series_name: Series name (e.g., ミニアニメ)
            videos: List of video dicts with keys: episode, title, url, id, duration

        Returns:
            Number of new videos added
        """
        # Ensure series exists
        if series_name not in self.state["channels"][channel_name]["series"]:
            raise ValueError(f"Series '{series_name}' not found in channel '{channel_name}'")

        series = self.state["channels"][channel_name]["series"][series_name]
        existing = {(v.get("id"), v.get("episode")) for v in series["videos"]}

        new_videos = []
        for video in videos:
            video_key = (video.get("id"), video.get("episode"))
            if video_key not in existing:
                new_videos.append(video)

        # Merge existing and new videos (ID-based)
        existing_videos = {v.get("id"): v for v in series["videos"]}

        # Add new videos, update existing ones
        for video in videos:
            video_id = video.get("id")
            existing_videos[video_id] = video  # Always set to update

        # Convert back to sorted list
        series["videos"] = list(existing_videos.values())

        # Sort by episode number (those with None go at the end)
        series["videos"].sort(key=lambda v: (v.get("episode") is None, v.get("episode")))

        # Update metadata
        now = datetime.now(timezone.utc).isoformat()
        series["last_updated"] = now
        series["video_count"] = len(series["videos"])
        self.state["channels"][channel_name]["last_scanned"] = now

        # Save to disk
        self.save()

        return len(new_videos)

    def get_videos(
        self, channel_name: str, series_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get videos for a channel or series

        Args:
            channel_name: Channel name
            series_name: Optional series name (if None, returns all channel videos)

        Returns:
            List of video dicts
        """
        channel = self.get_channel(channel_name)
        if not channel:
            return []

        if series_name:
            series = channel["series"].get(series_name)
            return series["videos"].copy() if series else []

        # All videos in channel
        all_videos = []
        for series in channel["series"].values():
            all_videos.extend(series["videos"])
        return all_videos

    def format_video_urls(
        self, channel_name: str, series_name: Optional[str] = None
    ) -> str:
        """
        Format videos as lines of URLs

        Args:
            channel_name: Channel name
            series_name: Optional series name

        Returns:
            String with one URL per line
        """
        videos = self.get_videos(channel_name, series_name)
        urls = []
        for video in videos:
            url = video.get("url")
            if url:
                urls.append(url)
        return "\n".join(urls)
"""State storage management for ytinfo"""
import json
import logging
import os
import shutil
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Setup logger
logger = logging.getLogger(__name__)


# ============================================================================
# Data Schema (dataclasses)
# ============================================================================


@dataclass
class Video:
    """Represents a single video in a series"""
    id: str
    title: str
    url: str
    episode: Optional[int] = None
    duration: Optional[int] = None  # Duration in seconds


@dataclass
class Series:
    """Represents a video series within a channel"""
    name: str
    pattern: str
    last_updated: Optional[str] = None
    video_count: int = 0
    videos: List[Video] = field(default_factory=list)


@dataclass
class Channel:
    """Represents a YouTube channel"""
    name: str
    channel_id: str
    last_scanned: Optional[str] = None
    series: Dict[str, Series] = field(default_factory=dict)


@dataclass
class State:
    """Root state of the application"""
    channels: Dict[str, Channel] = field(default_factory=dict)


# ============================================================================
# Helper Functions for JSON Serialization/Deserialization
# ============================================================================


def state_to_dict(state: State) -> dict:
    """Convert State dataclass to dict for JSON serialization"""
    return asdict(state)


def dict_to_state(data: dict) -> State:
    """Convert dict (from JSON) to State dataclass"""
    channels = {}
    for channel_name, channel_data in data.get("channels", {}).items():
        series = {}
        for series_name, series_data in channel_data.get("series", {}).items():
            videos = [
                Video(
                    id=video_data["id"],
                    title=video_data["title"],
                    url=video_data["url"],
                    episode=video_data.get("episode"),
                    duration=video_data.get("duration"),
                )
                for video_data in series_data.get("videos", [])
            ]

            series[series_name] = Series(
                name=series_name,
                pattern=series_data["pattern"],
                last_updated=series_data.get("last_updated"),
                video_count=len(videos),
                videos=videos,
            )

        channels[channel_name] = Channel(
            name=channel_name,
            channel_id=channel_data["channel_id"],
            last_scanned=channel_data.get("last_scanned"),
            series=series,
        )

    return State(channels=channels)


# ============================================================================
# Storage Class
# ============================================================================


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
        self.state: State = State()  # Use State dataclass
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
                    if isinstance(data, dict):
                        self.state = dict_to_state(data)
                    else:
                        self.state = State()  # Empty state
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
                self.state = State()  # Empty state

    def save(self) -> None:
        """Save state to file atomically using temporary file + rename"""
        # Use atomic write pattern: write to temp file, then rename
        # This ensures the original file is never truncated during write
        temp_file = Path(str(self.state_file) + ".tmp")

        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)  # Ensure dir exists

            # Write to temporary file first (convert State to dict)
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(state_to_dict(self.state), f, indent=2, ensure_ascii=False)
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

    def get_channel(self, channel_name: str) -> Optional[Channel]:
        """Get channel data"""
        return self.state.channels.get(channel_name)

    def get_series(self, channel_name: str, series_name: str) -> Optional[Series]:
        """Get series data"""
        channel = self.get_channel(channel_name)
        if not channel:
            return None
        return channel.series.get(series_name)

    def create_or_update_channel(
        self, channel_name: str, channel_id: str
    ) -> Channel:
        """Create or update a channel entry"""
        if channel_name not in self.state.channels:
            self.state.channels[channel_name] = Channel(
                name=channel_name,
                channel_id=channel_id,
            )

        channel = self.state.channels[channel_name]

        # Update channel ID if provided
        if not channel.channel_id:
            channel.channel_id = channel_id

        return channel

    def create_or_update_series(
        self, channel_name: str, series_name: str, pattern: str
    ) -> Series:
        """Create or update a series entry"""
        channel = self.get_channel(channel_name)
        if not channel:
            raise ValueError(f"Channel '{channel_name}' not found")

        if series_name not in channel.series:
            channel.series[series_name] = Series(
                name=series_name,
                pattern=pattern,
            )

        series = channel.series[series_name]

        # Update pattern if provided
        if pattern:
            series.pattern = pattern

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
        if series_name not in self.state.channels[channel_name].series:
            raise ValueError(f"Series '{series_name}' not found in channel '{channel_name}'")

        series = self.state.channels[channel_name].series[series_name]
        existing = {(v.id, v.episode) for v in series.videos}

        new_videos = []
        for video_input in videos:
            video_key = (video_input.get("id"), video_input.get("episode"))
            if video_key not in existing:
                new_videos.append(video_input)

        # Convert input videos to Video dataclass objects
        video_dict = {v.id: v for v in series.videos}

        # Add new videos, update existing ones
        for video_data in videos:
            video: Video = Video(
                id=video_data["id"],
                title=video_data["title"],
                url=video_data["url"],
                episode=video_data.get("episode"),
                duration=video_data.get("duration"),
            )
            video_dict[video.id] = video

        # Sort videos by episode number
        series.videos = sorted(
            video_dict.values(),
            key=lambda v: (v.episode is None, v.episode)
        )

        # Update metadata
        now = datetime.now(timezone.utc).isoformat()
        series.last_updated = now
        series.video_count = len(series.videos)
        self.state.channels[channel_name].last_scanned = now

        # Save to disk
        self.save()

        return len(new_videos)

    def get_videos(
        self, channel_name: str, series_name: Optional[str] = None
    ) -> List[Video]:
        """
        Get videos for a channel or series

        Args:
            channel_name: Channel name
            series_name: Optional series name (if None, returns all channel videos)

        Returns:
            List of Video objects
        """
        channel = self.get_channel(channel_name)
        if not channel:
            return []

        if series_name:
            series = channel.series.get(series_name)
            return series.videos.copy() if series else []

        # All videos in channel
        all_videos = []
        for series in channel.series.values():
            all_videos.extend(series.videos)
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
        urls = [video.url for video in videos if video.url]
        return "\n".join(urls)
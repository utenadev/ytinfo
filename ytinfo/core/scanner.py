"""YouTube channel video scanner using yt-dlp (library mode)"""
import regex as re
import json
import os
import yt_dlp
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime, timezone


class YouTubeScanner:
    """Scans YouTube channels and extracts videos by regex pattern"""

    def __init__(self, verbose: bool = False, cache_dir: Optional[Path] = None, cache_ttl: int = 3600):
        """
        Initialize scanner

        Args:
            verbose: Enable verbose yt-dlp output
            cache_dir: Directory for caching channel info (default: ~/.config/ytinfo/cache)
            cache_ttl: Cache time-to-live in seconds (default: 1 hour = 3600)
        """
        self.verbose = verbose

        # Cache configuration with environment variable support
        if cache_dir is None:
            # Check environment variable first, then use default
            env_path = os.environ.get("YTINFO_CONFIG_DIR")
            if env_path:
                cache_dir = Path(env_path) / "cache"
            else:
                cache_dir = Path.home() / ".config" / "ytinfo" / "cache"

        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl = cache_ttl

        # yt-dlp configuration (abm_check pattern)
        self.ydl_opts = {
            'quiet': not verbose,
            'no_warnings': True,
            'extract_flat': True,  # Fast mode
        }

    def _get_cache_path(self, channel_name: str) -> Path:
        """Get the path for a channel's cache file (channel-based only)"""
        safe_name = channel_name.replace('@', '')
        filename = f"{safe_name}.json"
        return self.cache_dir / filename

    def _load_cache(self, channel_name: str) -> Optional[Dict[str, Any]]:
        """Load channel info from cache if valid (channel-based)"""
        cache_file = self._get_cache_path(channel_name)

        if not cache_file.exists():
            return None

        # Check cache age
        file_mtime = cache_file.stat().st_mtime
        if (time.time() - file_mtime) > self.cache_ttl:
            return None  # Cache expired

        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data: Dict[str, Any] = json.load(f)
                return data
        except (json.JSONDecodeError, OSError):
            # Corrupted cache file, delete it
            cache_file.unlink(missing_ok=True)
            return None

    def _save_cache(self, channel_name: str, info: Dict[str, Any]) -> None:
        """Save channel info to cache (channel-based)"""
        cache_file = self._get_cache_path(channel_name)
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(info, f, ensure_ascii=False, indent=2)
        except OSError:
            # If saving fails, delete the partial/corrupted file
            cache_file.unlink(missing_ok=True)

    def extract_channel_id(self, channel_name: str) -> str:
        """
        Extract channel ID from channel name using yt-dlp library

        Args:
            channel_name: Channel handle (e.g., @MechanicalMarie)

        Returns:
            Channel ID (UCxxxxx)
        """
        if not channel_name.startswith("@"):
            raise ValueError(f"Invalid channel format: {channel_name}")

        yt_url = f"https://www.youtube.com/{channel_name}"

        # Use yt-dlp as library (abm_check pattern)
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(yt_url, download=False)
                channel_id: str = info.get('channel_id', '')

                if not channel_id.startswith("UC"):
                    raise RuntimeError(
                        f"Failed to extract channel ID from {channel_name}, "
                        f"got: {channel_id}"
                    )

                return channel_id

        except yt_dlp.utils.ExtractorError as e:
            raise RuntimeError(f"yt-dlp error extracting channel ID: {e}")
        except yt_dlp.utils.DownloadError as e:
            raise RuntimeError(f"Download error for {channel_name}: {e}")

    def scan_channel(
        self, channel_name: str, pattern: str, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Scan a YouTube channel and extract videos matching regex pattern

        Args:
            channel_name: Channel handle (e.g., @MechanicalMarie)
            pattern: Regex pattern to match video titles
            limit: Maximum number of videos to extract from channel

        Returns:
            List of video dicts with keys: episode, title, url, id, duration
        """
        # Check cache first (channel-based only)
        cached = self._load_cache(channel_name)
        if cached:
            # Filter cached videos by pattern
            videos = cached.get('videos', [])
            regex = re.compile(pattern)
            return [v for v in videos if regex.search(v.get('title', ''))]

        # Construct full YouTube URL
        yt_url = f"https://www.youtube.com/{channel_name}/videos"

        videos = []

        try:
            # Get channel ID
            channel_id = self.extract_channel_id(channel_name)

            # Scan channel using yt-dlp library
            scan_ydl_opts: Dict[str, Any] = self.ydl_opts.copy()
            scan_ydl_opts.update({
                'extract_flat': True,
                'playlist_items': f'1:{limit}',
            })

            with yt_dlp.YoutubeDL(scan_ydl_opts) as ydl:
                info = ydl.extract_info(yt_url, download=False)

                entries = info.get('entries', [])

                if not entries:
                    return videos  # No videos found

                # Compile regex pattern for efficiency
                regex = re.compile(pattern)

                for entry in entries:
                    if not entry:
                        continue

                    title = entry.get('title', '')

                    # Match regex pattern
                    if regex.search(title):
                        # Extract episode number
                        episode = self._extract_episode_number(title)

                        videos.append({
                            'episode': episode,
                            'title': title,
                            'url': f"https://youtu.be/{entry.get('id')}",
                            'id': entry.get('id'),
                            'duration': entry.get('duration'),
                        })

                # Sort by episode number (nulls last) 処理済動画
                videos.sort(key=lambda v: (v.get('episode') is None, v.get('episode')))

                # Save all videos to cache (before filtering)
                all_videos_raw = []  # All videos from channel (unfiltered)
                for entry in entries:
                    if not entry:
                        continue

                    all_videos_raw.append({
                        'episode': None,  # Episode extraction deferred to pattern match
                        'title': entry.get('title', ''),
                        'url': f"https://youtu.be/{entry.get('id')}",
                        'id': entry.get('id'),
                        'duration': entry.get('duration'),
                    })

                # Save to cache (channel-based, all videos unfiltered)
                cache_info = {
                    'channel_id': channel_id,
                    'videos': all_videos_raw,
                    'cached_at': datetime.now(timezone.utc).isoformat(),
                }
                self._save_cache(channel_name, cache_info)

                return videos

        except re.error as e:
            raise ValueError(f"Invalid regex pattern: {pattern} - {e}")
        except yt_dlp.utils.ExtractorError as e:
            raise RuntimeError(f"yt-dlp error extracting videos: {e}")
        except yt_dlp.utils.DownloadError as e:
            raise RuntimeError(f"Download error for {yt_url}: {e}")

    def scan_channel_fresh_videos(
        self,
        channel_name: str,
        pattern: str,
        existing_videos: List[Dict[str, Any]],
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Scan channel and return only videos not in existing_videos
        Uses cache for speed if available

        Args:
            channel_name: Channel handle
            pattern: Regex pattern
            existing_videos: List of existing video dicts
            limit: Max videos to scan

        Returns:
            List of new video dicts
        """
        # Get all videos (checks cache first)
        all_videos = self.scan_channel(channel_name, pattern, limit)

        # Get set of existing video IDs
        existing_ids = {v.get("id") for v in existing_videos}

        # Filter new videos
        new_videos = [
            video for video in all_videos
            if video.get("id") not in existing_ids
        ]

        return new_videos

    @staticmethod
    def _extract_episode_number(title: str) -> Optional[int]:
        """
        Extract episode number from title using various patterns

        Args:
            title: Video title

        Returns:
            Episode number or None if not found
        """
        # Pattern 1: 第n話 (full-width or half-width numbers)
        match = re.search(r"第([0-9０-９]+)話", title)
        if match:
            # Convert full-width numbers to half-width
            episode_str = match.group(1).translate(
                str.maketrans('０１２３４５６７８９', '0123456789')
            )
            return int(episode_str)

        # Pattern 2: Episode n, No. n, #n (with full-width number support)
        for pattern in [
            r"[Ee]pisode\s+([0-9０-９]+)",
            r"No\.\s*([0-9０-９]+)",
            r"#\s*([0-9０-９]+)",
            r"num(?:ber)?\s*([0-9０-９]+)",
        ]:
            match = re.search(pattern, title)
            if match:
                # Convert full-width numbers to half-width
                episode_str = match.group(1).translate(
                    str.maketrans('０１２３４５６７８９', '0123456789')
                )
                return int(episode_str)

        # Pattern 3: n分 available (e.g., パイロット版 - 25分 販売)
        # このケースでは番号追跡が困難のためNone
        return None

    def test_pattern(self, channel_name: str, pattern: str, limit: int = 10) -> bool:
        """
        Test if regex pattern matches any videos

        Args:
            channel_name: Channel handle
            pattern: Regex pattern to test
            limit: Number of videos to scan

        Returns:
            True if pattern matches at least one video
        """
        try:
            videos = self.scan_channel(channel_name, pattern, limit)
            return len(videos) > 0
        except (RuntimeError, ValueError, re.error):
            return False


def validate_channel_name(channel_name: str) -> bool:
    """Validate channel name format"""
    return channel_name.startswith("@") and len(channel_name) > 1


def validate_regex_pattern(pattern: str) -> bool:
    """Validate regex pattern (simply test if it compiles)"""
    try:
        re.compile(pattern)
        return True
    except re.error:
        return False
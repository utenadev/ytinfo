"""YouTube channel video scanner using yt-dlp"""
import re
import json
import subprocess
from typing import List, Dict, Any, Optional
from pathlib import Path


class YouTubeScanner:
    """Scans YouTube channels and extracts videos by regex pattern"""

    def __init__(self, verbose: bool = False):
        """
        Initialize scanner

        Args:
            verbose: Enable verbose yt-dlp output
        """
        self.verbose = verbose

    def extract_channel_id(self, channel_url: str) -> str:
        """
        Extract channel ID from channel name/URL

        Args:
            channel_url: Channel URL or @handle (e.g., @MechanicalMarie)

        Returns:
            Channel ID (UCxxxxx)
        """
        if not channel_url.startswith("@"):
            raise ValueError(f"Invalid channel format: {channel_url}")

        # Convert @handle to full YouTube URL
        if channel_url.startswith("@"):
            yt_url = f"https://www.youtube.com/{channel_url}"
        else:
            yt_url = channel_url

        # Use yt-dlp to extract channel ID
        cmd = [
            "yt-dlp",
            "--print", "%(channel_id)s",
            yt_url,
        ]

        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=120,
            text=True,
        )
        channel_id = result.stdout.strip()

        if not channel_id.startswith("UC"):
            raise RuntimeError(f"Failed to extract channel ID from {channel_url} (got: {channel_id})")

        return channel_id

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
        # Construct full YouTube URL
        yt_url = f"https://www.youtube.com/{channel_name}/videos"

        # Extract channel ID (doesn't require stderr redirect)
        channel_id_cmd = [
            "yt-dlp",
            "--print", "%(channel_id)s",
            "--quiet",
            "--no-warnings",
            yt_url,
        ]

        try:
            result = subprocess.run(
                channel_id_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=60,
                text=True,
            )
            channel_id = result.stdout.strip()
        except Exception:
            channel_id = "UCunknown"

        # Construct scan command
        cmd = [
            "yt-dlp",
            "--flat-playlist",
            "--quiet",
            "--no-warnings",
            "--print", "%(title)s\t%(id)s\t%(duration)s\t%(webpage_url)s",
            "-I1:" + str(limit),
            yt_url,
        ]

        # Execute yt-dlp scan
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=120,
                text=True,
            )
            if result.returncode != 0:
                raise RuntimeError(f"yt-dlp failed with return code {result.returncode}")
        except subprocess.TimeoutExpired:
            raise RuntimeError("yt-dlp scan timed out after 120s")

        # Parse output
        videos = []
        for line in result.stdout.strip().split("\n"):
            if not line.strip():
                continue

            parts = line.split("\t")
            if len(parts) >= 4:
                title, video_id, duration, url = parts

                # Match regex pattern
                try:
                    if re.search(pattern, title):
                        # Extract episode number
                        episode = self._extract_episode_number(title)

                        videos.append({
                            "episode": episode,
                            "title": title,
                            "url": url,
                            "id": video_id,
                            "duration": float(duration) if duration != "NA" else None,
                        })
                except re.error as e:
                    raise ValueError(f"Invalid regex pattern: {pattern} - {e}")

        # Sort by episode number (nulls last)
        videos.sort(key=lambda v: (v.get("episode") is None, v.get("episode")))

        return videos

    def scan_channel_fresh_videos(
        self,
        channel_name: str,
        pattern: str,
        existing_videos: List[Dict[str, Any]],
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Scan channel and return only videos not in existing_videos

        Args:
            channel_name: Channel handle
            pattern: Regex pattern
            existing_videos: List of existing video dicts
            limit: Max videos to scan

        Returns:
            List of new video dicts
        """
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
        match = re.search(r"第(\d+)話", title)
        if match:
            return int(match.group(1))

        # Pattern 2: Episode n, No. n, #n
        for pattern in [
            r"[Ee]pisode\s+(\d+)",
            r"No\.\s*(\d+)",
            r"#\s*(\d+)",
            r"num(?:ber)?\s*(\d+)",
        ]:
            match = re.search(pattern, title)
            if match:
                return int(match.group(1))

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
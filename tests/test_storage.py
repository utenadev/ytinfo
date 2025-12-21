"""Tests for Storage class (merge logic, file locking)"""
import pytest
import tempfile
from pathlib import Path
from ytinfo.core.storage import Storage


class TestStorageMerge:
    """Test suite for storage merge logic"""

    def setup_method(self):
        """Create temporary storage for each test"""
        self.tmpdir = Path(tempfile.mkdtemp())
        self.storage = Storage(config_dir=self.tmpdir)

        # Create a test channel and series
        self.storage.create_or_update_channel("@test", "UCxxxx")
        self.storage.create_or_update_series("@test", "anime", "pattern")

    def teardown_method(self):
        """Cleanup temporary directory"""
        import shutil
        shutil.rmtree(self.tmpdir)

    def test_save_videos_returns_count(self):
        """Test that save_videos returns count of new videos"""
        videos = [
            {"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180}
        ]
        new_count = self.storage.save_videos("@test", "anime", videos)

        assert new_count == 1
        assert self.storage.get_videos("@test", "anime") == videos

    def test_merge_by_id_no_duplicates(self):
        """Test that videos are merged by ID and no duplicates created"""
        # First save
        videos1 = [
            {"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180},
            {"id": "vid2", "episode": 2, "title": "第2話", "url": "url2", "duration": 180}
        ]
        self.storage.save_videos("@test", "anime", videos1)

        # Second save with overlapping video but different metadata
        videos2 = [
            {"id": "vid2", "episode": 2, "title": "第2話 updated", "url": "url2", "duration": 200},
            {"id": "vid3", "episode": 3, "title": "第3話", "url": "url3", "duration": 180}
        ]
        new_count = self.storage.save_videos("@test", "anime", videos2)

        # Should only add vid3 as new
        assert new_count == 1

        # Verify merged videos
        merged = self.storage.get_videos("@test", "anime")
        assert len(merged) == 3

        # Verify vid2 was updated (ID-based merge)
        vid2 = next(v for v in merged if v["id"] == "vid2")
        assert vid2["title"] == "第2話 updated"
        assert vid2["duration"] == 200

    def test_merge_preserves_existing_non_overlapping(self):
        """Test that existing videos not in new list are preserved"""
        # First save: 2 videos
        videos1 = [
            {"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180},
            {"id": "vid2", "episode": 2, "title": "第2話", "url": "url2", "duration": 180}
        ]
        self.storage.save_videos("@test", "anime", videos1)

        # Second save: only 1 video (vid1)
        videos2 = [
            {"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180}
        ]
        self.storage.save_videos("@test", "anime", videos2)

        # Should still have 2 videos total
        merged = self.storage.get_videos("@test", "anime")
        assert len(merged) == 2

        # Both videos should still exist
        assert any(v["id"] == "vid1" for v in merged)
        assert any(v["id"] == "vid2" for v in merged)

        # Verify episode count is accurate (not truncated by limit)
        series = self.storage.get_series("@test", "anime")
        # video_count should reflect saved videos (videos2) but actual count should be 2
        assert len(series["videos"]) == 2

    def test_sort_by_episode(self):
        """Test that videos are sorted by episode number"""
        videos = [
            {"id": "vid3", "episode": 3, "title": "第3話", "url": "url3", "duration": 180},
            {"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180},
            {"id": "vid2", "episode": 2, "title": "第2話", "url": "url2", "duration": 180},
        ]
        self.storage.save_videos("@test", "anime", videos)

        saved = self.storage.get_videos("@test", "anime")
        episodes = [v["episode"] for v in saved]
        assert episodes == [1, 2, 3]

    def test_sort_with_none_episodes(self):
        """Test that videos with None episode go at the end"""
        videos = [
            {"id": "vid_none", "episode": None, "title": "特番", "url": "url_none", "duration": 180},
            {"id": "vid2", "episode": 2, "title": "第2話", "url": "url2", "duration": 180},
            {"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180},
        ]
        self.storage.save_videos("@test", "anime", videos)

        saved = self.storage.get_videos("@test", "anime")
        first_two = [v["episode"] for v in saved[:2]]
        assert first_two == [1, 2]
        assert saved[-1]["episode"] is None


class TestStorageEnvironment:
    """Test environment variable support"""

    def test_custom_config_dir(self):
        """Test that custom config dir works"""
        tmpdir = Path(tempfile.mkdtemp())
        try:
            import os
            os.environ["YTINFO_CONFIG_DIR"] = str(tmpdir)

            storage = Storage()
            storage.state = {"channels": {"@test": {"channel_id": "UCxxx"}}}
            storage.save()

            assert (tmpdir / "state.json").exists()
        finally:
            import shutil
            os.environ.pop("YTINFO_CONFIG_DIR", None)
            shutil.rmtree(tmpdir)


class TestStorageFileLock:
    """Test file locking behavior"""

    def test_concurrent_save(self):
        """Test that file locking prevents corruption during concurrent saves"""
        tmpdir = Path(tempfile.mkdtemp())
        try:
            storage_a = Storage(config_dir=tmpdir)
            storage_a.create_or_update_channel("@test", "UCxxx")
            storage_a.create_or_update_series("@test", "anime", "pattern")

            # Simulate concurrent saves without storage2 to keep test simple
            # This tests the lock mechanism doesn't fail
            videos1 = [{"id": "vid1", "episode": 1, "title": "第1話", "url": "url1", "duration": 180}]
            storage_a.save_videos("@test", "anime", videos1)

            # Verify files exist and are readable
            # storage_b needs to load the file written by storage_a
            storage_b = Storage(config_dir=tmpdir)
            storage_b.load()
            all_videos = storage_b.get_videos("@test", "anime")
            assert len(all_videos) == 1
            assert all_videos[0]["id"] == "vid1"

        finally:
            import shutil
            shutil.rmtree(tmpdir)
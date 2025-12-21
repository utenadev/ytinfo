"""Tests for YouTubeScanner._extract_episode_number()"""
import pytest
from ytinfo.core.scanner import YouTubeScanner


class TestEpisodeNumberExtraction:
    """Test suite for episode number extraction with various patterns"""

    def test_half_width_numbers(self):
        """Test standard half-width Arabic numerals (既存機能)"""
        assert YouTubeScanner._extract_episode_number("第1話") == 1
        assert YouTubeScanner._extract_episode_number("第10話") == 10
        assert YouTubeScanner._extract_episode_number("第100話") == 100

    def test_full_width_numbers(self):
        """Test full-width numbers (新機能)"""
        assert YouTubeScanner._extract_episode_number("第１話") == 1
        assert YouTubeScanner._extract_episode_number("第１０話") == 10
        assert YouTubeScanner._extract_episode_number("第１００話") == 100
        
    def test_mixed_numbers(self):
        """Test mixed full-width and half-width"""
        assert YouTubeScanner._extract_episode_number("第1２話") == 12
        assert YouTubeScanner._extract_episode_number("第１２3話") == 123

    def test_episode_patterns_in_full_width(self):
        """Test Episode n patterns with full-width numbers"""
        assert YouTubeScanner._extract_episode_number("Episode ５") == 5
        assert YouTubeScanner._extract_episode_number("episode １０") == 10

    def test_no_pattern_in_full_width(self):
        """Test No. n patterns with full-width numbers"""
        assert YouTubeScanner._extract_episode_number("No. １") == 1
        assert YouTubeScanner._extract_episode_number("No. ２５") == 25

    def test_hash_pattern_in_full_width(self):
        """Test #n patterns with full-width numbers"""
        assert YouTubeScanner._extract_episode_number("# ５") == 5
        assert YouTubeScanner._extract_episode_number("#１００") == 100

    def test_zero_padded_numbers(self):
        """Test zero-padded episode numbers"""
        assert YouTubeScanner._extract_episode_number("第01話") == 1
        assert YouTubeScanner._extract_episode_number("第001話") == 1
        assert YouTubeScanner._extract_episode_number("第０１話") == 1

    def test_no_episode_number(self):
        """Test titles without episode numbers return None"""
        assert YouTubeScanner._extract_episode_number("パイロット版 - 25分") is None
        assert YouTubeScanner._extract_episode_number("特別編") is None
        assert YouTubeScanner._extract_episode_number("Trailer") is None
        assert YouTubeScanner._extract_episode_number("Anime OP") is None

    def test_romaji_numbers(self):
        """Test that romaji numbers are not extracted"""
        assert YouTubeScanner._extract_episode_number("Episode One") is None
        assert YouTubeScanner._extract_episode_number("第壱話") is None

    def test_multiple_numbers_returns_first(self):
        """Test behavior when multiple numbers present"""
        # First match wins
        assert YouTubeScanner._extract_episode_number("第1話 第2話") == 1

    def test_edge_cases(self):
        """Test edge cases and special scenarios"""
        # Large numbers
        assert YouTubeScanner._extract_episode_number("第999話") == 999

        # Contains numbers but not episode pattern
        assert YouTubeScanner._extract_episode_number("2025年1月") is None

        # Number at start
        assert YouTubeScanner._extract_episode_number("1話") is None  # 第 is required
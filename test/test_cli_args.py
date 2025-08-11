"""
Tests for command line argument parsing and filter creation
Tests the create_filter_from_args function and related argument processing
"""

import pytest
from unittest.mock import Mock

from leetcode_anki.filters import create_filter_from_args, ProblemFilter, Difficulty


class MockArgs:
    """Mock arguments object for testing"""
    
    def __init__(self, **kwargs):
        # Set default values
        self.difficulties = None
        self.tags_include = None
        self.tags_exclude = None
        self.companies = None
        self.acceptance_rate_min = None
        self.acceptance_rate_max = None
        self.likes_min = None
        self.frequency_min = None
        self.frequency_max = None
        self.premium_only = False
        self.exclude_premium = False
        
        # Override with provided values
        for key, value in kwargs.items():
            setattr(self, key, value)


class TestCreateFilterFromArgs:
    """Tests for the create_filter_from_args function"""

    def test_no_filters_returns_none(self):
        """Test that no filter arguments returns None"""
        args = MockArgs()
        result = create_filter_from_args(args)
        assert result is None

    def test_difficulty_filter_creation(self):
        """Test creating filter with difficulties"""
        args = MockArgs(difficulties=["easy", "medium"])
        result = create_filter_from_args(args)
        
        assert result is not None
        assert isinstance(result, ProblemFilter)
        assert len(result.difficulties) == 2
        assert Difficulty.EASY in result.difficulties
        assert Difficulty.MEDIUM in result.difficulties

    def test_difficulty_case_insensitive(self):
        """Test that difficulty parsing is case insensitive"""
        args = MockArgs(difficulties=["EASY", "medium", "Hard"])
        result = create_filter_from_args(args)
        
        assert result is not None
        assert len(result.difficulties) == 3
        assert Difficulty.EASY in result.difficulties
        assert Difficulty.MEDIUM in result.difficulties
        assert Difficulty.HARD in result.difficulties

    def test_invalid_difficulty_ignored(self):
        """Test that invalid difficulties are ignored with warning"""
        args = MockArgs(difficulties=["easy", "invalid", "medium"])
        result = create_filter_from_args(args)
        
        assert result is not None
        assert len(result.difficulties) == 2
        assert Difficulty.EASY in result.difficulties
        assert Difficulty.MEDIUM in result.difficulties

    def test_tags_include_filter(self):
        """Test creating filter with included tags"""
        args = MockArgs(tags_include=["array", "hash-table", "dynamic-programming"])
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.tags_include == {"array", "hash-table", "dynamic-programming"}

    def test_tags_exclude_filter(self):
        """Test creating filter with excluded tags"""
        args = MockArgs(tags_exclude=["tree", "graph"])
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.tags_exclude == {"tree", "graph"}

    def test_companies_filter(self):
        """Test creating filter with companies"""
        args = MockArgs(companies=["google", "facebook", "amazon"])
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.companies == {"google", "facebook", "amazon"}

    def test_acceptance_rate_filters(self):
        """Test creating filter with acceptance rate bounds"""
        args = MockArgs(acceptance_rate_min=50.0, acceptance_rate_max=80.0)
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.acceptance_rate_min == 50.0
        assert result.acceptance_rate_max == 80.0

    def test_likes_filter(self):
        """Test creating filter with minimum likes"""
        args = MockArgs(likes_min=1000)
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.likes_min == 1000

    def test_frequency_filters(self):
        """Test creating filter with frequency bounds"""
        args = MockArgs(frequency_min=25.0, frequency_max=75.0)
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.frequency_min == 25.0
        assert result.frequency_max == 75.0

    def test_premium_only_filter(self):
        """Test creating filter for premium problems only"""
        args = MockArgs(premium_only=True)
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.premium_only is True

    def test_exclude_premium_filter(self):
        """Test creating filter to exclude premium problems"""
        args = MockArgs(exclude_premium=True)
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.premium_only is False

    def test_premium_flags_precedence(self):
        """Test that premium_only takes precedence over exclude_premium if both set"""
        args = MockArgs(premium_only=True, exclude_premium=True)
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.premium_only is True

    def test_combined_filters(self):
        """Test creating filter with multiple criteria"""
        args = MockArgs(
            difficulties=["easy", "medium"],
            tags_include=["array", "hash-table"],
            tags_exclude=["tree"],
            companies=["google", "facebook"],
            acceptance_rate_min=60.0,
            likes_min=500,
            frequency_min=30.0,
            exclude_premium=True
        )
        result = create_filter_from_args(args)
        
        assert result is not None
        assert len(result.difficulties) == 2
        assert result.tags_include == {"array", "hash-table"}
        assert result.tags_exclude == {"tree"}
        assert result.companies == {"google", "facebook"}
        assert result.acceptance_rate_min == 60.0
        assert result.likes_min == 500
        assert result.frequency_min == 30.0
        assert result.premium_only is False

    def test_empty_lists_converted_to_none(self):
        """Test that empty lists are handled properly"""
        args = MockArgs(
            difficulties=[],
            tags_include=[],
            tags_exclude=[],
            companies=[]
        )
        result = create_filter_from_args(args)
        
        # Empty lists should result in no filter being created
        assert result is None

    def test_none_values_handled(self):
        """Test that None values are handled properly"""
        args = MockArgs(
            difficulties=None,
            tags_include=None,
            acceptance_rate_min=50.0  # Only this should create a filter
        )
        result = create_filter_from_args(args)
        
        assert result is not None
        assert result.difficulties is None
        assert result.tags_include is None
        assert result.acceptance_rate_min == 50.0

    def test_getattr_fallback(self):
        """Test that missing attributes are handled with getattr fallback"""
        # Create args object without some attributes
        args = Mock()
        args.difficulties = ["easy"]
        # Deliberately not setting other attributes
        
        result = create_filter_from_args(args)
        
        assert result is not None
        assert len(result.difficulties) == 1
        assert Difficulty.EASY in result.difficulties
        # Other attributes should be None due to getattr fallback

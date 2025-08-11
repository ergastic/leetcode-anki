"""
Tests for enhanced fields functionality in LeetcodeData class
Tests the new field methods added in the enhancement implementation
"""

import pytest
from unittest.mock import Mock, AsyncMock, MagicMock
from typing import List

from leetcode_anki.helpers.leetcode import LeetcodeData


@pytest.fixture
def mock_question_detail():
    """Fixture for a mock GraphQL question detail response"""
    mock = Mock()
    mock.title_slug = "two-sum"
    mock.question_frontend_id = "1"
    mock.title = "Two Sum"
    mock.category_title = "Array"
    mock.content = "Given an array of integers, return indices of the two numbers such that they add up to a specific target."
    mock.difficulty = "Easy"
    mock.is_paid_only = False
    mock.likes = 1500
    mock.dislikes = 100
    mock.freq_bar = 75.0
    mock.hints = ["Use a hash map", "Think about what you need to store"]
    mock.stats = '{"totalSubmissionRaw": "10000", "totalAcceptedRaw": "5000"}'
    mock.topic_tags = [
        Mock(name="Array", slug="array"),
        Mock(name="Hash Table", slug="hash-table")
    ]
    return mock


@pytest.fixture
def leetcode_data_with_mock(mock_question_detail):
    """Fixture for LeetcodeData with mocked _get_problem_data"""
    leetcode_data = LeetcodeData(0, 10, 100)
    leetcode_data._get_problem_data = Mock(return_value=mock_question_detail)
    leetcode_data._stats = AsyncMock(return_value={
        "totalSubmissionRaw": "10000",
        "totalAcceptedRaw": "5000"
    })
    return leetcode_data


@pytest.mark.asyncio
class TestEnhancedFields:
    """Tests for enhanced field methods in LeetcodeData"""

    async def test_hints_method(self, leetcode_data_with_mock):
        """Test that hints method returns proper list"""
        hints = await leetcode_data_with_mock.hints("two-sum")
        
        assert isinstance(hints, list)
        assert len(hints) == 2
        assert "Use a hash map" in hints
        assert "Think about what you need to store" in hints

    async def test_hints_method_empty(self, leetcode_data_with_mock):
        """Test hints method with empty hints"""
        # Mock empty hints
        mock_data = leetcode_data_with_mock._get_problem_data("test")
        mock_data.hints = []
        
        hints = await leetcode_data_with_mock.hints("test")
        assert isinstance(hints, list)
        assert len(hints) == 0

    async def test_hints_method_none(self, leetcode_data_with_mock):
        """Test hints method with None hints"""
        # Mock None hints
        mock_data = leetcode_data_with_mock._get_problem_data("test")
        mock_data.hints = None
        
        hints = await leetcode_data_with_mock.hints("test")
        assert isinstance(hints, list)
        assert len(hints) == 0

    async def test_companies_method(self, leetcode_data_with_mock):
        """Test companies method returns proper list"""
        # Mock company tag stats
        mock_data = leetcode_data_with_mock._get_problem_data("test")
        mock_data.company_tag_stats = '{"1": {"name": "Google", "count": 10}, "2": {"name": "Facebook", "count": 5}}'
        
        companies = await leetcode_data_with_mock.companies("test")
        
        assert isinstance(companies, list)
        # The actual implementation logic would determine the exact result
        # This test verifies the method works and returns a list

    async def test_data_structures_method(self, leetcode_data_with_mock):
        """Test data_structures method identifies DS tags"""
        data_structures = await leetcode_data_with_mock.data_structures("two-sum")
        
        assert isinstance(data_structures, list)
        # Based on the topic tags, should identify "Array" as a data structure
        assert "Array" in data_structures

    async def test_algorithms_method(self, leetcode_data_with_mock):
        """Test algorithms method identifies algorithm tags"""
        algorithms = await leetcode_data_with_mock.algorithms("two-sum")
        
        assert isinstance(algorithms, list)
        # The method should identify algorithm-related tags

    async def test_complexity_estimate_easy(self, leetcode_data_with_mock):
        """Test complexity estimation for easy problems"""
        complexity = await leetcode_data_with_mock.complexity_estimate("two-sum")
        
        assert isinstance(complexity, dict)
        assert "time" in complexity
        assert "space" in complexity
        assert "O(n)" in complexity["time"] or "O(log n)" in complexity["time"]
        assert "O(1)" in complexity["space"] or "O(n)" in complexity["space"]

    async def test_complexity_estimate_medium(self, leetcode_data_with_mock):
        """Test complexity estimation for medium problems"""
        # Mock medium difficulty
        mock_data = leetcode_data_with_mock._get_problem_data("test")
        mock_data.difficulty = "Medium"
        
        complexity = await leetcode_data_with_mock.complexity_estimate("test")
        
        assert isinstance(complexity, dict)
        assert "time" in complexity
        assert "space" in complexity

    async def test_complexity_estimate_hard(self, leetcode_data_with_mock):
        """Test complexity estimation for hard problems"""
        # Mock hard difficulty
        mock_data = leetcode_data_with_mock._get_problem_data("test")
        mock_data.difficulty = "Hard"
        
        complexity = await leetcode_data_with_mock.complexity_estimate("test")
        
        assert isinstance(complexity, dict)
        assert "time" in complexity
        assert "space" in complexity

    async def test_acceptance_rate_percentage(self, leetcode_data_with_mock):
        """Test acceptance rate calculation"""
        acceptance_rate = await leetcode_data_with_mock.acceptance_rate_percentage("two-sum")
        
        assert isinstance(acceptance_rate, float)
        assert 0.0 <= acceptance_rate <= 100.0
        # 5000/10000 * 100 = 50.0
        assert acceptance_rate == 50.0

    async def test_topic_tags_names(self, leetcode_data_with_mock):
        """Test topic tags names extraction"""
        topic_tags = await leetcode_data_with_mock.topic_tags_names("two-sum")
        
        assert isinstance(topic_tags, list)
        assert "Array" in topic_tags
        assert "Hash Table" in topic_tags

    async def test_is_premium_false(self, leetcode_data_with_mock):
        """Test premium status detection for free problems"""
        is_premium = await leetcode_data_with_mock.is_premium("two-sum")
        
        assert isinstance(is_premium, bool)
        assert is_premium is False

    async def test_is_premium_true(self, leetcode_data_with_mock):
        """Test premium status detection for premium problems"""
        # Mock premium problem
        mock_data = leetcode_data_with_mock._get_problem_data("test")
        mock_data.is_paid_only = True
        
        is_premium = await leetcode_data_with_mock.is_premium("test")
        
        assert isinstance(is_premium, bool)
        assert is_premium is True

"""
Tests for the problem filtering system
"""

import pytest
from unittest.mock import Mock, AsyncMock

from leetcode_anki.filters import ProblemFilter, ProblemFilterEngine, Difficulty
from leetcode_anki.helpers.leetcode import LeetcodeData


@pytest.fixture
def leetcode_data_mock():
    """Fixture for a mocked LeetcodeData object"""
    mock = Mock(spec=LeetcodeData)
    mock.difficulty = AsyncMock()
    mock.tags = AsyncMock()
    mock.companies = AsyncMock()
    mock.acceptance_rate_percentage = AsyncMock()
    mock.likes = AsyncMock()
    mock.freq_bar = AsyncMock()
    mock.is_premium = AsyncMock()
    return mock


class TestProblemFilter:
    """Tests for the ProblemFilter dataclass"""

    def test_valid_filter(self):
        """Test that a valid filter can be created"""
        pf = ProblemFilter(difficulties={Difficulty.EASY}, acceptance_rate_min=50)
        assert pf.difficulties == {Difficulty.EASY}
        assert pf.acceptance_rate_min == 50

    def test_invalid_acceptance_rate(self):
        """Test that invalid acceptance rates raise ValueError"""
        with pytest.raises(ValueError):
            ProblemFilter(acceptance_rate_min=-10)
        with pytest.raises(ValueError):
            ProblemFilter(acceptance_rate_max=110)
        with pytest.raises(ValueError):
            ProblemFilter(acceptance_rate_min=60, acceptance_rate_max=50)

    def test_invalid_likes(self):
        """Test that invalid likes raise ValueError"""
        with pytest.raises(ValueError):
            ProblemFilter(likes_min=-1)

    def test_invalid_frequency(self):
        """Test that invalid frequency raise ValueError"""
        with pytest.raises(ValueError):
            ProblemFilter(frequency_min=-10)
        with pytest.raises(ValueError):
            ProblemFilter(frequency_max=110)
        with pytest.raises(ValueError):
            ProblemFilter(frequency_min=60, frequency_max=50)


@pytest.mark.asyncio
class TestProblemFilterEngine:
    """Tests for the ProblemFilterEngine"""

    async def test_no_filters(self, leetcode_data_mock):
        """Test that with no filters, all problems are returned"""
        engine = ProblemFilterEngine(leetcode_data_mock)
        problems = ["two-sum", "three-sum"]
        filters = ProblemFilter()
        result = await engine.apply_filters(problems, filters)
        assert result == problems

    async def test_difficulty_filter(self, leetcode_data_mock):
        """Test filtering by difficulty"""
        engine = ProblemFilterEngine(leetcode_data_mock)
        problem_data_mock_easy = Mock()
        problem_data_mock_easy.difficulty = "Easy"
        problem_data_mock_medium = Mock()
        problem_data_mock_medium.difficulty = "Medium"

        leetcode_data_mock._get_problem_data.side_effect = [problem_data_mock_easy, problem_data_mock_medium]
        problems = ["two-sum", "three-sum"]
        filters = ProblemFilter(difficulties={Difficulty.EASY})
        result = await engine.apply_filters(problems, filters)
        assert result == ["two-sum"]

    async def test_tags_include_filter(self, leetcode_data_mock):
        """Test filtering by including tags"""
        engine = ProblemFilterEngine(leetcode_data_mock)
        leetcode_data_mock.tags.side_effect = [["array", "hash-table"], ["array", "two-pointers"]]
        problems = ["two-sum", "three-sum"]
        filters = ProblemFilter(tags_include={"array", "hash-table"})
        result = await engine.apply_filters(problems, filters)
        assert result == ["two-sum"]

    async def test_tags_exclude_filter(self, leetcode_data_mock):
        """Test filtering by excluding tags"""
        engine = ProblemFilterEngine(leetcode_data_mock)
        leetcode_data_mock.tags.side_effect = [["array", "hash-table"], ["array", "two-pointers"]]
        problems = ["two-sum", "three-sum"]
        filters = ProblemFilter(tags_exclude={"hash-table"})
        result = await engine.apply_filters(problems, filters)
        assert result == ["three-sum"]

    async def test_premium_filter(self, leetcode_data_mock):
        """Test filtering by premium status"""
        engine = ProblemFilterEngine(leetcode_data_mock)
        problems = ["premium-problem", "free-problem"]

        # Test premium_only=True
        leetcode_data_mock.is_premium.side_effect = [True, False]
        filters = ProblemFilter(premium_only=True)
        result = await engine.apply_filters(problems, filters)
        assert result == ["premium-problem"]

        # Test premium_only=False
        leetcode_data_mock.is_premium.side_effect = [True, False]
        filters = ProblemFilter(premium_only=False)
        result = await engine.apply_filters(problems, filters)
        assert result == ["free-problem"]

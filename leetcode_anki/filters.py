"""
Problem filtering system for leetcode-anki
Provides granular filtering options for LeetCode problems
"""

from dataclasses import dataclass
from typing import List, Optional, Set
from enum import Enum
import logging

from .helpers.leetcode import LeetcodeData


class Difficulty(Enum):
    """Problem difficulty levels"""
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"


@dataclass
class ProblemFilter:
    """
    Configuration for filtering problems
    
    All filters are optional and will be applied as AND conditions
    If a filter is None, it won't be applied
    """
    # Problem characteristics
    difficulties: Optional[Set[Difficulty]] = None
    tags_include: Optional[Set[str]] = None  # Problem must have ALL these tags
    tags_exclude: Optional[Set[str]] = None  # Problem must not have ANY of these tags
    companies: Optional[Set[str]] = None     # Problem associated with these companies
    
    # Statistics filters
    acceptance_rate_min: Optional[float] = None  # Minimum acceptance rate (0-100)
    acceptance_rate_max: Optional[float] = None  # Maximum acceptance rate (0-100)
    likes_min: Optional[int] = None              # Minimum likes
    frequency_min: Optional[float] = None        # Minimum frequency bar (0-100)
    frequency_max: Optional[float] = None        # Maximum frequency bar (0-100)
    
    # Premium status
    premium_only: Optional[bool] = None          # True: only premium, False: only free, None: both
    
    def __post_init__(self):
        """Validate filter parameters"""
        if self.acceptance_rate_min is not None and (self.acceptance_rate_min < 0 or self.acceptance_rate_min > 100):
            raise ValueError("acceptance_rate_min must be between 0 and 100")
            
        if self.acceptance_rate_max is not None and (self.acceptance_rate_max < 0 or self.acceptance_rate_max > 100):
            raise ValueError("acceptance_rate_max must be between 0 and 100")
            
        if (self.acceptance_rate_min is not None and 
            self.acceptance_rate_max is not None and 
            self.acceptance_rate_min > self.acceptance_rate_max):
            raise ValueError("acceptance_rate_min cannot be greater than acceptance_rate_max")
            
        if self.likes_min is not None and self.likes_min < 0:
            raise ValueError("likes_min must be non-negative")
            
        if self.frequency_min is not None and (self.frequency_min < 0 or self.frequency_min > 100):
            raise ValueError("frequency_min must be between 0 and 100")
            
        if self.frequency_max is not None and (self.frequency_max < 0 or self.frequency_max > 100):
            raise ValueError("frequency_max must be between 0 and 100")
            
        if (self.frequency_min is not None and 
            self.frequency_max is not None and 
            self.frequency_min > self.frequency_max):
            raise ValueError("frequency_min cannot be greater than frequency_max")


class ProblemFilterEngine:
    """
    Engine for applying filters to LeetCode problems
    """
    
    def __init__(self, leetcode_data: LeetcodeData):
        self.leetcode_data = leetcode_data
    
    async def apply_filters(self, problems: List[str], filters: ProblemFilter) -> List[str]:
        """
        Apply filters to a list of problem slugs
        
        Args:
            problems: List of problem slugs to filter
            filters: Filter configuration
            
        Returns:
            List of problem slugs that pass all filters
        """
        if not filters:
            return problems
            
        filtered_problems = []
        
        logging.info(f"Applying filters to {len(problems)} problems")
        
        for problem_slug in problems:
            try:
                if await self._passes_filters(problem_slug, filters):
                    filtered_problems.append(problem_slug)
            except Exception as e:
                logging.warning(f"Error filtering problem {problem_slug}: {e}")
                continue
                
        logging.info(f"Filtered to {len(filtered_problems)} problems")
        return filtered_problems
    
    async def _passes_filters(self, problem_slug: str, filters: ProblemFilter) -> bool:
        """
        Check if a single problem passes all filters
        
        Args:
            problem_slug: Problem slug to check
            filters: Filter configuration
            
        Returns:
            True if problem passes all filters, False otherwise
        """
        # Difficulty filter
        if filters.difficulties is not None:
            data = self.leetcode_data._get_problem_data(problem_slug)
            problem_difficulty = Difficulty(data.difficulty)
            if problem_difficulty not in filters.difficulties:
                return False
        
        # Tags include filter (problem must have ALL specified tags)
        if filters.tags_include is not None:
            problem_tags = set(await self.leetcode_data.tags(problem_slug))
            if not filters.tags_include.issubset(problem_tags):
                return False
        
        # Tags exclude filter (problem must not have ANY of these tags)
        if filters.tags_exclude is not None:
            problem_tags = set(await self.leetcode_data.tags(problem_slug))
            if filters.tags_exclude.intersection(problem_tags):
                return False
        
        # Companies filter
        if filters.companies is not None:
            problem_companies = set(await self.leetcode_data.companies(problem_slug))
            if not filters.companies.intersection(problem_companies):
                return False
        
        # Acceptance rate filters
        if filters.acceptance_rate_min is not None or filters.acceptance_rate_max is not None:
            acceptance_rate = await self.leetcode_data.acceptance_rate_percentage(problem_slug)
            
            if filters.acceptance_rate_min is not None and acceptance_rate < filters.acceptance_rate_min:
                return False
                
            if filters.acceptance_rate_max is not None and acceptance_rate > filters.acceptance_rate_max:
                return False
        
        # Likes filter
        if filters.likes_min is not None:
            likes = await self.leetcode_data.likes(problem_slug)
            if likes < filters.likes_min:
                return False
        
        # Frequency filters
        if filters.frequency_min is not None or filters.frequency_max is not None:
            frequency = await self.leetcode_data.freq_bar(problem_slug)
            
            if filters.frequency_min is not None and frequency < filters.frequency_min:
                return False
                
            if filters.frequency_max is not None and frequency > filters.frequency_max:
                return False
        
        # Premium status filter
        if filters.premium_only is not None:
            is_premium = await self.leetcode_data.is_premium(problem_slug)
            if filters.premium_only != is_premium:
                return False
        
        return True


def create_filter_from_args(args) -> Optional[ProblemFilter]:
    """
    Create a ProblemFilter from command line arguments
    
    Args:
        args: Parsed command line arguments
        
    Returns:
        ProblemFilter instance or None if no filters specified
    """
    # Check if any filter arguments are provided
    has_filters = any([
        getattr(args, 'difficulties', None),
        getattr(args, 'tags_include', None),
        getattr(args, 'tags_exclude', None),
        getattr(args, 'companies', None),
        getattr(args, 'acceptance_rate_min', None),
        getattr(args, 'acceptance_rate_max', None),
        getattr(args, 'likes_min', None),
        getattr(args, 'frequency_min', None),
        getattr(args, 'frequency_max', None),
        getattr(args, 'premium_only', None),
        getattr(args, 'exclude_premium', None)
    ])
    
    if not has_filters:
        return None
    
    # Convert string difficulties to Difficulty enum
    difficulties = None
    if getattr(args, 'difficulties', None):
        difficulties = set()
        for diff_str in args.difficulties:
            try:
                difficulties.add(Difficulty(diff_str.title()))
            except ValueError:
                logging.warning(f"Invalid difficulty: {diff_str}")
    
    # Convert premium flags to premium_only bool
    premium_only = None
    if getattr(args, 'premium_only', False):
        premium_only = True
    elif getattr(args, 'exclude_premium', False):
        premium_only = False
    
    # Convert tag lists to sets
    tags_include = set(args.tags_include) if getattr(args, 'tags_include', None) else None
    tags_exclude = set(args.tags_exclude) if getattr(args, 'tags_exclude', None) else None
    companies = set(args.companies) if getattr(args, 'companies', None) else None
    
    return ProblemFilter(
        difficulties=difficulties,
        tags_include=tags_include,
        tags_exclude=tags_exclude,
        companies=companies,
        acceptance_rate_min=getattr(args, 'acceptance_rate_min', None),
        acceptance_rate_max=getattr(args, 'acceptance_rate_max', None),
        likes_min=getattr(args, 'likes_min', None),
        frequency_min=getattr(args, 'frequency_min', None),
        frequency_max=getattr(args, 'frequency_max', None),
        premium_only=premium_only
    )

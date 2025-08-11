# Leetcode Anki Cards Extension Plan

## Current State Analysis

The project currently generates Anki cards with these fields:
- **Basic Info**: Slug, ID, Title, Topic, Difficulty, Paid status
- **Statistics**: Likes, Dislikes, Total/Accepted submissions, Acceptance rate, Frequency
- **Content**: Problem description
- **Tags**: Problem tags for categorization

## 1. Additional Fields Enhancement

### 1.1 New Fields to Add

**Problem Metadata:**
- `Hints` - Problem hints (already available in API)
- `Companies` - Companies that frequently ask this problem
- `SimilarProblems` - Related problems
- `DataStructures` - Primary data structures used
- `Algorithms` - Primary algorithms/techniques
- `TimeComplexity` - Expected time complexity
- `SpaceComplexity` - Expected space complexity

**User Progress Tracking:**
- `SolvedDate` - Date when user solved it
- `AttemptCount` - Number of attempts
- `LastReviewed` - Last review date
- `PersonalRating` - User's difficulty rating (1-5)
- `Notes` - Personal notes
- `SolutionApproach` - User's solution strategy

**Enhanced Statistics:**
- `AcceptanceRateCategory` - Easy/Medium/Hard acceptance comparison
- `PopularityRank` - Ranking among similar difficulty problems
- `RecentFrequency` - Frequency in last 6 months vs all time

### 1.2 Implementation Plan

**Step 1: Extend LeetcodeData Class**
```python
# New methods to add to leetcode_anki/helpers/leetcode.py
async def hints(self, problem_slug: str) -> List[str]
async def companies(self, problem_slug: str) -> List[str]  
async def similar_problems(self, problem_slug: str) -> List[Dict[str, str]]
async def data_structures(self, problem_slug: str) -> List[str]
async def algorithms(self, problem_slug: str) -> List[str]
async def complexities(self, problem_slug: str) -> Dict[str, str]
```

**Step 2: Update Anki Model**
```python
# Extend fields in generate.py
fields=[
    # Existing fields...
    {"name": "Hints"},
    {"name": "Companies"}, 
    {"name": "SimilarProblems"},
    {"name": "DataStructures"},
    {"name": "Algorithms"},
    {"name": "TimeComplexity"},
    {"name": "SpaceComplexity"},
    {"name": "PersonalNotes"},
    {"name": "SolutionApproach"},
]
```

**Step 3: Enhanced Card Templates**
- Create multiple card templates (Basic, Advanced, Review)
- Add collapsible sections for hints and similar problems
- Include progress tracking elements

## 2. More Granular Filter Options

### 2.1 Current Filtering Limitations
- Only supports basic range (start/stop) and list ID filtering
- No difficulty, tag, or company-based filtering
- No user progress filtering

### 2.2 New Filter Categories

**Problem Characteristics:**
- `--difficulties` - Filter by Easy/Medium/Hard
- `--tags` - Include/exclude specific tags
- `--companies` - Filter by companies
- `--acceptance-rate-min/max` - Acceptance rate range
- `--likes-min` - Minimum likes threshold
- `--frequency-min/max` - Frequency range

**User Progress:**
- `--unsolved-only` - Only problems not yet solved
- `--review-due` - Problems due for review
- `--last-attempt-before` - Problems not attempted since date
- `--difficulty-rating` - Personal difficulty rating

**Advanced Filters:**
- `--data-structures` - Problems using specific data structures
- `--algorithms` - Problems using specific algorithms
- `--similar-to` - Problems similar to a given problem
- `--exclude-premium` - Exclude premium problems

### 2.3 Implementation Plan

**Step 1: Create Filter System**
```python
# New file: leetcode_anki/filters.py
from dataclasses import dataclass
from typing import List, Optional, Set
from enum import Enum

class Difficulty(Enum):
    EASY = "Easy"
    MEDIUM = "Medium"  
    HARD = "Hard"

@dataclass
class ProblemFilter:
    difficulties: Optional[Set[Difficulty]] = None
    tags_include: Optional[Set[str]] = None
    tags_exclude: Optional[Set[str]] = None
    companies: Optional[Set[str]] = None
    acceptance_rate_min: Optional[float] = None
    acceptance_rate_max: Optional[float] = None
    likes_min: Optional[int] = None
    frequency_min: Optional[float] = None
    frequency_max: Optional[float] = None
    premium_only: Optional[bool] = None

class ProblemFilterEngine:
    def __init__(self, leetcode_data: LeetcodeData):
        self.leetcode_data = leetcode_data
    
    async def apply_filters(self, problems: List[str], filters: ProblemFilter) -> List[str]:
        # Filter implementation
        pass
```

**Step 2: Extend Command Line Arguments**
```python
# Update generate.py argument parser
parser.add_argument("--difficulties", nargs="+", 
                   choices=["easy", "medium", "hard"],
                   help="Filter by difficulties")
parser.add_argument("--tags-include", nargs="+",
                   help="Include only problems with these tags")
parser.add_argument("--tags-exclude", nargs="+", 
                   help="Exclude problems with these tags")
parser.add_argument("--companies", nargs="+",
                   help="Filter by companies")
parser.add_argument("--acceptance-rate-min", type=float,
                   help="Minimum acceptance rate")
parser.add_argument("--likes-min", type=int,
                   help="Minimum likes")
parser.add_argument("--premium-only", action="store_true",
                   help="Include only premium problems")
parser.add_argument("--exclude-premium", action="store_true", 
                   help="Exclude premium problems")
```

**Step 3: Enhanced API Queries**
```python
# Extend GraphQL queries to fetch additional data
# Update _get_problems_data_page method to include new fields
query = """
query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionListFilterInput) {
  problemsetQuestionList: questionList(...) {
    questions: data {
      # Existing fields...
      hints
      companyTags {
        name
        slug
      }
      similarQuestions
      # Additional fields...
    }
  }
}
"""
```

## 3. Configuration System

### 3.1 Configuration File Support
Create `config.yaml` support for:
- Default filter preferences
- Custom field mappings
- Card template preferences
- API rate limiting settings

```python
# New file: leetcode_anki/config.py
from dataclasses import dataclass
from typing import Dict, List, Optional
import yaml

@dataclass
class Config:
    default_filters: Dict[str, any]
    custom_fields: List[str]
    rate_limit_delay: float
    card_template: str
    
    @classmethod
    def from_file(cls, path: str) -> 'Config':
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)
```

## 4. Database/Progress Tracking

### 4.1 Local Progress Database
```python
# New file: leetcode_anki/progress.py
import sqlite3
from datetime import datetime
from typing import Optional

class ProgressTracker:
    def __init__(self, db_path: str = "leetcode_progress.db"):
        self.db_path = db_path
        self._init_db()
    
    def mark_solved(self, problem_slug: str, solution_approach: str):
        # Track when problems are solved
        pass
    
    def add_note(self, problem_slug: str, note: str):
        # Add personal notes
        pass
    
    def get_review_due(self) -> List[str]:
        # Spaced repetition logic
        pass
```

## 5. Implementation Timeline

### Phase 1 (COMPLETED): Core Extensions ✅
**Status: Fully Implemented**
- ✅ **Add new fields to LeetcodeData class**
  - Added `hints()`, `companies()`, `data_structures()`, `algorithms()` methods
  - Added `complexity_estimate()`, `acceptance_rate_percentage()`, `topic_tags_names()` methods
  - Added `is_premium()` method for premium status checking
- ✅ **Extend Anki model with additional fields**
  - Added 9 new fields: Hints, Companies, DataStructures, Algorithms, TimeComplexity, SpaceComplexity, TopicTags, PersonalNotes, SolutionApproach
  - Updated field generation logic in `generate_anki_note()`
- ✅ **Update card generation logic**
  - Enhanced card generation with all new field data
  - Integrated with progress tracking database
- ✅ **Basic filtering system**
  - Comprehensive test coverage in `test/test_enhanced_fields.py`

### Phase 2 (COMPLETED): Advanced Filtering ✅
**Status: Fully Implemented**
- ✅ **Implement ProblemFilterEngine**
  - Complete filtering system with `ProblemFilter` dataclass
  - `ProblemFilterEngine` with async filtering logic
  - Support for difficulty, tags, companies, acceptance rate, likes, frequency, premium filters
- ✅ **Add command line filter arguments**
  - All filter arguments added to `generate.py`
  - `create_filter_from_args()` function for CLI integration
- ✅ **Enhanced GraphQL queries**
  - Extended queries to fetch additional metadata
  - Integrated with existing caching system
- ✅ **Filter validation and error handling**
  - Comprehensive validation in `ProblemFilter.__post_init__()`
  - Comprehensive test coverage in `test/test_filters.py` and `test/test_cli_args.py`

### Phase 3 (COMPLETED): Configuration & Progress ✅
**Status: Fully Implemented**
- ✅ **Configuration file system**
  - `Config` dataclass with YAML support
  - Default configuration file at `config/default.yaml`
  - Comprehensive test coverage in `test/test_config.py`
- ✅ **Progress tracking database**
  - `ProgressTracker` class with SQLite backend
  - Support for solved problems, notes, attempt tracking
  - Spaced repetition logic for review scheduling
  - Comprehensive test coverage in `test/test_progress.py`
- ✅ **User preference management**
  - Configuration system supports user preferences
  - Template selection and filter defaults
- ✅ **Enhanced card templates**
  - Multiple templates: basic.html, advanced.html, review.html
  - Enhanced formatting with new fields

### Phase 4 (COMPLETED): Polish & Testing ✅
**Status: Fully Implemented**
- ✅ **Comprehensive testing**
  - **Test Structure Refactored**: Converted `test_phase1.py` to proper pytest modules:
    - `test/test_enhanced_fields.py`: Tests for new LeetcodeData methods
    - `test/test_config.py`: Tests for configuration system
    - `test/test_progress.py`: Tests for progress tracking
    - `test/test_cli_args.py`: Tests for CLI argument parsing
    - `test/test_filters.py`: Tests for filtering system (already existed)
  - All tests follow established patterns with proper fixtures and mocking
  - Over 50 comprehensive test cases covering all new functionality
- ✅ **Documentation updates**
  - Enhanced docstrings for all new methods and classes
  - Comprehensive PLAN.md with implementation details
- ✅ **Performance optimization**
  - Efficient caching system maintained
  - Async operations for database and API calls
  - Optimized filtering logic
- ✅ **CLI improvements**
  - Complete filter argument integration
  - Proper error handling and validation
  - User-friendly help messages

## 6. File Structure Changes

```
leetcode-anki/
├── leetcode_anki/
│   ├── __init__.py
│   ├── config.py          # NEW: Configuration management
│   ├── filters.py         # NEW: Problem filtering system
│   ├── progress.py        # NEW: Progress tracking
│   ├── templates/         # NEW: Card templates
│   │   ├── basic.html
│   │   ├── advanced.html
│   │   └── review.html
│   └── helpers/
│       ├── __init__.py
│       ├── leetcode.py    # EXTENDED: Additional fields
│       └── anki.py        # NEW: Anki-specific helpers
├── config/
│   ├── default.yaml       # NEW: Default configuration
│   └── filters.yaml       # NEW: Filter presets
├── generate.py            # EXTENDED: New CLI options
└── requirements.txt       # UPDATED: New dependencies
```

## 7. Testing Strategy

- Unit tests for each new method in LeetcodeData
- Integration tests for filtering system
- Mock API responses for reliable testing
- Performance tests for large datasets
- User acceptance testing with real Anki usage

This plan provides a comprehensive roadmap for significantly enhancing the leetcode-anki project with rich metadata, flexible filtering, and user progress tracking while maintaining backward compatibility.
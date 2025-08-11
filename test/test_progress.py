"""
Tests for progress tracking functionality
Tests the ProgressTracker class and database operations
"""

import pytest
import tempfile
import os
import sqlite3
from datetime import datetime, date

from leetcode_anki.progress import ProgressTracker


@pytest.fixture
def temp_db():
    """Fixture that creates a temporary database file"""
    fd, temp_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)  # Close the file descriptor
    yield temp_path
    try:
        os.unlink(temp_path)
    except OSError:
        pass  # File might already be deleted


@pytest.fixture
def progress_tracker(temp_db):
    """Fixture that creates a ProgressTracker with temporary database"""
    return ProgressTracker(temp_db)


class TestProgressTracker:
    """Tests for the ProgressTracker class"""

    def test_init_creates_database(self, temp_db):
        """Test that initializing ProgressTracker creates the database tables"""
        tracker = ProgressTracker(temp_db)
        
        # Check that database file exists
        assert os.path.exists(temp_db)
        
        # Check that tables exist
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            
            # Check progress table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='progress'")
            assert cursor.fetchone() is not None
            
            # Check notes table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='notes'")
            assert cursor.fetchone() is not None

    def test_mark_solved_new_problem(self, progress_tracker, temp_db):
        """Test marking a new problem as solved"""
        problem_slug = "two-sum"
        solution_approach = "Hash table approach"
        
        progress_tracker.mark_solved(problem_slug, solution_approach)
        
        # Verify the data was inserted
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM progress WHERE problem_slug = ?", (problem_slug,))
            row = cursor.fetchone()
            
            assert row is not None
            assert row[0] == problem_slug  # problem_slug
            assert row[1] == str(datetime.now().date())  # solved_date
            assert row[2] == solution_approach  # solution_approach
            assert row[3] == str(datetime.now().date())  # last_reviewed
            assert row[4] == 1  # attempt_count

    def test_mark_solved_existing_problem(self, progress_tracker, temp_db):
        """Test marking an existing problem as solved updates attempt count"""
        problem_slug = "two-sum"
        solution_approach1 = "Brute force"
        solution_approach2 = "Hash table approach"
        
        # Mark solved first time
        progress_tracker.mark_solved(problem_slug, solution_approach1)
        
        # Mark solved second time
        progress_tracker.mark_solved(problem_slug, solution_approach2)
        
        # Verify the data was updated
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT solution_approach, attempt_count FROM progress WHERE problem_slug = ?", (problem_slug,))
            row = cursor.fetchone()
            
            assert row is not None
            assert row[0] == solution_approach2  # Updated solution approach
            assert row[1] == 2  # Incremented attempt count

    def test_add_note(self, progress_tracker, temp_db):
        """Test adding a note for a problem"""
        problem_slug = "three-sum"
        note = "Remember to sort the array first"
        
        progress_tracker.add_note(problem_slug, note)
        
        # Verify the note was inserted
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM notes WHERE problem_slug = ?", (problem_slug,))
            row = cursor.fetchone()
            
            assert row is not None
            assert row[0] == problem_slug  # problem_slug
            assert row[1] == note  # note
            assert row[2] is not None  # created_at timestamp

    def test_add_multiple_notes(self, progress_tracker, temp_db):
        """Test adding multiple notes for the same problem"""
        problem_slug = "longest-palindromic-substring"
        note1 = "Try the expand around centers approach"
        note2 = "Can also use Manacher's algorithm for O(n)"
        
        progress_tracker.add_note(problem_slug, note1)
        progress_tracker.add_note(problem_slug, note2)
        
        # Verify both notes were inserted
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT note FROM notes WHERE problem_slug = ? ORDER BY created_at", (problem_slug,))
            rows = cursor.fetchall()
            
            assert len(rows) == 2
            assert rows[0][0] == note1
            assert rows[1][0] == note2

    def test_get_review_due_empty(self, progress_tracker):
        """Test get_review_due with no problems"""
        review_due = progress_tracker.get_review_due()
        assert isinstance(review_due, list)
        assert len(review_due) == 0

    def test_get_review_due_with_old_problems(self, progress_tracker, temp_db):
        """Test get_review_due returns problems that need review"""
        problem_slug = "valid-parentheses"
        solution_approach = "Stack approach"
        
        # Insert a problem with an old last_reviewed date
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            old_date = "2020-01-01"  # Very old date, definitely needs review
            cursor.execute("""
                INSERT INTO progress (problem_slug, solved_date, solution_approach, last_reviewed, attempt_count)
                VALUES (?, ?, ?, ?, ?)
            """, (problem_slug, old_date, solution_approach, old_date, 1))
            conn.commit()
        
        review_due = progress_tracker.get_review_due()
        
        assert isinstance(review_due, list)
        assert problem_slug in review_due

    def test_get_review_due_with_recent_problems(self, progress_tracker, temp_db):
        """Test get_review_due doesn't return recently reviewed problems"""
        problem_slug = "merge-two-sorted-lists"
        solution_approach = "Iterative approach"
        
        # Insert a problem with today's date
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            today = str(datetime.now().date())
            cursor.execute("""
                INSERT INTO progress (problem_slug, solved_date, solution_approach, last_reviewed, attempt_count)
                VALUES (?, ?, ?, ?, ?)
            """, (problem_slug, today, solution_approach, today, 1))
            conn.commit()
        
        review_due = progress_tracker.get_review_due()
        
        assert isinstance(review_due, list)
        assert problem_slug not in review_due

    def test_database_persistence(self, temp_db):
        """Test that data persists across ProgressTracker instances"""
        problem_slug = "reverse-linked-list"
        solution_approach = "Iterative approach"
        note = "Can also be solved recursively"
        
        # Create first tracker and add data
        tracker1 = ProgressTracker(temp_db)
        tracker1.mark_solved(problem_slug, solution_approach)
        tracker1.add_note(problem_slug, note)
        
        # Create second tracker and verify data exists
        tracker2 = ProgressTracker(temp_db)
        
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            
            # Check progress data
            cursor.execute("SELECT problem_slug FROM progress WHERE problem_slug = ?", (problem_slug,))
            assert cursor.fetchone() is not None
            
            # Check notes data
            cursor.execute("SELECT note FROM notes WHERE problem_slug = ?", (problem_slug,))
            row = cursor.fetchone()
            assert row is not None
            assert row[0] == note

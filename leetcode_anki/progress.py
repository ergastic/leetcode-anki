
import sqlite3
from datetime import datetime
from typing import Optional, List

class ProgressTracker:
    def __init__(self, db_path: str = "leetcode_progress.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                problem_slug TEXT PRIMARY KEY,
                solved_date DATE,
                solution_approach TEXT,
                last_reviewed DATE,
                attempt_count INTEGER DEFAULT 0,
                personal_rating INTEGER
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                problem_slug TEXT,
                note TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(problem_slug) REFERENCES progress(problem_slug)
            )
            """)
            conn.commit()

    def mark_solved(self, problem_slug: str, solution_approach: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            today = datetime.now().date()
            cursor.execute("""
            INSERT INTO progress (problem_slug, solved_date, solution_approach, attempt_count, last_reviewed)
            VALUES (?, ?, ?, 1, ?)
            ON CONFLICT(problem_slug) DO UPDATE SET
                solved_date = excluded.solved_date,
                solution_approach = excluded.solution_approach,
                attempt_count = attempt_count + 1,
                last_reviewed = excluded.last_reviewed
            """, (problem_slug, today, solution_approach, today))
            conn.commit()
    
    def add_note(self, problem_slug: str, note: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO notes (problem_slug, note) VALUES (?, ?)", (problem_slug, note))
            conn.commit()
    
    def get_review_due(self) -> List[str]:
        # This is a simplified spaced repetition logic
        # In a real scenario, this would be more complex
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT problem_slug FROM progress WHERE last_reviewed <= date('now', '-7 days')")
            return [row[0] for row in cursor.fetchall()]

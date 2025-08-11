#!/usr/bin/env python3
"""
This script generates an Anki deck with all the leetcode problems currently
known.
"""

import argparse
import asyncio
import logging
import sqlite3
from pathlib import Path
from typing import Any, Awaitable, Callable, Coroutine, List, Optional

# https://github.com/kerrickstaley/genanki
import genanki  # type: ignore
from tqdm import tqdm  # type: ignore

import leetcode_anki.helpers.leetcode
from leetcode_anki.config import Config
from leetcode_anki.filters import create_filter_from_args, ProblemFilterEngine
from leetcode_anki.progress import ProgressTracker


def load_template(name: str) -> Dict[str, str]:
    """
    Load a card template from the templates directory
    """
    template_path = Path(__file__).parent / "leetcode_anki" / "templates"
    with open(template_path / f"{name}.html", "r") as f:
        qfmt = f.read()
    with open(template_path / "review.html", "r") as f:
        afmt = f.read()
    return {"qfmt": qfmt, "afmt": afmt}


LEETCODE_ANKI_MODEL_ID = 4567610856
LEETCODE_ANKI_DECK_ID = 8589798175
OUTPUT_FILE = "leetcode.apkg"
ALLOWED_EXTENSIONS = {".py", ".go"}


logging.getLogger().setLevel(logging.INFO)


def parse_args() -> argparse.Namespace:
    """
    Parse command line arguments for the script
    """
    parser = argparse.ArgumentParser(description="Generate Anki cards for leetcode")
    
    # Existing arguments
    parser.add_argument(
        "--start", type=int, help="Start generation from this problem", default=0
    )
    parser.add_argument(
        "--stop", type=int, help="Stop generation on this problem", default=2**64
    )
    parser.add_argument(
        "--page-size",
        type=int,
        help="Get at most this many problems (decrease if leetcode API times out)",
        default=500,
    )
    parser.add_argument(
        "--list-id",
        type=str,
        help="Get all questions from a specific list id (https://leetcode.com/list?selectedList=<list_id>",
        default="",
    )
    parser.add_argument(
        "--output-file", type=str, help="Output filename", default=OUTPUT_FILE
    )
    parser.add_argument(
        "--config", type=str, help="Path to config file", default="config/default.yaml"
    )
    
    # Filter arguments
    filter_group = parser.add_argument_group('Filter Options', 'Options to filter problems')
    
    filter_group.add_argument(
        "--difficulties", nargs="+", 
        choices=["easy", "medium", "hard"],
        help="Filter by difficulties (e.g. --difficulties easy medium)"
    )
    filter_group.add_argument(
        "--tags-include", nargs="+",
        help="Include only problems with ALL of these tags"
    )
    filter_group.add_argument(
        "--tags-exclude", nargs="+", 
        help="Exclude problems with ANY of these tags"
    )
    filter_group.add_argument(
        "--companies", nargs="+",
        help="Filter by companies (if available)"
    )
    filter_group.add_argument(
        "--acceptance-rate-min", type=float,
        help="Minimum acceptance rate (0-100)"
    )
    filter_group.add_argument(
        "--acceptance-rate-max", type=float,
        help="Maximum acceptance rate (0-100)"
    )
    filter_group.add_argument(
        "--likes-min", type=int,
        help="Minimum likes threshold"
    )
    filter_group.add_argument(
        "--frequency-min", type=float,
        help="Minimum frequency bar value (0-100)"
    )
    filter_group.add_argument(
        "--frequency-max", type=float,
        help="Maximum frequency bar value (0-100)"
    )
    filter_group.add_argument(
        "--premium-only", action="store_true",
        help="Include only premium problems"
    )
    filter_group.add_argument(
        "--exclude-premium", action="store_true", 
        help="Exclude premium problems"
    )

    args = parser.parse_args()
    
    # Validate conflicting arguments
    if args.premium_only and args.exclude_premium:
        parser.error("--premium-only and --exclude-premium cannot be used together")

    return args


class LeetcodeNote(genanki.Note):
    """
    Extended base class for the Anki note, that correctly sets the unique
    identifier of the note.
    """

    @property
    def guid(self) -> str:
        # Hash by leetcode task handle
        return genanki.guid_for(self.fields[0])


async def generate_anki_note(
    leetcode_data: leetcode_anki.helpers.leetcode.LeetcodeData,
    leetcode_model: genanki.Model,
    leetcode_task_handle: str,
    progress_tracker: ProgressTracker,
    db_conn: sqlite3.Connection,
) -> LeetcodeNote:
    """
    Generate a single Anki flashcard with enhanced fields
    """
    # Get complexity information
    complexity_info = await leetcode_data.complexity_estimate(leetcode_task_handle)
    
    # Format lists as comma-separated strings
    hints_list = await leetcode_data.hints(leetcode_task_handle)
    hints_str = "<br>".join([f"• {hint}" for hint in hints_list]) if hints_list else "No hints available"
    
    data_structures_list = await leetcode_data.data_structures(leetcode_task_handle)
    data_structures_str = ", ".join(data_structures_list) if data_structures_list else "Not specified"
    
    algorithms_list = await leetcode_data.algorithms(leetcode_task_handle)
    algorithms_str = ", ".join(algorithms_list) if algorithms_list else "Not specified"
    
    companies_list = await leetcode_data.companies(leetcode_task_handle)
    companies_str = ", ".join(companies_list) if companies_list else "Not available"
    
    topic_tags_list = await leetcode_data.topic_tags_names(leetcode_task_handle)
    topic_tags_str = ", ".join(topic_tags_list) if topic_tags_list else "No tags"

    # Get progress information
    cursor = db_conn.cursor()
    cursor.execute("SELECT solution_approach FROM progress WHERE problem_slug = ?", (leetcode_task_handle,))
    solution_approach_row = cursor.fetchone()
    solution_approach = solution_approach_row[0] if solution_approach_row else ""

    cursor.execute("SELECT note FROM notes WHERE problem_slug = ?", (leetcode_task_handle,))
    notes = [row[0] for row in cursor.fetchall()]
    personal_notes = "<br>".join(notes)

    return LeetcodeNote(
        model=leetcode_model,
        fields=[
            # Original fields
            leetcode_task_handle,
            str(await leetcode_data.problem_id(leetcode_task_handle)),
            str(await leetcode_data.title(leetcode_task_handle)),
            str(await leetcode_data.category(leetcode_task_handle)),
            await leetcode_data.description(leetcode_task_handle),
            await leetcode_data.difficulty(leetcode_task_handle),
            "yes" if await leetcode_data.paid(leetcode_task_handle) else "no",
            str(await leetcode_data.likes(leetcode_task_handle)),
            str(await leetcode_data.dislikes(leetcode_task_handle)),
            str(await leetcode_data.submissions_total(leetcode_task_handle)),
            str(await leetcode_data.submissions_accepted(leetcode_task_handle)),
            str(await leetcode_data.acceptance_rate_percentage(leetcode_task_handle)),
            str(await leetcode_data.freq_bar(leetcode_task_handle)),
            
            # New fields
            hints_str,
            companies_str,
            data_structures_str,
            algorithms_str,
            complexity_info["time"],
            complexity_info["space"],
            topic_tags_str,
            personal_notes,
            solution_approach,
        ],
        tags=await leetcode_data.tags(leetcode_task_handle),
        sort_field=str(await leetcode_data.freq_bar(leetcode_task_handle)).zfill(3),
    )


async def generate(
    start: int, stop: int, page_size: int, list_id: str, output_file: str, filters: Optional[Any] = None, config: Optional[Config] = None
) -> None:
    """
    Generate an Anki deck with optional filtering
    """
    template_name = "advanced"  # Default template
    if config and config.card_template:
        template_name = config.card_template

    try:
        template = load_template(template_name)
    except FileNotFoundError:
        logging.warning(f"Template '{template_name}' not found. Using default 'advanced' template.")
        template = load_template("advanced")

    leetcode_model = genanki.Model(
        LEETCODE_ANKI_MODEL_ID,
        "Leetcode model enhanced",
        fields=[
            # Original fields
            {"name": "Slug"},
            {"name": "Id"},
            {"name": "Title"},
            {"name": "Topic"},
            {"name": "Content"},
            {"name": "Difficulty"},
            {"name": "Paid"},
            {"name": "Likes"},
            {"name": "Dislikes"},
            {"name": "SubmissionsTotal"},
            {"name": "SubmissionsAccepted"},
            {"name": "AcceptanceRate"},
            {"name": "Frequency"},
            
            # New fields
            {"name": "Hints"},
            {"name": "Companies"},
            {"name": "DataStructures"},
            {"name": "Algorithms"},
            {"name": "TimeComplexity"},
            {"name": "SpaceComplexity"},
            {"name": "TopicTags"},
            {"name": "PersonalNotes"},
            {"name": "SolutionApproach"},
        ],
        templates=[
            {
                "name": f"Leetcode {template_name.title()}",
                "qfmt": template["qfmt"],
                "afmt": template["afmt"],
            }
        ],
    )
    leetcode_deck = genanki.Deck(LEETCODE_ANKI_DECK_ID, Path(output_file).stem)

    leetcode_data = leetcode_anki.helpers.leetcode.LeetcodeData(
        start, stop, page_size, list_id
    )

    progress_tracker = ProgressTracker()
    db_conn = sqlite3.connect(progress_tracker.db_path)

    # Get all problem handles
    all_task_handles = await leetcode_data.all_problems_handles()
    
    # Apply filters if provided
    if filters:
        filter_engine = ProblemFilterEngine(leetcode_data)
        filtered_handles = await filter_engine.apply_filters(all_task_handles, filters)
        task_handles = filtered_handles
        logging.info(f"Applied filters: {len(filtered_handles)}/{len(all_task_handles)} problems selected")
    else:
        task_handles = all_task_handles
        logging.info(f"No filters applied: processing all {len(task_handles)} problems")

    logging.info("Generating flashcards")
    note_generators: List[Awaitable[LeetcodeNote]] = []
    for leetcode_task_handle in task_handles:
        note_generators.append(
            generate_anki_note(leetcode_data, leetcode_model, leetcode_task_handle, progress_tracker, db_conn)
        )

    notes = await asyncio.gather(*note_generators)

    for leetcode_note in tqdm(notes, unit="flashcard"):
        leetcode_deck.add_note(leetcode_note)

    db_conn.close()

    logging.info(f"Generated {len(notes)} flashcards")
    genanki.Package(leetcode_deck).write_to_file(output_file)
    logging.info(f"Anki deck saved to {output_file}")


async def main() -> None:
    """
    The main script logic with filtering support
    """
    args = parse_args()

    # Load config
    config = Config.from_file(args.config) if Path(args.config).exists() else None
    if config:
        logging.info(f"Loaded config from {args.config}")
        # You can now use config.default_filters, etc.

    # Create filters from command line arguments
    filters = create_filter_from_args(args)
    if filters:
        logging.info("Filters created from command line arguments")
    
    await generate(
        start=args.start,
        stop=args.stop,
        page_size=args.page_size,
        list_id=args.list_id,
        output_file=args.output_file,
        filters=filters,
        config=config,
    )


if __name__ == "__main__":
    loop: asyncio.events.AbstractEventLoop = asyncio.get_event_loop()
    loop.run_until_complete(main())

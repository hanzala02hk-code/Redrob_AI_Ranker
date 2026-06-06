#!/usr/bin/env python3
"""
rank.py — Main CLI entry point for the Redrob candidate ranking pipeline.

Usage:
    python rank.py --candidates ./candidates.jsonl --out ./submission.csv
    python rank.py --candidates ./candidates.jsonl.gz --out ./submission.csv

Pipeline:
    1. Load candidates from .jsonl or .jsonl.gz
    2. Score all candidates (7 scoring dimensions + honeypot filter)
    3. Select top 100
    4. Generate reasoning for each
    5. Write submission CSV
    6. Validate output with the official validator
"""

import argparse
import csv
import gzip
import logging
import sys
import time
from pathlib import Path

# Fast JSON parsing
try:
    import orjson

    def parse_json(line: bytes) -> dict:
        return orjson.loads(line)
except ImportError:
    import json

    def parse_json(line) -> dict:
        if isinstance(line, bytes):
            line = line.decode("utf-8")
        return json.loads(line)

from src.composite_ranker import rank_candidates
from src.reasoning_generator import generate_all_reasoning

# ---------------------------------------------------------------------------
# Set up logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-5s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("rank")


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_candidates(path: str) -> list[dict]:
    """
    Load candidates from a .jsonl or .jsonl.gz file.

    Args:
        path: Path to the candidates file

    Returns:
        List of candidate dicts
    """
    filepath = Path(path)
    if not filepath.exists():
        logger.error("Candidates file not found: %s", path)
        sys.exit(1)

    candidates = []
    t_start = time.perf_counter()

    # Determine if gzipped
    is_gzipped = filepath.name.endswith(".gz")
    is_json_array = filepath.suffix.lower() == ".json" and not is_gzipped

    logger.info("Loading candidates from %s%s...", filepath.name,
                " (gzipped)" if is_gzipped else (" (JSON array)" if is_json_array else ""))

    if is_json_array:
        # Handle JSON array format (e.g., sample_candidates.json)
        import json as json_stdlib
        with open(filepath, "r", encoding="utf-8") as f:
            data = json_stdlib.load(f)
        if isinstance(data, list):
            candidates = data
        elif isinstance(data, dict):
            candidates = [data]
        else:
            logger.error("Unexpected JSON format: %s", type(data))
            sys.exit(1)
        elapsed = time.perf_counter() - t_start
        logger.info("Loaded %d candidates from JSON array in %.1fs", len(candidates), elapsed)
    else:
        # Handle JSONL / JSONL.gz format
        opener = gzip.open if is_gzipped else open
        mode = "rb"  # Always read bytes for orjson

        with opener(filepath, mode) as f:
            line_num = 0
            errors = 0
            for raw_line in f:
                line_num += 1
                raw_line = raw_line.strip()
                if not raw_line:
                    continue
                try:
                    candidate = parse_json(raw_line)
                    candidates.append(candidate)
                except Exception as e:
                    errors += 1
                    if errors <= 5:
                        logger.warning("Parse error at line %d: %s", line_num, e)

                # Progress every 25K lines
                if line_num % 25000 == 0:
                    elapsed = time.perf_counter() - t_start
                    logger.info("  Read %d lines (%.1fs)...", line_num, elapsed)

        elapsed = time.perf_counter() - t_start
        logger.info(
            "Loaded %d candidates from %d lines in %.1fs (%d parse errors)",
            len(candidates), line_num, elapsed, errors,
        )

    if not candidates:
        logger.error("No candidates loaded! Check the file format.")
        sys.exit(1)

    return candidates


# ---------------------------------------------------------------------------
# CSV output
# ---------------------------------------------------------------------------

def write_submission_csv(ranked: list[dict], out_path: str) -> None:
    """
    Write the submission CSV with columns: candidate_id, rank, score, reasoning

    Args:
        ranked: List of ranked candidate dicts with reasoning
        out_path: Output CSV path
    """
    filepath = Path(out_path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])

        for entry in ranked:
            writer.writerow([
                entry["candidate_id"],
                entry["rank"],
                f"{entry['composite_score']:.6f}",
                entry["reasoning"],
            ])

    logger.info("Wrote submission CSV to %s (%d rows)", filepath, len(ranked))


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_output(csv_path: str) -> bool:
    """
    Run the official submission validator on our output.

    Returns:
        True if valid, False otherwise
    """
    try:
        from validate_submission import validate_submission
        errors = validate_submission(csv_path)
        if errors:
            logger.error("Validation FAILED (%d issues):", len(errors))
            for e in errors:
                logger.error("  - %s", e)
            return False
        else:
            logger.info("Validation PASSED — submission is valid.")
            return True
    except ImportError:
        logger.warning("validate_submission.py not found — skipping validation.")
        return True
    except Exception as e:
        logger.error("Validation error: %s", e)
        return False


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Redrob Candidate Ranking Pipeline — Score and rank candidates for Senior AI Engineer role",
    )
    parser.add_argument(
        "--candidates",
        required=True,
        help="Path to candidates file (.jsonl or .jsonl.gz)",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Output CSV path for submission",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=100,
        help="Number of top candidates to include (default: 100)",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip output validation",
    )
    args = parser.parse_args()

    # Banner
    logger.info("=" * 60)
    logger.info("Redrob Candidate Ranking Pipeline")
    logger.info("=" * 60)
    logger.info("Candidates: %s", args.candidates)
    logger.info("Output:     %s", args.out)
    logger.info("Top-N:      %d", args.top_n)

    pipeline_start = time.perf_counter()

    # -----------------------------------------------------------------------
    # Step 1: Load candidates
    # -----------------------------------------------------------------------
    logger.info("-" * 40)
    logger.info("STEP 1: Loading candidates")
    logger.info("-" * 40)
    t0 = time.perf_counter()
    candidates = load_candidates(args.candidates)
    t_load = time.perf_counter() - t0
    logger.info("Step 1 complete: %d candidates loaded in %.1fs", len(candidates), t_load)

    # -----------------------------------------------------------------------
    # Step 2: Score and rank candidates
    # -----------------------------------------------------------------------
    logger.info("-" * 40)
    logger.info("STEP 2: Scoring and ranking candidates")
    logger.info("-" * 40)
    t0 = time.perf_counter()
    ranked = rank_candidates(candidates, top_n=args.top_n)
    t_rank = time.perf_counter() - t0
    logger.info("Step 2 complete: top %d selected in %.1fs", len(ranked), t_rank)

    # -----------------------------------------------------------------------
    # Step 3: Generate reasoning
    # -----------------------------------------------------------------------
    logger.info("-" * 40)
    logger.info("STEP 3: Generating reasoning")
    logger.info("-" * 40)
    t0 = time.perf_counter()
    ranked = generate_all_reasoning(ranked)
    t_reason = time.perf_counter() - t0
    logger.info("Step 3 complete: reasoning generated in %.1fs", t_reason)

    # -----------------------------------------------------------------------
    # Step 4: Write CSV
    # -----------------------------------------------------------------------
    logger.info("-" * 40)
    logger.info("STEP 4: Writing submission CSV")
    logger.info("-" * 40)
    t0 = time.perf_counter()
    write_submission_csv(ranked, args.out)
    t_write = time.perf_counter() - t0
    logger.info("Step 4 complete: CSV written in %.2fs", t_write)

    # -----------------------------------------------------------------------
    # Step 5: Validate
    # -----------------------------------------------------------------------
    if not args.skip_validation:
        logger.info("-" * 40)
        logger.info("STEP 5: Validating submission")
        logger.info("-" * 40)
        is_valid = validate_output(args.out)
    else:
        logger.info("Validation skipped (--skip-validation flag)")
        is_valid = True

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------
    total_time = time.perf_counter() - pipeline_start
    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETE")
    logger.info("=" * 60)
    logger.info("  Load:      %.1fs", t_load)
    logger.info("  Score:     %.1fs", t_rank)
    logger.info("  Reasoning: %.1fs", t_reason)
    logger.info("  Write:     %.2fs", t_write)
    logger.info("  TOTAL:     %.1fs", total_time)
    logger.info("  Output:    %s", args.out)
    logger.info("  Valid:     %s", "YES" if is_valid else "NO")

    if ranked:
        logger.info("  Rank 1:    %s (score %.4f)", ranked[0]["candidate_id"], ranked[0]["composite_score"])
        logger.info("  Rank %d:  %s (score %.4f)", len(ranked), ranked[-1]["candidate_id"], ranked[-1]["composite_score"])

    logger.info("=" * 60)

    if not is_valid:
        sys.exit(1)


if __name__ == "__main__":
    main()

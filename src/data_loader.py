"""
data_loader.py — Load candidates.jsonl (or .jsonl.gz) efficiently.

Streams candidates one-at-a-time for memory efficiency and supports
both plain JSONL and gzip-compressed JSONL files.
"""

import gzip
import json
import os
from typing import Any, Dict, Generator, List, Optional


def _open_file(filepath: str):
    """Open a file, auto-detecting gzip compression."""
    if filepath.endswith(".gz"):
        return gzip.open(filepath, "rt", encoding="utf-8")
    return open(filepath, "r", encoding="utf-8")


def stream_candidates(filepath: str) -> Generator[Dict[str, Any], None, None]:
    """
    Yield candidate dicts one at a time from a JSONL or JSONL.gz file.

    This is the preferred loading method for large files (100K+ candidates)
    as it avoids loading everything into memory at once.

    Args:
        filepath: Path to the .jsonl or .jsonl.gz file.

    Yields:
        dict: A single candidate record.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Candidate file not found: {filepath}")

    with _open_file(filepath) as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                candidate = json.loads(line)
                yield candidate
            except json.JSONDecodeError as e:
                print(f"WARNING: Skipping malformed JSON at line {line_num}: {e}")
                continue


def load_all_candidates(filepath: str) -> List[Dict[str, Any]]:
    """
    Load all candidates into a list.

    Use this only when the full dataset fits in memory (<16GB for 100K candidates).

    Args:
        filepath: Path to the .jsonl or .jsonl.gz file.

    Returns:
        List of candidate dicts.
    """
    return list(stream_candidates(filepath))


def load_candidates_batched(
    filepath: str, batch_size: int = 5000
) -> Generator[List[Dict[str, Any]], None, None]:
    """
    Yield batches of candidates for parallel/batch processing.

    Args:
        filepath: Path to the .jsonl or .jsonl.gz file.
        batch_size: Number of candidates per batch.

    Yields:
        List of candidate dicts (each list has at most batch_size items).
    """
    batch: List[Dict[str, Any]] = []
    for candidate in stream_candidates(filepath):
        batch.append(candidate)
        if len(batch) >= batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def get_candidate_count(filepath: str) -> int:
    """
    Count total candidates without loading all into memory.

    Args:
        filepath: Path to the .jsonl or .jsonl.gz file.

    Returns:
        Integer count of valid candidate records.
    """
    count = 0
    with _open_file(filepath) as f:
        for line in f:
            if line.strip():
                count += 1
    return count


def safe_get(data: Optional[Dict], *keys, default=None):
    """
    Safely traverse nested dicts, returning default on any missing key or None.

    Example:
        safe_get(candidate, "profile", "location") -> "Noida" or default

    Args:
        data: The root dict (or None).
        *keys: Sequence of keys to traverse.
        default: Value to return if any key is missing or data is None.

    Returns:
        The value at the nested key path, or default.
    """
    current = data
    for key in keys:
        if current is None or not isinstance(current, dict):
            return default
        current = current.get(key, default)
    return current


def safe_get_list(data: Optional[Dict], key: str, default=None) -> list:
    """
    Safely get a list field from a dict, returning empty list if missing/None.

    Args:
        data: The dict to read from.
        key: Key name.
        default: Default value (defaults to empty list).

    Returns:
        The list, or an empty list.
    """
    if default is None:
        default = []
    if data is None or not isinstance(data, dict):
        return default
    val = data.get(key, default)
    if val is None or not isinstance(val, list):
        return default
    return val


def safe_float(value, default: float = 0.0) -> float:
    """
    Convert a value to float safely; treat None and -1 sentinel as default.

    Args:
        value: The value to convert.
        default: Default float to return on failure or sentinel.

    Returns:
        Float value.
    """
    if value is None:
        return default
    try:
        f = float(value)
        if f < 0:  # -1 sentinel or other negative sentinels
            return default
        return f
    except (ValueError, TypeError):
        return default


def safe_int(value, default: int = 0) -> int:
    """
    Convert a value to int safely; treat None and -1 sentinel as default.

    Args:
        value: The value to convert.
        default: Default int to return on failure or sentinel.

    Returns:
        Integer value.
    """
    if value is None:
        return default
    try:
        i = int(value)
        if i < 0:  # -1 sentinel
            return default
        return i
    except (ValueError, TypeError):
        return default

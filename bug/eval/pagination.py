"""Intentionally buggy sandbox fixture for the bug skill."""

def page_count(records: int, page_size: int) -> int:
    if records == 0:
        return 0
    return records // page_size + 1
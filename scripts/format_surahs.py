#!/usr/bin/env python3
"""Remove decimal digits and break lines before closing parentheses in surah files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SURAH_DIR = ROOT / "surahs"
EXPECTED_NAMES = {f"{number:03}.tex" for number in range(1, 115)}


def format_text(text: str) -> tuple[str, int, int]:
    """Return formatted text and counts of removed digits and inserted line breaks."""
    digit_count = sum(char.isdecimal() for char in text)
    without_digits = "".join(char for char in text if not char.isdecimal())
    newline = "\r\n" if "\r\n" in text else "\n"

    output: list[str] = []
    line_break_count = 0
    for char in without_digits:
        if char == "(" and (not output or output[-1] != "\n"):
            output.append(newline)
            line_break_count += 1
        output.append(char)
    return "".join(output), digit_count, line_break_count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="write changes to the surah files (default: preview only)",
    )
    args = parser.parse_args()

    paths = sorted(SURAH_DIR.glob("*.tex"))
    if {path.name for path in paths} != EXPECTED_NAMES:
        raise ValueError("Expected exactly surahs/001.tex through surahs/114.tex")

    changes = 0
    for path in paths:
        original = path.read_bytes().decode("utf-8")
        formatted, digits_removed, line_breaks_added = format_text(original)
        if formatted == original:
            continue
        changes += 1
        if args.write:
            path.write_bytes(formatted.encode("utf-8"))
        print(
            f"{path.relative_to(ROOT)}: removed {digits_removed} digits, "
            f"added {line_breaks_added} line breaks"
        )

    mode = "Updated" if args.write else "Would update"
    print(f"{mode} {changes} surah files.")
    if not args.write and changes:
        print("Run with --write to apply these changes.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)

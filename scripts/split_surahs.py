#!/usr/bin/env python3
"""Split al-Koran.txt into UTF-8 LaTeX files, preserving source text."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "al-Koran.txt"
HEADING = re.compile(r"^[ \t]*(\d{1,3})\.[ \t]+")
ENDING = "תם."
LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "#": r"\#",
    "$": r"\$",
    "%": r"\%",
    "&": r"\&",
    "_": r"\_",
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
}
LATEX_UNESCAPE = {
    r"\textbackslash{}": "\\",
    r"\textasciicircum{}": "^",
    r"\textasciitilde{}": "~",
    **{f"\\{char}": char for char in "#$%&_{}"},
}
UNESCAPE_PATTERN = re.compile(
    "|".join(re.escape(token) for token in sorted(LATEX_UNESCAPE, key=len, reverse=True))
)


def escape_latex(text: str) -> str:
    return "".join(LATEX_ESCAPES.get(char, char) for char in text)


def unescape_latex(text: str) -> str:
    return UNESCAPE_PATTERN.sub(lambda match: LATEX_UNESCAPE[match.group()], text)


def wrap_rtl(text: str) -> str:
    return "\\begin{RTL}\n\\obeylines\n" + escape_latex(text) + "\\end{RTL}\n"


def expected_files(source: str) -> dict[Path, str]:
    lines = source.splitlines(keepends=True)
    headings: list[tuple[int, int]] = []
    for index, line in enumerate(lines):
        match = HEADING.match(line.rstrip("\r\n"))
        if match:
            headings.append((index, int(match.group(1))))

    numbers = [number for _, number in headings]
    if numbers != list(range(1, 115)):
        raise ValueError(f"Expected surah headings 1..114 in order; found {numbers}")
    ending_lines = [
        index for index, line in enumerate(lines) if line.rstrip("\r\n").strip() == ENDING
    ]
    if len(ending_lines) != 1 or ending_lines[0] <= headings[-1][0]:
        raise ValueError(f"Expected one book ending ({ENDING!r}) after surah 114")

    frontmatter = "".join(lines[: headings[0][0]])
    closing = "".join(lines[ending_lines[0] :])
    result = {
        ROOT / "frontmatter.tex": wrap_rtl(frontmatter),
        ROOT / "closing.tex": wrap_rtl(closing),
    }
    source_sections = [frontmatter]
    for current, (start, number) in enumerate(headings):
        end = (
            headings[current + 1][0]
            if current + 1 < len(headings)
            else ending_lines[0]
        )
        section = "".join(lines[start:end])
        source_sections.append(section)
        result[ROOT / "surahs" / f"{number:03}.tex"] = wrap_rtl(section)
    source_sections.append(closing)
    if "".join(source_sections) != source:
        raise ValueError("Source sections do not preserve the complete original text")
    return result


def verify(source: str, files: dict[Path, str]) -> None:
    if unescape_latex(escape_latex(source)) != source:
        raise ValueError("LaTeX escaping does not round-trip the source text")

    generated_surahs = sorted((ROOT / "surahs").glob("*.tex"))
    expected_surahs = {path for path in files if path.parent == ROOT / "surahs"}
    if set(generated_surahs) != expected_surahs:
        raise ValueError("surahs/ must contain exactly the 114 numbered source files")

    heading_locations: dict[int, list[Path]] = {}
    for path, expected in files.items():
        if not path.is_file():
            raise ValueError(f"Missing generated file: {path.relative_to(ROOT)}")
        actual = path.read_bytes().decode("utf-8")
        if actual != expected:
            raise ValueError(f"Generated content differs from source: {path.relative_to(ROOT)}")
        for line in actual.splitlines():
            match = HEADING.match(line)
            if match:
                heading_locations.setdefault(int(match.group(1)), []).append(path)

    expected_locations = {
        number: [ROOT / "surahs" / f"{number:03}.tex"] for number in range(1, 115)
    }
    if heading_locations != expected_locations:
        raise ValueError("Each numbered surah heading must occur in exactly its own file")

    main_tex = (ROOT / "main.tex").read_text(encoding="utf-8")
    included_surahs = [
        int(number)
        for number in re.findall(r"^\\input\{surahs/(\d{3})\}$", main_tex, re.MULTILINE)
    ]
    if included_surahs != list(range(1, 115)):
        raise ValueError("main.tex must include surahs 001 through 114 exactly once and in order")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the generated files without writing them",
    )
    args = parser.parse_args()

    source = SOURCE.read_bytes().decode("utf-8").replace("\r\n", "\n")
    files = expected_files(source)
    if args.check:
        verify(source, files)
        print(
            "Verified 114 surah headings; all source text is preserved across "
            f"{len(files)} generated text files ({len(source)} Unicode characters)."
        )
        return 0

    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    verify(source, files)
    print(f"Generated and verified {len(files) - 2} surah files plus frontmatter and closing.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)

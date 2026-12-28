# al-Koran
ספר הקוראן על פי השליח מוחמד

## Building the LaTeX edition

The original `al-Koran.txt` remains unchanged. `scripts/split_surahs.py`
generates `frontmatter.tex`, `closing.tex`, and one numbered file per surah in
`surahs/`; rerun it after intentionally changing the source text. The generated
files preserve the source text, escaping LaTeX control characters where needed.

Compile `main.tex` with LuaLaTeX or XeLaTeX. The document uses `polyglossia` for
Hebrew right-to-left typesetting, preferring FreeSerif and falling back to Times
New Roman when FreeSerif is unavailable. To regenerate and verify the split, run:

```sh
python3 scripts/split_surahs.py
python3 scripts/split_surahs.py --check
```

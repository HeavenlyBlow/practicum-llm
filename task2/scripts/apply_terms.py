#!/usr/bin/env python3

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TERMS_FILE = ROOT / "terms_map.json"
RAW_DIR = ROOT / "data" / "raw"
KB_DIR = ROOT / "knowledge_base"

FORBIDDEN_PATTERNS = [
    r"\bStar Wars\b",
    r"\bDarth Vader\b",
    r"\bLuke Skywalker\b",
    r"\bJedi\b",
    r"\bSith\b",
    r"\bTatooine\b",
    r"\bDeath Star\b",
    r"\bLightsaber\b",
    r"\bThe Force\b",
    r"\bMillennium Falcon\b",
    r"\bGalactic Empire\b",
    r"\bAnakin\b",
    r"\bYoda\b",
    r"\bPalpatine\b",
]


def load_replacements() -> list[tuple[str, str]]:
    data = json.loads(TERMS_FILE.read_text(encoding="utf-8"))
    pairs = list(data["replacements"].items())
    pairs.sort(key=lambda x: len(x[0]), reverse=True)
    return pairs


def apply_replacements(text: str, pairs: list[tuple[str, str]]) -> str:
    for old, new in pairs:
        pattern = re.compile(re.escape(old), re.IGNORECASE)
        text = pattern.sub(new, text)
    return text


def title_from_slug(slug: str) -> str:
    return slug.replace("_", " ").title()


def main() -> None:
    pairs = load_replacements()
    KB_DIR.mkdir(parents=True, exist_ok=True)

    raw_files = sorted(RAW_DIR.glob("*.txt"))
    if not raw_files:
        raise SystemExit(f"No raw files in {RAW_DIR}. Run fetch_wiki.py first.")

    leaks: list[str] = []
    for raw_path in raw_files:
        raw = raw_path.read_text(encoding="utf-8")
        transformed = apply_replacements(raw, pairs)
        entity_title = apply_replacements(title_from_slug(raw_path.stem), pairs)
        md = f"# {entity_title}\n\n{transformed}\n"
        out = KB_DIR / f"{raw_path.stem}.md"
        out.write_text(md, encoding="utf-8")

        for pat in FORBIDDEN_PATTERNS:
            if re.search(pat, transformed, re.IGNORECASE):
                leaks.append(f"{out.name}: {pat}")

    count = len(list(KB_DIR.glob("*.md")))
    print(f"Written {count} files to {KB_DIR}")
    if leaks:
        print("WARNING — possible original-universe leaks:")
        for item in leaks[:30]:
            print(" ", item)
        if len(leaks) > 30:
            print(f"  ... and {len(leaks) - 30} more")
    else:
        print("Leak check: OK")


if __name__ == "__main__":
    main()

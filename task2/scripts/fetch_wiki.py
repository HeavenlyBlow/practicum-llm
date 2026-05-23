#!/usr/bin/env python3

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = ROOT / "data" / "source_pages.json"
RAW_DIR = ROOT / "data" / "raw"


def slugify(title: str) -> str:
    s = title.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"[-\s]+", "_", s)
    return s[:80]


def resolve_title(session: requests.Session, wiki_base: str, title: str) -> str:
    url = f"{wiki_base.rstrip('/')}/api.php"
    params = {
        "action": "query",
        "titles": title,
        "redirects": 1,
        "format": "json",
        "formatversion": "2",
    }
    resp = session.get(url, params=params, timeout=60)
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", [])
    if not pages:
        return title
    return pages[0].get("title", title)


def fetch_plain_text(session: requests.Session, wiki_base: str, title: str) -> str:
    resolved = resolve_title(session, wiki_base, title)
    url = f"{wiki_base.rstrip('/')}/api.php"
    params = {
        "action": "parse",
        "page": resolved,
        "prop": "text",
        "format": "json",
        "formatversion": "2",
        "redirects": 1,
    }
    resp = session.get(url, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"{title}: {data['error']}")

    html = data["parse"]["text"]
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup.select(
        "table, .navbox, .toc, .mw-editsection, script, style, sup.reference"
    ):
        tag.decompose()

    text = soup.get_text(separator="\n")
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not ln.lower().startswith("redirect to:")]
    text = "\n\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(
        r"This is a redirect from.*",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    ).strip()
    return text.strip()


def main() -> None:
    config = json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
    wiki_base = config["wiki_base"]
    pages: list[str] = config["pages"]

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "QuantumForge-RAG-Practice/1.0 (educational)"

    ok, failed = 0, []
    for i, title in enumerate(pages, 1):
        out = RAW_DIR / f"{slugify(title)}.txt"
        if out.exists() and out.stat().st_size > 200:
            ok += 1
            continue
        try:
            text = fetch_plain_text(session, wiki_base, title)
            if len(text) < 150:
                failed.append((title, "too short"))
                continue
            out.write_text(text, encoding="utf-8")
            ok += 1
            print(f"[{i}/{len(pages)}] OK: {title} ({len(text)} chars)")
        except Exception as exc:  # noqa: BLE001
            failed.append((title, str(exc)))
            print(f"[{i}/{len(pages)}] FAIL: {title} — {exc}")
        time.sleep(0.6)

    print(f"\nDone: {ok}/{len(pages)} saved to {RAW_DIR}")
    if failed:
        print("Failed:", failed)


if __name__ == "__main__":
    main()

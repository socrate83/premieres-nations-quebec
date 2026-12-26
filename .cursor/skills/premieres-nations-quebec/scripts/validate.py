#!/usr/bin/env python3
"""Validate the premieres-nations-quebec skill and the repo files it cites."""

from __future__ import annotations

import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[2]
SKILL_MD = SKILL_ROOT / "SKILL.md"

REQUIRED_REPO_FILES = [
    "AGENTS.md",
    "README.md",
    "blog-serie-articles.json",
    "article63.html",
    "76-les-outils-de-chasse.html",
    "81-les-habits-des-premieres-nations.html",
    "Inuits.jsx",
    "Home.jsx",
    "locales/nations.json",
    "locales/nations-bodies/inuit.json",
    "locales/nations-bodies/innus.json",
    "INFO/carnets-pierre/portrait-pierre-le-fouineur.txt",
    ".github/workflows/pages.yml",
    "videos-catalog.json",
    "podcasts/catalog.json",
]

REQUIRED_SKILL_FILES = [
    "SKILL.md",
    "references/nations.md",
    "references/site-et-github.md",
    "references/redaction-articles.md",
    "references/base-mediateque.md",
    "scripts/validate.py",
    "scripts/rebuild-base.py",
    "scripts/chercher.py",
    "data/mediateque.sqlite",
    "data/index.json",
    "data/articles.json",
    "data/photos.json",
    "data/videos.json",
    "data/audio.json",
]


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        fail("SKILL.md must start with YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        fail("SKILL.md frontmatter is not closed")
    block = text[4:end]
    data: dict[str, str] = {}
    current_key = None
    folded: list[str] = []
    for raw_line in block.splitlines():
        if current_key and (raw_line.startswith("  ") or raw_line.startswith("\t")):
            folded.append(raw_line.strip())
            continue
        if current_key:
            data[current_key] = " ".join(folded).strip()
            current_key = None
            folded = []
        if ":" not in raw_line:
            continue
        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value in {">", ">-", "|", "|-"}:
            current_key = key
            folded = []
        else:
            data[key] = value.strip("\"'")
    if current_key:
        data[current_key] = " ".join(folded).strip()
    return data


def main() -> None:
    errors: list[str] = []

    for rel in REQUIRED_SKILL_FILES:
        path = SKILL_ROOT / rel
        if not path.is_file():
            errors.append(f"missing skill file: {rel}")

    text = SKILL_MD.read_text(encoding="utf-8")
    meta = parse_frontmatter(text)
    name = meta.get("name", "")
    description = meta.get("description", "")

    if name != SKILL_ROOT.name:
        errors.append(f"name '{name}' must match folder '{SKILL_ROOT.name}'")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name or ""):
        errors.append(f"invalid skill name: {name!r}")
    if not description:
        errors.append("description is required")
    if len(description) > 1024:
        errors.append(f"description is {len(description)} chars (max 1024)")

    body = text.split("\n---\n", 2)[-1]
    if len(body.splitlines()) > 500:
        errors.append("SKILL.md body exceeds 500 lines")

    for rel in REQUIRED_REPO_FILES:
        if not (REPO_ROOT / rel).is_file():
            errors.append(f"missing repo file cited by the skill: {rel}")

    catalog = (REPO_ROOT / "blog-serie-articles.json").read_text(encoding="utf-8")
    if "article63.html" not in catalog:
        errors.append("catalog does not mention article63.html")

    article63 = (REPO_ROOT / "article63.html").read_text(encoding="utf-8")
    for nation in ("Abénaquis", "Algonquins", "Atikamekw", "Cris", "Hurons-Wendat", "Innus", "Inuit", "Malécites", "Micmacs", "Mohawks", "Naskapis"):
        if nation not in article63:
            errors.append(f"article63.html missing nation name: {nation}")

    db_path = SKILL_ROOT / "data" / "mediateque.sqlite"
    if db_path.is_file():
        import sqlite3

        con = sqlite3.connect(db_path)
        try:
            counts = {
                "articles": con.execute("SELECT COUNT(*) FROM articles").fetchone()[0],
                "photos": con.execute("SELECT COUNT(*) FROM photos").fetchone()[0],
                "videos": con.execute("SELECT COUNT(*) FROM videos").fetchone()[0],
                "audio": con.execute("SELECT COUNT(*) FROM audio").fetchone()[0],
            }
        except sqlite3.Error as exc:
            errors.append(f"mediateque.sqlite unreadable: {exc}")
            counts = {}
        finally:
            con.close()
        if counts:
            if counts["articles"] < 80:
                errors.append(f"too few articles in database: {counts['articles']}")
            if counts["photos"] < 30:
                errors.append(f"too few photos in database: {counts['photos']}")
            if counts["videos"] < 1:
                errors.append("no videos in database")
            if counts["audio"] < 1:
                errors.append("no audio entries in database")
            article76 = None
            con = sqlite3.connect(db_path)
            try:
                article76 = con.execute(
                    "SELECT file FROM articles WHERE numero = '76'"
                ).fetchone()
            finally:
                con.close()
            if not article76:
                errors.append("article #76 missing from database")

    if errors:
        for item in errors:
            print(f"FAIL: {item}")
        raise SystemExit(1)

    print("OK: skill premieres-nations-quebec")
    print(f"name={name}")
    print(f"description_chars={len(description)}")
    print(f"skill_md_lines={len(text.splitlines())}")
    print(f"repo={REPO_ROOT}")


if __name__ == "__main__":
    main()

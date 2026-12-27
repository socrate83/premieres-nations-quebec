#!/usr/bin/env python3
"""Search the skill media database: articles, photos, videos, audio."""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = SKILL_ROOT / "data" / "mediateque.sqlite"
REBUILD = SKILL_ROOT / "scripts" / "rebuild-base.py"

TABLES = {
    "article": "articles",
    "articles": "articles",
    "photo": "photos",
    "photos": "photos",
    "video": "videos",
    "videos": "videos",
    "audio": "audio",
}


def ensure_db() -> None:
    if DB_PATH.is_file():
        return
    subprocess.check_call([sys.executable, str(REBUILD)])


def connect() -> sqlite3.Connection:
    ensure_db()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def like_query(con: sqlite3.Connection, table: str, words: list[str], limit: int) -> list[sqlite3.Row]:
    clauses = []
    params: list[str] = []
    for word in words:
        clauses.append("search_text LIKE ?")
        params.append(f"%{word}%")
    sql = f"SELECT * FROM {table}"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " LIMIT ?"
    params.append(str(limit))
    return list(con.execute(sql, params))


def search_table(con: sqlite3.Connection, kind: str, words: list[str], limit: int) -> list[dict]:
    table = TABLES[kind]
    rows: list[sqlite3.Row] = []
    fts_on = con.execute("SELECT value FROM meta WHERE key='fts'").fetchone()
    kind_key = {
        "articles": "article",
        "article": "article",
        "photos": "photo",
        "photo": "photo",
        "videos": "video",
        "video": "video",
        "audio": "audio",
    }[kind]
    fetch_limit = max(limit * 8, 40)
    if words and fts_on and fts_on["value"] == "1":
        match = " ".join(f'"{word}"' for word in words)
        try:
            ids = [
                row["item_id"]
                for row in con.execute(
                    "SELECT item_id FROM search_fts WHERE kind = ? AND search_fts MATCH ? LIMIT ?",
                    (kind_key, match, fetch_limit),
                )
            ]
        except sqlite3.OperationalError:
            ids = []
        if ids:
            placeholders = ",".join("?" for _ in ids)
            rows = list(con.execute(f"SELECT * FROM {table} WHERE id IN ({placeholders})", ids))
    if not rows:
        rows = like_query(con, table, words, fetch_limit)
    ranked = [dict(row) for row in rows]
    if words:
        ranked.sort(key=lambda row: score_row(row, words), reverse=True)
    return ranked[:limit]


def score_row(row: dict, words: list[str]) -> int:
    title = str(row.get("title") or "").lower()
    teaser = str(row.get("teaser") or row.get("description") or row.get("alt") or "").lower()
    filename = str(row.get("file") or row.get("youtube_id") or "").lower()
    numero = str(row.get("numero") or "").lower()
    blob = str(row.get("search_text") or "").lower()
    score = 0
    for word in words:
        needle = word.lower()
        if needle == numero or needle == f"#{numero}":
            score += 20
        if needle in title:
            score += 8
        if needle in teaser:
            score += 4
        if needle in filename:
            score += 3
        if needle in blob:
            score += 1
    return score


def print_article(row: dict) -> None:
    flags = []
    flags.append("EN" if row.get("has_en") else "EN manquant")
    flags.append("ES" if row.get("has_es") else "ES manquant")
    numero = f"#{row['numero']} " if row.get("numero") else ""
    print(f"- [{row.get('kind')}] {numero}{row.get('title')}")
    print(f"  fichier: {row.get('file')} | source: {row.get('source_file')}")
    print(f"  lien: {row.get('public_url')}")
    if row.get("teaser"):
        print(f"  teaser: {row.get('teaser')}")
    if row.get("nations"):
        print(f"  nations: {row.get('nations')}")
    print(f"  traductions: {', '.join(flags)}")


def print_photo(row: dict) -> None:
    print(f"- {row.get('file')} ({row.get('bytes')} octets)")
    if row.get("alt"):
        print(f"  alt: {row.get('alt')}")
    if row.get("used_in"):
        print(f"  utilisée dans: {row.get('used_in')}")
    if row.get("nations"):
        print(f"  nations: {row.get('nations')}")
    print(f"  lien: {row.get('public_url')}")


def print_video(row: dict) -> None:
    print(f"- {row.get('title')} [{row.get('tag')}]")
    print(f"  youtube: {row.get('watch_url')}")
    print(f"  page: {row.get('public_url')}")
    if row.get("description"):
        print(f"  {row.get('description')}")


def print_audio(row: dict) -> None:
    print(f"- [{row.get('kind')}] {row.get('title')}")
    if row.get("hosts"):
        print(f"  hôtes: {row.get('hosts')}")
    if row.get("listen_url"):
        print(f"  écouter: {row.get('listen_url')}")
    if row.get("audio_url"):
        print(f"  fichier audio: {row.get('audio_url')}")
    print(f"  page: {row.get('public_url')}")


PRINTERS = {
    "article": print_article,
    "articles": print_article,
    "photo": print_photo,
    "photos": print_photo,
    "video": print_video,
    "videos": print_video,
    "audio": print_audio,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Chercher dans la médiathèque du skill.")
    parser.add_argument("mots", nargs="*", help="Mots à chercher")
    parser.add_argument("--type", choices=sorted(TABLES), help="Limiter à un type")
    parser.add_argument("--n", dest="numero", help="Numéro d'article, ex. 76")
    parser.add_argument("--nation", help="Identifiant de nation, ex. inuit")
    parser.add_argument("--limite", type=int, default=12)
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    parser.add_argument("--stats", action="store_true", help="Afficher les comptes")
    args = parser.parse_args()

    con = connect()
    if args.stats:
        counts = {
            "articles": con.execute("SELECT COUNT(*) FROM articles").fetchone()[0],
            "photos": con.execute("SELECT COUNT(*) FROM photos").fetchone()[0],
            "videos": con.execute("SELECT COUNT(*) FROM videos").fetchone()[0],
            "audio": con.execute("SELECT COUNT(*) FROM audio").fetchone()[0],
            "generated_at": con.execute("SELECT value FROM meta WHERE key='generated_at'").fetchone()[0],
        }
        print(json.dumps(counts, ensure_ascii=False, indent=2) if args.json else counts)
        return

    words = [w.strip() for w in args.mots if w.strip()]
    if args.numero:
        words.append(args.numero)
    if args.nation:
        words.append(args.nation)

    kinds = [args.type] if args.type else ["article", "photo", "video", "audio"]
    results: dict[str, list[dict]] = {}
    for kind in kinds:
        rows = search_table(con, kind, words, args.limite)
        if args.numero and kind in {"article", "articles"}:
            rows = [row for row in rows if str(row.get("numero")) == str(args.numero) or str(args.numero) in str(row.get("file"))]
        if args.nation:
            nation = args.nation.lower()
            rows = [row for row in rows if nation in str(row.get("nations", "")).lower() or nation in str(row.get("search_text", "")).lower()]
        results[kind] = rows[: args.limite]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return

    total = sum(len(v) for v in results.values())
    if total == 0:
        print("Aucun résultat.")
        return
    labels = {"article": "Articles", "photo": "Photos", "video": "Vidéos", "audio": "Audio"}
    for kind, rows in results.items():
        if not rows:
            continue
        print(f"## {labels.get(kind, kind)} ({len(rows)})")
        printer = PRINTERS[kind]
        for row in rows:
            printer(row)
        print()


if __name__ == "__main__":
    main()

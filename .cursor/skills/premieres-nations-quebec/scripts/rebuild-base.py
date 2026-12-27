#!/usr/bin/env python3
"""Rebuild the skill media database from the site repository."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[2]
DATA_DIR = SKILL_ROOT / "data"
DB_PATH = DATA_DIR / "mediateque.sqlite"
PUBLIC_BASE = "https://socrate83.github.io/premieres-nations-quebec/"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
SKIP_DIR_NAMES = {".git", ".cursor", "node_modules", "_site", "backups"}

NATION_PATTERNS = [
    ("abenaquis", re.compile(r"ab[ée]naqui|w[oô8]banaki|abenaki", re.I)),
    ("algonquins", re.compile(r"algonquin|anishina+b", re.I)),
    ("atikamekw", re.compile(r"atikamekw|nehirowisi|nitaskinan", re.I)),
    ("cris", re.compile(r"\bcris\b|\bcree\b|eeyou|iyiyuu", re.I)),
    ("hurons-wendat", re.compile(r"huron|wendat|wendake", re.I)),
    ("innus", re.compile(r"\binnus?\b|nitassinan", re.I)),
    ("malecites", re.compile(r"mal[ée]cite|maliseet|wolastoq", re.I)),
    ("micmacs", re.compile(r"micmac|mi['’]?kmaq|gespeg", re.I)),
    ("mohawks", re.compile(r"mohawk|kanien|kahnawake|kanesatake", re.I)),
    ("naskapis", re.compile(r"naskapi|kawawachikamach", re.I)),
    ("inuit", re.compile(r"\binuit\b|nunavik|inuktitut", re.I)),
]

STANDALONE_ARTICLES = [
    ("PensionnatsIndiens.html", "Les Pensionnats Indiens au Québec"),
    ("BijouxPremieresNations.html", "Bijoux des Premières Nations"),
    ("FemmesAutochtones.html", "Femmes autochtones"),
    ("LanguesAutochtones.html", "Langues autochtones"),
    ("famille-premieres-nations.html", "La Famille et les Premières Nations"),
]

NATION_PAGES = [
    ("Abenaquis.html", "Abenaquis.jsx", "Les Abénaquis", "abenaquis"),
    ("Algonquins.html", "Algonquins.jsx", "Les Algonquins", "algonquins"),
    ("Atikamekw.html", "Atikamekw.jsx", "Les Atikamekw", "atikamekw"),
    ("Cris.html", "Cris.jsx", "Les Cris", "cris"),
    ("HuronsWendat.html", "HuronsWendat.jsx", "Les Hurons-Wendat", "hurons-wendat"),
    ("Innus.html", "Innus.jsx", "Les Innus", "innus"),
    ("Malecites.html", "Malecites.jsx", "Les Malécites", "malecites"),
    ("Micmacs.html", "Micmacs.jsx", "Les Micmacs", "micmacs"),
    ("Mohawks.html", "Mohawks.jsx", "Les Mohawks", "mohawks"),
    ("Naskapis.html", "Naskapis.jsx", "Les Naskapis", "naskapis"),
    ("Inuits.html", "Inuits.jsx", "Les Inuit", "inuit"),
]


class ImgCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.images: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "img":
            return
        data = {k.lower(): (v or "") for k, v in attrs}
        src = data.get("src", "").strip()
        if src:
            self.images.append((src, data.get("alt", "").strip()))


def public_url(rel: str) -> str:
    return PUBLIC_BASE + rel.lstrip("./")


def detect_nations(*parts: str) -> str:
    blob = " ".join(p for p in parts if p)
    found = [nid for nid, pat in NATION_PATTERNS if pat.search(blob)]
    return ",".join(found)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def plain_text(html: str, limit: int = 12000) -> str:
    text = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text[:limit]


def extract_title(html: str, fallback: str) -> str:
    match = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
    if match:
        title = re.sub(r"\s+", " ", match.group(1)).strip()
        if title and title.lower() != "site inaccessible":
            return title
    match = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)
    if match:
        title = re.sub(r"<[^>]+>", "", match.group(1))
        title = re.sub(r"\s+", " ", title).strip()
        if title:
            return title
    return fallback


def slug_for(path: Path, html: str) -> str:
    match = re.search(r'data-pn-article-slug="([^"]+)"', html)
    if match:
        return match.group(1)
    return path.stem


def translation_flags(slug: str, filename: str) -> tuple[int, int]:
    candidates = [
        REPO_ROOT / "locales" / "articles" / f"{slug}.json",
        REPO_ROOT / "locales" / "articles" / f"{Path(filename).stem}.json",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        return (1 if data.get("en") else 0, 1 if data.get("es") else 0)
    return (0, 0)


def resolve_article_file(filename: str) -> tuple[Path | None, Path | None]:
    deployed = REPO_ROOT / filename
    source = REPO_ROOT / "pages" / Path(filename).name
    deployed_ok = deployed.is_file()
    source_ok = source.is_file()
    return (deployed if deployed_ok else None, source if source_ok else None)


def best_html(filename: str) -> tuple[str, str, str]:
    deployed, source = resolve_article_file(filename)
    chosen = None
    for candidate in (deployed, source):
        if candidate is None:
            continue
        text = read_text(candidate)
        if "Site inaccessible" in text[:500] and len(text) < 1200:
            continue
        chosen = candidate
        break
    if chosen is None and deployed is not None:
        chosen = deployed
    if chosen is None and source is not None:
        chosen = source
    if chosen is None:
        return filename, "", ""
    html = read_text(chosen)
    source_rel = str((source or chosen).relative_to(REPO_ROOT))
    deployed_rel = str((deployed or chosen).relative_to(REPO_ROOT))
    return deployed_rel, source_rel, html


def collect_images_from_text(text: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    parser = ImgCollector()
    try:
        parser.feed(text)
        found.extend(parser.images)
    except Exception:
        pass
    for match in re.finditer(
        r"""(?:src|url)\(\s*['"]?([^'")]+)['"]?\s*\)|(?:src|href)=["']([^"']+\.(?:png|jpe?g|webp|gif|svg))["']""",
        text,
        re.I,
    ):
        src = match.group(1) or match.group(2)
        if src:
            found.append((src, ""))
    return found


def normalize_image_path(src: str, page: Path) -> str | None:
    src = src.split("?")[0].strip()
    if not src or src.startswith(("http://", "https://", "data:")):
        return None
    src = src.replace("\\", "/")
    if src.startswith("/"):
        src = src.lstrip("/")
        prefix = "premieres-nations-quebec/"
        if src.startswith(prefix):
            src = src[len(prefix) :]
    candidate = (page.parent / src).resolve()
    try:
        rel = candidate.relative_to(REPO_ROOT.resolve())
    except ValueError:
        rel_path = Path(src)
        if (REPO_ROOT / rel_path).is_file():
            return rel_path.as_posix()
        return None
    if (REPO_ROOT / rel).is_file():
        return rel.as_posix()
    return None


def iter_scan_files() -> list[Path]:
    files: list[Path] = []
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if path.suffix.lower() in {".html", ".jsx", ".json", ".md"}:
            files.append(path)
    return files


def load_json(path: Path) -> dict | list | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def add_article(rows: dict[str, dict], **kwargs: str | int) -> None:
    article_id = str(kwargs["id"])
    rows[article_id] = kwargs  # type: ignore[assignment]


def build_articles() -> list[dict]:
    rows: dict[str, dict] = {}
    catalog = load_json(REPO_ROOT / "blog-serie-articles.json") or {}
    featured = catalog.get("featured") if isinstance(catalog, dict) else None
    items: list[dict] = []
    if isinstance(featured, dict):
        items.append({**featured, "serie": "vedette"})
    if isinstance(catalog, dict):
        for group in catalog.get("groups", []):
            for item in group.get("items", []):
                items.append({**item, "serie": group.get("label", "")})

    for item in items:
        filename = item.get("file", "")
        if not filename:
            continue
        deployed, source, html = best_html(filename)
        title = item.get("title") or extract_title(html, filename)
        teaser = item.get("teaser", "")
        slug = slug_for(Path(filename), html)
        has_en, has_es = translation_flags(slug, filename)
        numero = str(item.get("n", ""))
        kind = "vedette" if numero == "★" else "serie"
        body = plain_text(html)
        nations = detect_nations(title, teaser, filename, body)
        add_article(
            rows,
            id=f"article:{filename}",
            kind=kind,
            numero=numero,
            title=title,
            teaser=teaser,
            file=deployed,
            source_file=source,
            public_url=public_url(filename),
            nations=nations,
            has_en=has_en,
            has_es=has_es,
            serie=item.get("serie", ""),
            search_text=" ".join([numero, title, teaser, filename, nations, item.get("serie", ""), body]),
        )

    for part in range(2, 5):
        filename = f"79-l-hiver-pierre-le-fouineur-partie-{part}.html"
        if not (REPO_ROOT / filename).is_file():
            continue
        deployed, source, html = best_html(filename)
        title = extract_title(html, f"L'Hiver sur le territoire — Partie {part}")
        slug = slug_for(Path(filename), html)
        has_en, has_es = translation_flags(slug, filename)
        body = plain_text(html)
        nations = detect_nations(title, body)
        add_article(
            rows,
            id=f"article:{filename}",
            kind="episode",
            numero=f"79.{part}",
            title=title,
            teaser="Épisode du carnet n° 4 de Pierre le Fouineur.",
            file=deployed,
            source_file=source,
            public_url=public_url(filename),
            nations=nations,
            has_en=has_en,
            has_es=has_es,
            serie="Série 8 — articles 71 à 80",
            search_text=" ".join(["79", str(part), title, filename, nations, "pierre fouineur hiver", body]),
        )

    for filename, fallback_title in STANDALONE_ARTICLES:
        if f"article:{filename}" in rows:
            continue
        path = REPO_ROOT / filename
        if not path.is_file():
            continue
        deployed, source, html = best_html(filename)
        title = extract_title(html, fallback_title)
        slug = slug_for(Path(filename), html)
        has_en, has_es = translation_flags(slug, filename)
        body = plain_text(html)
        nations = detect_nations(title, body, filename)
        add_article(
            rows,
            id=f"article:{filename}",
            kind="hors-catalogue",
            numero="",
            title=title,
            teaser="",
            file=deployed,
            source_file=source,
            public_url=public_url(filename),
            nations=nations,
            has_en=has_en,
            has_es=has_es,
            serie="",
            search_text=" ".join([title, filename, nations, body]),
        )

    for html_name, jsx_name, title, nation_id in NATION_PAGES:
        jsx = REPO_ROOT / jsx_name
        html_path = REPO_ROOT / html_name
        text = read_text(jsx) if jsx.is_file() else read_text(html_path)
        body_json = REPO_ROOT / "locales" / "nations-bodies" / f"{nation_id.replace('-', '')}.json"
        if nation_id == "hurons-wendat":
            body_json = REPO_ROOT / "locales" / "nations-bodies" / "huronswendat.json"
        has_en, has_es = (0, 0)
        body = load_json(body_json)
        if isinstance(body, dict):
            has_en = 1 if body.get("en") else 0
            has_es = 1 if body.get("es") else 0
        add_article(
            rows,
            id=f"nation:{html_name}",
            kind="nation",
            numero="",
            title=title,
            teaser=f"Page nation — source {jsx_name}",
            file=html_name,
            source_file=jsx_name if jsx.is_file() else html_name,
            public_url=public_url(html_name),
            nations=nation_id,
            has_en=has_en,
            has_es=has_es,
            serie="nations",
            search_text=" ".join([title, html_name, jsx_name, nation_id, plain_text(text)]),
        )

    return list(rows.values())


def build_photos() -> list[dict]:
    photos: dict[str, dict] = {}
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        folder = path.parent.relative_to(REPO_ROOT).as_posix()
        kind = "starlink" if rel.startswith("starlink/") else "site"
        photos[rel] = {
            "id": f"photo:{rel}",
            "file": rel,
            "folder": folder,
            "kind": kind,
            "alt": "",
            "caption": "",
            "used_in": [],
            "nations": detect_nations(rel),
            "bytes": path.stat().st_size,
            "public_url": public_url(rel),
        }

    for page in iter_scan_files():
        text = read_text(page)
        rel_page = page.relative_to(REPO_ROOT).as_posix()
        for src, alt in collect_images_from_text(text):
            normalized = normalize_image_path(src, page)
            if not normalized or normalized not in photos:
                continue
            entry = photos[normalized]
            if alt and not entry["alt"]:
                entry["alt"] = alt
            if rel_page not in entry["used_in"]:
                entry["used_in"].append(rel_page)
            extra = detect_nations(alt, rel_page, text[:500])
            if extra:
                current = set(filter(None, str(entry["nations"]).split(",")))
                current.update(extra.split(","))
                entry["nations"] = ",".join(sorted(current))

    rows = []
    for entry in photos.values():
        used = ",".join(entry["used_in"])
        search = " ".join(
            [
                entry["file"],
                entry["folder"],
                entry["alt"],
                used,
                str(entry["nations"]),
                entry["kind"],
            ]
        )
        rows.append(
            {
                **entry,
                "used_in": used,
                "search_text": search,
            }
        )
    rows.sort(key=lambda item: item["file"])
    return rows


def build_videos() -> list[dict]:
    catalog = load_json(REPO_ROOT / "videos-catalog.json") or {}
    i18n = load_json(REPO_ROOT / "locales" / "videos-i18n.json") or {}
    rows = []
    for item in catalog.get("videos", []) if isinstance(catalog, dict) else []:
        youtube_id = item.get("youtubeId", "")
        title = item.get("title", "")
        tag = item.get("tag", "")
        description = item.get("description", "")
        en = ((i18n.get("en") or {}).get(youtube_id) or {}) if isinstance(i18n, dict) else {}
        es = ((i18n.get("es") or {}).get(youtube_id) or {}) if isinstance(i18n, dict) else {}
        nations = detect_nations(title, tag, description)
        rows.append(
            {
                "id": f"video:{youtube_id}",
                "youtube_id": youtube_id,
                "title": title,
                "tag": tag,
                "description": description,
                "title_en": en.get("title", ""),
                "title_es": es.get("title", ""),
                "watch_url": f"https://www.youtube.com/watch?v={youtube_id}",
                "embed_url": f"https://www.youtube.com/embed/{youtube_id}",
                "page": "Videos.html",
                "public_url": public_url("Videos.html"),
                "nations": nations,
                "search_text": " ".join([youtube_id, title, tag, description, nations, en.get("title", "")]),
            }
        )
    return rows


def build_audio() -> list[dict]:
    catalog = load_json(REPO_ROOT / "podcasts" / "catalog.json") or {}
    latest = load_json(REPO_ROOT / "podcasts" / "latest-episodes.json") or {}
    i18n = load_json(REPO_ROOT / "locales" / "podcasts-i18n.json") or {}
    rows: list[dict] = []
    if not isinstance(catalog, dict):
        return rows

    def i18n_desc(item_id: str) -> str:
        if not isinstance(i18n, dict):
            return ""
        en = ((i18n.get("en") or {}).get(item_id) or {}).get("desc", "")
        return en

    for item in catalog.get("live", []):
        item_id = item.get("id", "")
        title = item.get("title", "")
        desc = item.get("desc", "")
        nations = detect_nations(title, desc, item.get("hosts", ""))
        rows.append(
            {
                "id": f"audio:{item_id}",
                "kind": "direct",
                "title": title,
                "hosts": item.get("hosts", ""),
                "description": desc,
                "listen_url": item.get("liveUrl", ""),
                "episodes_url": item.get("episodesUrl", ""),
                "audio_url": "",
                "page": "podcasts/index.html",
                "public_url": public_url("podcasts/index.html"),
                "nations": nations,
                "search_text": " ".join([item_id, title, desc, item.get("hosts", ""), nations, "direct radio"]),
            }
        )

    for item in catalog.get("podcasts", []):
        item_id = item.get("id", "")
        title = item.get("title", "")
        desc = item.get("desc", "")
        nations = detect_nations(title, desc, item.get("hosts", ""))
        latest_item = latest.get(item_id, {}) if isinstance(latest, dict) else {}
        rows.append(
            {
                "id": f"audio:{item_id}",
                "kind": "balado",
                "title": title,
                "hosts": item.get("hosts", ""),
                "description": desc,
                "listen_url": item.get("listenUrl", ""),
                "episodes_url": item.get("downloadUrl", ""),
                "audio_url": latest_item.get("audio", ""),
                "page": "podcasts/index.html",
                "public_url": public_url("podcasts/index.html"),
                "nations": nations,
                "search_text": " ".join(
                    [
                        item_id,
                        title,
                        desc,
                        item.get("hosts", ""),
                        nations,
                        i18n_desc(item_id),
                        latest_item.get("title", ""),
                        "balado podcast audio",
                    ]
                ),
            }
        )
        if latest_item:
            rows.append(
                {
                    "id": f"audio:{item_id}:dernier",
                    "kind": "episode",
                    "title": latest_item.get("title", f"Dernier épisode — {title}"),
                    "hosts": item.get("hosts", ""),
                    "description": f"Dernier épisode connu de {title} ({latest_item.get('date', '')})",
                    "listen_url": item.get("listenUrl", ""),
                    "episodes_url": item.get("downloadUrl", ""),
                    "audio_url": latest_item.get("audio", ""),
                    "page": "podcasts/index.html",
                    "public_url": public_url("podcasts/index.html"),
                    "nations": nations,
                    "search_text": " ".join(
                        [item_id, title, latest_item.get("title", ""), latest_item.get("audio", ""), "épisode"]
                    ),
                }
            )
    return rows


def write_json(name: str, rows: list[dict]) -> None:
    slim = []
    for row in rows:
        item = dict(row)
        item.pop("search_text", None)
        slim.append(item)
    path = DATA_DIR / name
    path.write_text(json.dumps(slim, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_sqlite(articles: list[dict], photos: list[dict], videos: list[dict], audio: list[dict]) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE meta (
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );
        CREATE TABLE articles (
          id TEXT PRIMARY KEY,
          kind TEXT,
          numero TEXT,
          title TEXT,
          teaser TEXT,
          file TEXT,
          source_file TEXT,
          public_url TEXT,
          nations TEXT,
          has_en INTEGER,
          has_es INTEGER,
          serie TEXT,
          search_text TEXT
        );
        CREATE TABLE photos (
          id TEXT PRIMARY KEY,
          file TEXT,
          folder TEXT,
          kind TEXT,
          alt TEXT,
          caption TEXT,
          used_in TEXT,
          nations TEXT,
          bytes INTEGER,
          public_url TEXT,
          search_text TEXT
        );
        CREATE TABLE videos (
          id TEXT PRIMARY KEY,
          youtube_id TEXT,
          title TEXT,
          tag TEXT,
          description TEXT,
          title_en TEXT,
          title_es TEXT,
          watch_url TEXT,
          embed_url TEXT,
          page TEXT,
          public_url TEXT,
          nations TEXT,
          search_text TEXT
        );
        CREATE TABLE audio (
          id TEXT PRIMARY KEY,
          kind TEXT,
          title TEXT,
          hosts TEXT,
          description TEXT,
          listen_url TEXT,
          episodes_url TEXT,
          audio_url TEXT,
          page TEXT,
          public_url TEXT,
          nations TEXT,
          search_text TEXT
        );
        """
    )
    cur.execute(
        "INSERT INTO meta(key, value) VALUES (?, ?)",
        ("generated_at", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
    )
    cur.execute("INSERT INTO meta(key, value) VALUES (?, ?)", ("public_base", PUBLIC_BASE))
    cur.executemany(
        """
        INSERT INTO articles(
          id, kind, numero, title, teaser, file, source_file, public_url,
          nations, has_en, has_es, serie, search_text
        ) VALUES (
          :id, :kind, :numero, :title, :teaser, :file, :source_file, :public_url,
          :nations, :has_en, :has_es, :serie, :search_text
        )
        """,
        articles,
    )
    cur.executemany(
        """
        INSERT INTO photos(
          id, file, folder, kind, alt, caption, used_in, nations, bytes, public_url, search_text
        ) VALUES (
          :id, :file, :folder, :kind, :alt, :caption, :used_in, :nations, :bytes, :public_url, :search_text
        )
        """,
        photos,
    )
    cur.executemany(
        """
        INSERT INTO videos(
          id, youtube_id, title, tag, description, title_en, title_es,
          watch_url, embed_url, page, public_url, nations, search_text
        ) VALUES (
          :id, :youtube_id, :title, :tag, :description, :title_en, :title_es,
          :watch_url, :embed_url, :page, :public_url, :nations, :search_text
        )
        """,
        videos,
    )
    cur.executemany(
        """
        INSERT INTO audio(
          id, kind, title, hosts, description, listen_url, episodes_url,
          audio_url, page, public_url, nations, search_text
        ) VALUES (
          :id, :kind, :title, :hosts, :description, :listen_url, :episodes_url,
          :audio_url, :page, :public_url, :nations, :search_text
        )
        """,
        audio,
    )
    try:
        cur.execute(
            "CREATE VIRTUAL TABLE search_fts USING fts5(kind, item_id, title, body, tokenize='unicode61')"
        )
        fts_rows = []
        for row in articles:
            fts_rows.append(("article", row["id"], row["title"], row["search_text"]))
        for row in photos:
            fts_rows.append(("photo", row["id"], row["alt"] or row["file"], row["search_text"]))
        for row in videos:
            fts_rows.append(("video", row["id"], row["title"], row["search_text"]))
        for row in audio:
            fts_rows.append(("audio", row["id"], row["title"], row["search_text"]))
        cur.executemany("INSERT INTO search_fts(kind, item_id, title, body) VALUES (?, ?, ?, ?)", fts_rows)
        cur.execute("INSERT INTO meta(key, value) VALUES ('fts', '1')")
    except sqlite3.OperationalError:
        cur.execute("INSERT INTO meta(key, value) VALUES ('fts', '0')")
    con.commit()
    con.close()


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    articles = build_articles()
    photos = build_photos()
    videos = build_videos()
    audio = build_audio()
    write_sqlite(articles, photos, videos, audio)
    write_json("articles.json", articles)
    write_json("photos.json", photos)
    write_json("videos.json", videos)
    write_json("audio.json", audio)
    index = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "database": "data/mediateque.sqlite",
        "counts": {
            "articles": len(articles),
            "photos": len(photos),
            "videos": len(videos),
            "audio": len(audio),
        },
        "search": "python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py <mots>",
        "rebuild": "python3 .cursor/skills/premieres-nations-quebec/scripts/rebuild-base.py",
    }
    (DATA_DIR / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("OK: mediateque rebuilt")
    print(json.dumps(index["counts"], ensure_ascii=False))
    print(f"db={DB_PATH}")


if __name__ == "__main__":
    main()

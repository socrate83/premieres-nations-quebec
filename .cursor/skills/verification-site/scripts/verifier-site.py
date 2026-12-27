#!/usr/bin/env python3
"""Vérifie le site Premières Nations Québec et corrige les pannes sûres.

Usage :
  python3 .cursor/skills/verification-site/scripts/verifier-site.py
  python3 .cursor/skills/verification-site/scripts/verifier-site.py --public
  python3 .cursor/skills/verification-site/scripts/verifier-site.py --corriger
  python3 .cursor/skills/verification-site/scripts/verifier-site.py --public --corriger

--corriger modifie seulement le dépôt local. Il ne pousse rien vers GitHub.
Les images absentes du dépôt ne sont pas inventées.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[2]
PUBLIC_BASE = "https://socrate83.github.io/premieres-nations-quebec"

PORTAL_PAGES = [
    "Home.html",
    "Articles.html",
    "Inuits.html",
    "Videos.html",
    "Audio.html",
    "Carnets.html",
    "Abenaquis.html",
    "Algonquins.html",
    "Atikamekw.html",
    "Cris.html",
    "HuronsWendat.html",
    "Innus.html",
    "Malecites.html",
    "Micmacs.html",
    "Mohawks.html",
    "Naskapis.html",
    "Partage.html",
    "articles_recueil.html",
    "famille-premieres-nations.html",
    "index.html",
    "podcasts/index.html",
]

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
ATTR_RE = re.compile(r"""(?:src|href)=["']([^"']+)["']""", re.I)
STUB_MARK = "Site inaccessible"


class Rapport:
    def __init__(self) -> None:
        self.erreurs: list[str] = []
        self.erreurs_site: list[str] = []
        self.avertissements: list[str] = []
        self.corrections: list[str] = []

    def erreur(self, message: str) -> None:
        self.erreurs.append(message)

    def erreur_site(self, message: str) -> None:
        self.erreurs_site.append(message)

    def avertir(self, message: str) -> None:
        self.avertissements.append(message)

    def corrige(self, message: str) -> None:
        self.corrections.append(message)


def lire(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def est_stub(text: str) -> bool:
    return STUB_MARK in text and "<title>Site inaccessible</title>" in text


def catalogue() -> dict:
    path = REPO_ROOT / "blog-serie-articles.json"
    return json.loads(path.read_text(encoding="utf-8"))


def articles_catalogue(data: dict) -> list[dict]:
    items: list[dict] = []
    for group in data.get("groups", []):
        items.extend(group.get("items", []))
    return items


def index_images() -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        if ".git" in path.parts:
            continue
        found.setdefault(path.name, []).append(path)
    return found


def refs_locales(html_path: Path) -> list[str]:
    refs: list[str] = []
    for match in ATTR_RE.finditer(lire(html_path)):
        url = match.group(1).split("#", 1)[0].split("?", 1)[0]
        if not url or url.startswith(("http://", "https://", "mailto:", "javascript:", "data:", "//")):
            continue
        refs.append(url)
    return refs


def cibles_possibles(html_path: Path, url: str) -> list[Path]:
    """Une page pages/*.html est déployée à la racine : ses chemins se lisent aussi depuis la racine."""
    cleaned = url[2:] if url.startswith("./") else url
    candidates = [(html_path.parent / cleaned).resolve()]
    if html_path.parent == REPO_ROOT / "pages":
        candidates.append((REPO_ROOT / cleaned).resolve())
        if cleaned.startswith("../"):
            candidates.append((REPO_ROOT / cleaned[3:]).resolve())
    # unique, preserve order
    seen: set[Path] = set()
    ordered: list[Path] = []
    for candidate in candidates:
        if candidate not in seen:
            seen.add(candidate)
            ordered.append(candidate)
    return ordered


def image_presente(html_path: Path, url: str) -> bool:
    return any(candidate.exists() for candidate in cibles_possibles(html_path, url))


def pages_html() -> list[Path]:
    files = list(REPO_ROOT.glob("*.html"))
    for folder in ("pages", "starlink", "podcasts", "Maliseet", "Mi_kmaq"):
        directory = REPO_ROOT / folder
        if directory.is_dir():
            files.extend(directory.glob("*.html"))
    return sorted(files)


def derniere_version_ouverte(rel: str) -> str | None:
    log = subprocess.run(
        ["git", "log", "--format=%H", "--", rel],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if log.returncode != 0:
        return None
    for commit in log.stdout.splitlines():
        shown = subprocess.run(
            ["git", "show", f"{commit}:{rel}"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
        )
        if shown.returncode != 0:
            continue
        text = shown.stdout.decode("utf-8", errors="replace")
        if not est_stub(text) and len(text) > 800:
            return text
    return None


def reecrire_source_pages(text: str) -> str:
    return ATTR_RE.sub(remplacer_attr, text)


def remplacer_attr(match: re.Match[str]) -> str:
    brut = match.group(0)
    url = match.group(1)
    if not url.startswith("../"):
        return brut
    cible = url[3:]
    chemin = cible.split("#", 1)[0].split("?", 1)[0]
    if chemin and (REPO_ROOT / chemin).exists():
        return brut.replace(url, cible, 1)
    return brut


def verifier_catalogue(rapport: Rapport, data: dict) -> None:
    items = articles_catalogue(data)
    if not items:
        rapport.erreur("Catalogue vide : blog-serie-articles.json")
        return
    numbers = []
    for item in items:
        filename = item.get("file")
        number = item.get("n")
        if not filename:
            rapport.erreur(f"Article sans fichier dans le catalogue : {item}")
            continue
        numbers.append(int(number))
        root_file = REPO_ROOT / filename
        pages_file = REPO_ROOT / "pages" / Path(filename).name
        if not root_file.exists() and not pages_file.exists():
            rapport.erreur(f"Article #{number} absent du dépôt : {filename}")
        elif not root_file.exists():
            rapport.erreur(f"Article #{number} absent de la racine déployée : {filename}")
        elif est_stub(lire(root_file)):
            rapport.erreur(f"Article #{number} remplacé par la page fermée : {filename}")
    stats_n = data.get("stats", {}).get("articlesNumbered")
    if isinstance(stats_n, int) and numbers and stats_n != max(numbers):
        rapport.erreur(
            f"stats.articlesNumbered={stats_n} ne correspond pas au dernier numéro du catalogue ({max(numbers)})"
        )
    if numbers:
        missing = [n for n in range(1, max(numbers) + 1) if n not in numbers]
        for n in missing:
            rapport.avertir(f"Numéro #{n} absent du catalogue (trou de numérotation)")
    pages_catalog = REPO_ROOT / "pages" / "blog-serie-articles.json"
    root_catalog = REPO_ROOT / "blog-serie-articles.json"
    if pages_catalog.exists() and pages_catalog.read_bytes() != root_catalog.read_bytes():
        rapport.erreur("pages/blog-serie-articles.json diffère du catalogue racine")


def verifier_portail(rapport: Rapport) -> None:
    for rel in PORTAL_PAGES:
        path = REPO_ROOT / rel
        if not path.exists():
            rapport.erreur(f"Page portail absente : {rel}")
            continue
        text = lire(path)
        if est_stub(text):
            rapport.erreur(f"Page portail fermée (« Site inaccessible ») : {rel}")
        if rel != "index.html" and len(text) < 800:
            rapport.erreur(f"Page portail trop courte, contenu probablement perdu : {rel}")
    for html_path in sorted(REPO_ROOT.glob("*.html")):
        for url in refs_locales(html_path):
            if not url.startswith("../"):
                continue
            cible = url[3:].split("#", 1)[0].split("?", 1)[0]
            if cible and (REPO_ROOT / cible).exists():
                rapport.erreur(
                    f"Chemin hors racine sur {html_path.name} : {url} (le fichier est à la racine : {cible})"
                )


def verifier_images(rapport: Rapport, images: dict[str, list[Path]]) -> None:
    seen: set[tuple[str, str]] = set()
    for html_path in pages_html():
        if html_path.name == "index.html" and html_path.parent == REPO_ROOT:
            continue
        # La racine écrase pages/*.html au déploiement : ne pas doubler le rapport.
        if html_path.parent == REPO_ROOT / "pages" and (REPO_ROOT / html_path.name).exists():
            continue
        rel_html = str(html_path.relative_to(REPO_ROOT))
        for url in refs_locales(html_path):
            if Path(url).suffix.lower() not in IMAGE_EXTS:
                continue
            key = (rel_html, url)
            if key in seen:
                continue
            seen.add(key)
            if image_presente(html_path, url):
                continue
            matches = images.get(Path(url).name, [])
            if len(matches) == 1:
                ailleurs = matches[0].relative_to(REPO_ROOT)
                rapport.erreur(
                    f"Image introuvable dans {rel_html} : {url} (fichier présent : {ailleurs})"
                )
            else:
                rapport.erreur(f"Image absente du dépôt, citée par {rel_html} : {url}")


def verifier_comptes(rapport: Rapport, data: dict) -> None:
    n = data.get("stats", {}).get("articlesNumbered")
    if not isinstance(n, int):
        rapport.erreur("stats.articlesNumbered manquant")
        return
    attendus = {
        REPO_ROOT / "Home.html": [f"1–{n}", f"1-{n}"],
        REPO_ROOT / "Articles.html": [f"1–{n}", f"1-{n}"],
    }
    for path, needles in attendus.items():
        if not path.exists():
            continue
        text = lire(path)
        if not any(needle in text for needle in needles):
            rapport.erreur(f"{path.name} n'affiche pas le compte d'articles 1–{n}")
    for lang in ("fr", "en", "es"):
        path = REPO_ROOT / "locales" / f"{lang}.json"
        if not path.exists():
            rapport.erreur(f"Locale absente : locales/{lang}.json")
            continue
        text = lire(path)
        if f"1–{n}" not in text and f"1-{n}" not in text:
            rapport.erreur(f"locales/{lang}.json n'affiche pas le compte 1–{n}")
    articles = REPO_ROOT / "Articles.html"
    if articles.exists():
        text = lire(articles)
        for item in articles_catalogue(data):
            filename = item.get("file")
            if filename and filename not in text:
                rapport.erreur(f"Articles.html ne liste pas {filename}")


def verifier_base44(rapport: Rapport) -> None:
    motif = re.compile(r"(?:media\.)?base44\.com|base44\.app", re.I)
    for path in pages_html():
        if motif.search(lire(path)):
            rapport.erreur(f"Lien Base44 encore présent : {path.relative_to(REPO_ROOT)}")


def verifier_traductions(rapport: Rapport) -> None:
    for html_path in sorted(REPO_ROOT.glob("*.html")):
        text = lire(html_path)
        if "article-i18n.js" not in text or "pn-article-root" not in text:
            continue
        slug_match = re.search(r'data-pn-article-slug=["\']([^"\']+)["\']', text)
        slug = slug_match.group(1) if slug_match else html_path.stem
        loc = REPO_ROOT / "locales" / "articles" / f"{slug}.json"
        if not loc.exists():
            rapport.avertir(f"Traduction EN/ES absente : {html_path.name}")
            continue
        try:
            data = json.loads(loc.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            rapport.erreur(f"Traduction illisible : {loc.relative_to(REPO_ROOT)}")
            continue
        for lang in ("en", "es"):
            body = data.get(lang, {}).get("html")
            if not isinstance(body, str) or len(body) < 50:
                rapport.avertir(f"Traduction {lang.upper()} incomplète : {html_path.name}")


def fetch(url: str) -> tuple[int, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "socrate-verification-site"})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            body = response.read(200_000).decode("utf-8", errors="replace")
            return response.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, ""
    except urllib.error.URLError as exc:
        return 0, str(exc.reason)


def nom_article(valeur: str) -> str:
    if valeur in {"dernier", "latest"}:
        data = catalogue()
        items = articles_catalogue(data)
        if not items:
            raise SystemExit("Catalogue vide : impossible de prendre le dernier article")
        return Path(items[-1]["file"]).name
    return Path(valeur).name


def verifier_article(rapport: Rapport, filename: str, images: dict[str, list[Path]], data: dict) -> None:
    root_file = REPO_ROOT / filename
    pages_file = REPO_ROOT / "pages" / filename
    if not root_file.exists():
        rapport.erreur(f"Nouvel article absent de la racine : {filename}")
        if pages_file.exists():
            rapport.erreur(f"La source pages/{filename} existe, mais la copie déployée manque")
        return
    text = lire(root_file)
    if est_stub(text):
        rapport.erreur(f"Nouvel article remplacé par la page fermée : {filename}")
    if len(text) < 800:
        rapport.erreur(f"Nouvel article trop court : {filename}")
    if "../" in text:
        for url in refs_locales(root_file):
            if url.startswith("../"):
                cible = url[3:].split("#", 1)[0].split("?", 1)[0]
                if cible and (REPO_ROOT / cible).exists():
                    rapport.erreur(f"Nouvel article garde un chemin ../ : {filename} → {url}")
    if re.search(r"(?:media\.)?base44\.com|base44\.app", text, re.I):
        rapport.erreur(f"Nouvel article contient encore un lien Base44 : {filename}")
    for url in refs_locales(root_file):
        if Path(url).suffix.lower() not in IMAGE_EXTS:
            continue
        if image_presente(root_file, url):
            continue
        matches = images.get(Path(url).name, [])
        if len(matches) == 1:
            ailleurs = matches[0].relative_to(REPO_ROOT)
            rapport.erreur(f"Image du nouvel article introuvable : {url} (fichier présent : {ailleurs})")
        else:
            rapport.erreur(f"Image du nouvel article absente du dépôt : {url}")
    catalogue_files = {item.get("file") for item in articles_catalogue(data)}
    if filename not in catalogue_files:
        rapport.erreur(f"Nouvel article absent du catalogue : {filename}")
    articles_index = REPO_ROOT / "Articles.html"
    if articles_index.exists() and filename not in lire(articles_index):
        rapport.erreur(f"Nouvel article absent de Articles.html : {filename}")
    slug_match = re.search(r'data-pn-article-slug=["\']([^"\']+)["\']', text)
    slug = slug_match.group(1) if slug_match else Path(filename).stem
    loc = REPO_ROOT / "locales" / "articles" / f"{slug}.json"
    if not loc.exists():
        rapport.erreur(f"Traduction EN/ES absente pour le nouvel article : {filename}")
    else:
        try:
            traduit = json.loads(loc.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            rapport.erreur(f"Traduction illisible : {loc.relative_to(REPO_ROOT)}")
        else:
            for lang in ("en", "es"):
                body = traduit.get(lang, {}).get("html")
                if not isinstance(body, str) or len(body) < 50:
                    rapport.erreur(f"Traduction {lang.upper()} incomplète pour le nouvel article : {filename}")


def verifier_public(rapport: Rapport, data: dict, article: str | None = None) -> None:
    pages = ["Home.html", "Articles.html", "Inuits.html", "Videos.html", "Audio.html"]
    items = articles_catalogue(data)
    cible = article or (items[-1]["file"] if items else None)
    if cible:
        pages.append(cible)
    for rel in pages:
        status, body = fetch(f"{PUBLIC_BASE}/{rel}")
        if status != 200:
            rapport.erreur(f"Page publique HTTP {status} : {PUBLIC_BASE}/{rel}")
            continue
        if est_stub(body):
            rapport.erreur(f"Page publique encore fermée : {PUBLIC_BASE}/{rel}")
    if cible and (REPO_ROOT / cible).exists():
        for url in refs_locales(REPO_ROOT / cible):
            if Path(url).suffix.lower() not in IMAGE_EXTS:
                continue
            status, _ = fetch(f"{PUBLIC_BASE}/{url}")
            if status != 200:
                rapport.erreur(f"Image publique HTTP {status} : {PUBLIC_BASE}/{url}")


def corriger(rapport: Rapport, images: dict[str, list[Path]]) -> None:
    for rel in PORTAL_PAGES:
        path = REPO_ROOT / rel
        if path.exists() and not est_stub(lire(path)):
            continue
        pages_copy = REPO_ROOT / "pages" / Path(rel).name
        restored = None
        source = None
        if pages_copy.exists() and not est_stub(lire(pages_copy)) and "/" not in rel:
            restored = reecrire_source_pages(lire(pages_copy))
            source = f"pages/{pages_copy.name}"
        else:
            restored = derniere_version_ouverte(rel)
            source = "dernière version ouverte dans git"
        if restored:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(restored, encoding="utf-8")
            rapport.corrige(f"Page rétablie : {rel} ({source})")

    data = catalogue()
    for item in articles_catalogue(data):
        filename = item.get("file")
        if not filename:
            continue
        root_file = REPO_ROOT / filename
        pages_file = REPO_ROOT / "pages" / Path(filename).name
        if (not root_file.exists() or est_stub(lire(root_file))) and pages_file.exists():
            root_file.write_text(reecrire_source_pages(lire(pages_file)), encoding="utf-8")
            rapport.corrige(f"Article recopié depuis pages/ : {filename}")

    pages_catalog = REPO_ROOT / "pages" / "blog-serie-articles.json"
    root_catalog = REPO_ROOT / "blog-serie-articles.json"
    if pages_catalog.exists() and root_catalog.exists() and pages_catalog.read_bytes() != root_catalog.read_bytes():
        pages_catalog.write_bytes(root_catalog.read_bytes())
        rapport.corrige("Catalogue pages/ aligné sur blog-serie-articles.json")

    for html_path in pages_html():
        original = lire(html_path)
        updated = original
        if html_path.parent == REPO_ROOT:
            rewritten = reecrire_source_pages(updated)
            if rewritten != updated:
                updated = rewritten
                rapport.corrige(f"Chemins ../ ramenés à la racine : {html_path.name}")
        for url in refs_locales(html_path):
            if Path(url).suffix.lower() not in IMAGE_EXTS:
                continue
            if image_presente(html_path, url):
                continue
            matches = images.get(Path(url).name, [])
            if len(matches) != 1:
                continue
            relatif = matches[0].relative_to(REPO_ROOT).as_posix()
            if html_path.parent != REPO_ROOT:
                relatif = Path(os.path.relpath(matches[0], html_path.parent)).as_posix()
            updated = updated.replace(f'"{url}"', f'"{relatif}"').replace(f"'{url}'", f"'{relatif}'")
            rapport.corrige(f"Chemin d'image corrigé dans {html_path.relative_to(REPO_ROOT)} : {url} → {relatif}")
        if updated != original:
            html_path.write_text(updated, encoding="utf-8")
            if "Chemin d'image" not in "".join(rapport.corrections[-3:]):
                rapport.corrige(f"Chemins relatifs corrigés : {html_path.relative_to(REPO_ROOT)}")

    n = data.get("stats", {}).get("articlesNumbered")
    home = REPO_ROOT / "Home.html"
    articles = REPO_ROOT / "Articles.html"
    besoin_sync = False
    if isinstance(n, int):
        for path in (home, articles):
            if path.exists() and f"1–{n}" not in lire(path) and f"1-{n}" not in lire(path):
                besoin_sync = True
        for lang in ("fr", "en", "es"):
            loc = REPO_ROOT / "locales" / f"{lang}.json"
            if loc.exists() and f"1–{n}" not in lire(loc) and f"1-{n}" not in lire(loc):
                besoin_sync = True
    if besoin_sync and isinstance(n, int):
        sync = subprocess.run(
            ["node", "scripts/sync-article-count-i18n.mjs"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        if sync.returncode == 0:
            rapport.corrige(f"Libellés de compte synchronisés sur 1–{n}")
        else:
            rapport.erreur("Échec de scripts/sync-article-count-i18n.mjs")
        for path in (home, articles):
            if not path.exists():
                continue
            text = lire(path)
            nouveau = re.sub(r"1–\d+", f"1–{n}", text)
            nouveau = re.sub(r"1-\d+", f"1-{n}", nouveau)
            if nouveau != text:
                path.write_text(nouveau, encoding="utf-8")
                rapport.corrige(f"Compte 1–{n} rétabli dans {path.name}")


def controler(public: bool, article: str | None = None) -> Rapport:
    rapport = Rapport()
    try:
        data = catalogue()
    except (OSError, json.JSONDecodeError) as exc:
        rapport.erreur(f"Catalogue illisible : {exc}")
        return rapport
    images = index_images()
    verifier_portail(rapport)
    verifier_catalogue(rapport, data)
    avant_images = len(rapport.erreurs)
    verifier_images(rapport, images)
    if article:
        # Les images manquantes d'anciennes pages restent visibles, sans bloquer le nouvel article.
        anciennes = list(rapport.erreurs[avant_images:])
        rapport.erreurs = rapport.erreurs[:avant_images]
        for message in anciennes:
            if article not in message:
                rapport.erreur_site(message)
    verifier_comptes(rapport, data)
    verifier_base44(rapport)
    verifier_traductions(rapport)
    if article:
        verifier_article(rapport, article, images, data)
    if public:
        verifier_public(rapport, data, article)
    return rapport


def afficher(rapport: Rapport) -> None:
    print(f"Corrections : {len(rapport.corrections)}")
    for item in rapport.corrections:
        print(f"  CORRIGÉ  {item}")
    print(f"Erreurs : {len(rapport.erreurs)}")
    for item in rapport.erreurs:
        print(f"  ERREUR   {item}")
    if rapport.erreurs_site:
        print(f"Problèmes déjà présents sur le site : {len(rapport.erreurs_site)}")
        for item in rapport.erreurs_site:
            print(f"  SITE     {item}")
    print(f"Avertissements : {len(rapport.avertissements)}")
    for item in rapport.avertissements:
        print(f"  AVIS     {item}")
    if not rapport.erreurs:
        if rapport.erreurs_site:
            print("Résultat : le nouvel article peut continuer. Des problèmes plus anciens restent sur le site.")
        else:
            print("Résultat : aucune erreur bloquante.")
    else:
        print("Résultat : problèmes à corriger avant publication.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Vérifier le site Premières Nations Québec")
    parser.add_argument("--public", action="store_true", help="Vérifier aussi GitHub Pages")
    parser.add_argument("--corriger", action="store_true", help="Appliquer les corrections locales sûres")
    parser.add_argument(
        "--article",
        help="Après un nouvel article : fichier HTML, ou « dernier » pour le dernier du catalogue",
    )
    args = parser.parse_args()

    article = nom_article(args.article) if args.article else None
    corrections = Rapport()
    if args.corriger:
        images = index_images()
        corriger(corrections, images)
    rapport = controler(args.public, article)
    rapport.corrections = corrections.corrections
    afficher(rapport)
    return 1 if rapport.erreurs else 0


if __name__ == "__main__":
    sys.exit(main())

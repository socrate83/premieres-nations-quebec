#!/usr/bin/env python3
"""Rapport d'ouverture sans le dossier mémoire du PC.

Lit GitHub et le site public. N'écrit rien dans le dépôt.
"""

from __future__ import annotations

import json
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "socrate83/premieres-nations-quebec"
PUBLIC_HOME = "https://socrate83.github.io/premieres-nations-quebec/Home.html"


def run(args: list[str]) -> str:
    result = subprocess.run(args, cwd=ROOT, check=False, capture_output=True, text=True)
    return (result.stdout or result.stderr or "").strip()


def main() -> None:
    print("Rapport d'ouverture — GitHub et site")
    print(f"Date UTC : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}")
    print()
    print("Alertes")
    runs = run([
        "gh", "run", "list", "--repo", REPO, "--limit", "12",
        "--json", "name,conclusion,createdAt,displayTitle",
    ])
    try:
        items = json.loads(runs) if runs.startswith("[") else []
    except json.JSONDecodeError:
        items = []
        print("  Impossible de lire les exécutions GitHub.")
    failed = [item for item in items if item.get("conclusion") == "failure"]
    if not failed:
        print("  Aucun échec récent dans les 12 dernières exécutions.")
    for item in failed:
        print(f"  Échec : {item.get('name')} — {item.get('createdAt')}")

    print()
    print("Traductions encore absentes")
    missing = run(["node", "scripts/next-untranslated.mjs", "20"])
    print("  " + (missing or "aucune"))

    print()
    print("Sauvegarde")
    backups = run([
        "gh", "run", "list", "--repo", REPO, "--workflow", "backup-repository.yml",
        "--limit", "1", "--json", "conclusion,createdAt",
    ])
    try:
        last = json.loads(backups)[0] if backups.startswith("[") else None
    except (json.JSONDecodeError, IndexError):
        last = None
    if not last:
        print("  Aucune sauvegarde trouvée.")
    else:
        print(f"  Dernière : {last.get('createdAt')} — {last.get('conclusion')}")

    print()
    print("Site public")
    try:
        with urllib.request.urlopen(PUBLIC_HOME, timeout=25) as response:
            html = response.read(4000).decode("utf-8", errors="replace")
        if "Site inaccessible" in html:
            print("  Accueil encore fermé.")
        else:
            print("  Accueil ouvert.")
    except Exception as exc:
        print(f"  Accueil illisible : {exc}")


if __name__ == "__main__":
    main()

# Base médiathèque du skill

La base sert à retrouver vite un article, une photo, une vidéo ou une fiche audio.

## Fichiers

| Fichier | Rôle |
| --- | --- |
| `data/mediateque.sqlite` | Base SQLite interrogeable |
| `data/index.json` | Comptes et date de génération |
| `data/articles.json` | Index des articles, épisodes, pages nations |
| `data/photos.json` | Index des images du dépôt |
| `data/videos.json` | Catalogue YouTube (`videos-catalog.json`) |
| `data/audio.json` | Balados, directs, derniers épisodes (`podcasts/`) |

Les MP3 ne sont pas stockés dans le dépôt. L'audio pointe vers les plateformes et, quand il existe, vers l'URL du dernier épisode.

## Chercher

Depuis la racine du dépôt :

```
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py chasse
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py --type article --n 76
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py --type photo chasseur
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py --type video wendat
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py --type audio confluents
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py --nation inuit
python3 .cursor/skills/premieres-nations-quebec/scripts/chercher.py --stats
```

`--type` accepte `article`, `photo`, `video`, `audio`.
`--json` donne une sortie machine.

## Reconstruire

Après un nouvel article, une nouvelle image, une vidéo ou un balado :

```
python3 .cursor/skills/premieres-nations-quebec/scripts/rebuild-base.py
```

La reconstruction lit le catalogue, les HTML, les images, `videos-catalog.json` et `podcasts/catalog.json`. Elle n'invente aucun titre.

## Sources d'origine

- Articles : `blog-serie-articles.json` + fichiers HTML + pages nations JSX
- Photos : `assets/images/`, `images/`, `images/articles/`, dossiers nations, `episodes-queue/images/`
- Vidéos : `videos-catalog.json`, page `Videos.html` / `Videos.jsx`
- Audio : `podcasts/catalog.json`, `podcasts/latest-episodes.json`, pages `Audio.html` et `podcasts/index.html`

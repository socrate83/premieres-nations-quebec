# Site et dépôt GitHub

## Adresses

| Rôle | Adresse |
| --- | --- |
| Dépôt | https://github.com/socrate83/premieres-nations-quebec |
| Site | https://socrate83.github.io/premieres-nations-quebec/ |
| Accueil | https://socrate83.github.io/premieres-nations-quebec/Home.html |
| Articles | https://socrate83.github.io/premieres-nations-quebec/Articles.html |
| Inuit | https://socrate83.github.io/premieres-nations-quebec/Inuits.html |
| Groupe Facebook | https://www.facebook.com/groups/1451283625021958 |
| YouTube | https://www.youtube.com/@lespremieresnationsauquebec |

Publication : GitHub Pages, branche `main`, workflow `.github/workflows/pages.yml`.

## Carte du dépôt

| Chemin | Rôle |
| --- | --- |
| `pages/*.html` | Sources éditables d'une partie des articles |
| `*.html` à la racine | Pages déployées |
| `blog-serie-articles.json` | Catalogue de la série (#1 à #84, prochain #85 au dernier relevé) |
| `locales/` | UI FR/EN/ES, corps d'articles, corps des nations |
| `assets/images/`, `images/articles/` | Images locales uniquement |
| `Home.jsx`, `*.jsx` des nations | Pages portail / nations de référence |
| `INFO/` | Sources liées au site (carnets Pierre) |
| `TRAVAIL/` | Textes de Jean-Claude |
| `scripts/` | Audits i18n, sitemap, traductions, build Pages |
| `.cursor/rules/` | Règles toujours actives du projet |
| `.cursor/skills/premieres-nations-quebec/` | Ce skill |
| `.cursor/skills/premieres-nations-quebec/data/mediateque.sqlite` | Base articles, photos, vidéos, audio |

`AGENTS.md` décrit le développement, les traductions et les audits.

## GitHub Pages

Le workflow copie `pages/*.html` vers `_site`, puis les `*.html` de la racine, plus `locales/`, images, JS i18n.

Ne pas exécuter `scripts/mirror-pages-to-root.mjs` sans besoin de build : il réécrit beaucoup de HTML suivis à la racine.

## État public à vérifier à chaque session

Ouvrir `Home.html` et un article récent. Au dernier relevé de ce skill, le portail (`Home.html`, pages nations, `Articles.html`) affichait « Site inaccessible », tandis que des articles restaient lisibles par lien direct, par exemple :

- https://socrate83.github.io/premieres-nations-quebec/article63.html
- https://socrate83.github.io/premieres-nations-quebec/76-les-outils-de-chasse.html
- https://socrate83.github.io/premieres-nations-quebec/81-les-habits-des-premieres-nations.html

Toujours re-vérifier : l'état du portail peut changer après un push sur `main`.

## Hors GitHub

Mémoire Socrate (PC de Jean-Claude) :

`C:\Users\socra\.cursor\socrate\premieres-nations-quebec\`

Ne jamais committer rapports, stratégie Facebook, journal, ni mémoire d'agent dans le dépôt du site.

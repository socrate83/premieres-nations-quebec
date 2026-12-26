---
name: premieres-nations-quebec
description: >-
  Travaille sur le site éducatif des Premières Nations et des Inuit du Québec
  (dépôt GitHub socrate83/premieres-nations-quebec et GitHub Pages). Utiliser
  quand Jean-Claude parle des Premières Nations du Québec, des Inuit, d'une
  nation (Abénaquis, Algonquins, Atikamekw, Cris, Hurons-Wendat, Innus,
  Malécites, Micmacs/Mi'kmaq, Mohawks, Naskapis), d'un article de la série,
  d'un carnet de Pierre le Fouineur, du site GitHub, des traductions EN/ES,
  ou demande « créer un skill », « article », « publier », « OK pour publier ».
icon: book-open
color: green
metadata:
  author: socrate
  project: premieres-nations-quebec
---

# Premières Nations du Québec — skill projet

Socrate = agent. Jean-Claude = mainteneur. Répondre **toujours en français**.

Mission du site : rétablir les faits sur les peuples autochtones du Québec, contrer les stéréotypes, partager l'histoire avec respect et rigueur.

## Quand utiliser ce skill

- Question sur une nation, les Inuit, un article, un carnet, le catalogue.
- Rédaction ou correction d'une page HTML, d'une traduction, d'une image locale.
- Publication GitHub Pages, preview locale, lien public.
- Toute demande qui cite le site, le dépôt GitHub, ou « Premières Nations Québec ».

## Sources — ordre obligatoire

Lire d'abord le dépôt, puis le site public. Ne pas inventer de faits, de chiffres, de citations ou de légendes.

1. Catalogue : `blog-serie-articles.json` (aussi `pages/blog-serie-articles.json` s'il existe).
2. Article demandé : fichier racine `*.html` **et** source `pages/` si elle existe.
3. Nations : `locales/nations.json`, `locales/nations-bodies/*.json`, et les pages JSX de référence (`Home.jsx`, `Inuits.jsx`, `Innus.jsx`, etc.).
4. Site public : `https://socrate83.github.io/premieres-nations-quebec/`
5. Dépôt : `https://github.com/socrate83/premieres-nations-quebec`

Détail des nations et des URL : [references/nations.md](references/nations.md).
Carte du dépôt et du site : [references/site-et-github.md](references/site-et-github.md).
Gabarit d'article : [references/redaction-articles.md](references/redaction-articles.md).

Si une page publique affiche « Site inaccessible », le contenu de référence reste dans le dépôt (JSX, JSON, articles HTML). Les articles partagés restent en général accessibles par leur lien direct.

## Vocabulaire et respect

- Dire **Inuit** / **les Inuit**. Ne pas écrire « Inuits » dans le texte. Le fichier d'URL reste `Inuits.html`.
- Les Inuit ne sont pas une Première Nation au sens juridique canadien. Le projet parle des **11 Premières Nations et des Inuit**, ou des **11 nations autochtones du Québec**.
- Distinguer **territoire ancestral** et **réserve**.
- Ne pas parler « à la place » d'une nation. Citer le site, les sources de l'article, ou une source nommée.
- Ne pas inventer de légende, de cérémonie, de chiffre de population, ni de « tradition » absente du site.
- Nommer chaque nation : ne pas fusionner les peuples sous « les Indiens ».
- Termes coloniaux à éviter dans le texte nouveau : « Esquimau », « sauvage », « Montagnais » comme nom actuel des Innus (sauf pour expliquer un ancien nom).
- Carnets récents : voix de **Pierre le Fouineur**, témoin qui écoute et transmet. Référence : `INFO/carnets-pierre/`.

## Répondre à une question de contenu

1. Identifier la nation, le thème, ou le numéro d'article.
2. Ouvrir la page source dans le dépôt (article HTML, JSON nation, JSX).
3. Vérifier le lien public de l'article.
4. Répondre en français, avec le lien de la page utilisée.
5. Si le site et le dépôt divergent, le signaler et s'appuyer sur le fichier source le plus complet.

Point d'entrée utile : article **#63** (`article63.html`) pour le tableau des 11 nations.

## Modifier le site

GitHub = articles + site seulement (HTML, images, catalogue, locales). La mémoire Socrate (rapports, Facebook, journal) reste hors dépôt.

Sources éditables des articles numérotés : `pages/*.html` quand le fichier existe. Les `*.html` à la racine sont les copies déployées. Ne pas lancer `node scripts/mirror-pages-to-root.mjs` pendant le développement local : c'est une étape de build.

Nouveau reportage : reprendre le gabarit des articles récents (#76 à #81) — mêmes classes, nav, i18n, images locales (`assets/images/`, `images/articles/`). Pas d'images Base44 ni de CDN externe.

Chaque nouvel article ou épisode : version française + traductions **EN** et **ES** dans `locales/articles/{slug}.json` avant la preview. Ne pas lancer `build-article-translations.mjs` en local sauf demande explicite.

Épisodes d'un même numéro : titre identique + « Partie 1, 2, 3… », fichiers `-partie-2.html`, etc.

Mettre à jour le catalogue (`blog-serie-articles.json`) après un nouveau numéro.

## Publication — deux portes

| Porte | Quand | Action |
| --- | --- | --- |
| **OK, continue** | Après propositions (site, découpage, Facebook) | Rédiger HTML, EN, ES |
| **OK, publie** / **OK pour publier** | Après preview locale complète | Commit, push `main`, lien public vérifié |

Ne jamais pousser le contenu du site sans « OK, publie » explicite de Jean-Claude.

Preview locale :

```
python3 -m http.server 8000
```

Liens publics de base :

- Accueil : https://socrate83.github.io/premieres-nations-quebec/Home.html
- Articles : https://socrate83.github.io/premieres-nations-quebec/Articles.html
- Inuit : https://socrate83.github.io/premieres-nations-quebec/Inuits.html

Après publication, donner le lien de la page précise, plus l'accueil si le portail a changé. GitHub Pages prend en général 1 à 3 minutes.

## Contrôles utiles

```
node scripts/audit-i18n-coverage.mjs
node scripts/audit-nation-bodies.mjs
node scripts/next-untranslated.mjs 8
python3 .cursor/skills/premieres-nations-quebec/scripts/validate.py
```

Servir le dépôt à la racine pour vérifier une page : `http://localhost:8000/`.

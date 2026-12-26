# Rédaction d'un article du site

## Gabarit

Reprendre un article récent déjà en ligne, de préférence :

- `76-les-outils-de-chasse.html`
- `81-les-habits-des-premieres-nations.html`

Éléments attendus :

- `lang="fr"`, titre `#N — …`
- nav `pn-nav-accueil` (retour accueil, tous les articles)
- `article.article-ecoute` ou `body[data-pn-article-slug]`
- `.meta`, `.lead`, `.highlight`, images locales, `.footer-sources`, `.nav-art`
- `article-i18n.js`, `lang-switcher.js`, souvent `article-share.js`
- Open Graph avec l'URL GitHub Pages

Images : chemins locaux seulement (`assets/images/…`, `images/articles/…`).

Le fichier `templates/article-template.html` est un ancien modèle générique. Ne pas s'en servir pour un nouveau reportage de la série.

## Catalogue

Après un nouvel article :

1. Ajouter l'entrée dans `blog-serie-articles.json`
2. Mettre à jour le compteur i18n si le projet le fait déjà (`scripts/sync-article-count-i18n.py` ou `.mjs`)
3. Préparer `locales/articles/{slug}.json` (EN + ES)
4. Preview locale
5. Reconstruire la base : `python3 .cursor/skills/premieres-nations-quebec/scripts/rebuild-base.py`
6. Attendre « OK, publie »

Le slug i18n = `data-pn-article-slug` ou le nom de fichier sans `.html`.

## Ton

- Français soigné, phrases complètes.
- Respect, précision, pas de folklore inventé.
- Distinguer les nations.
- Les carnets de Pierre le Fouineur : récit de témoin, pas appropriation des savoirs.

## Épisodes

Même numéro, titre identique, « Partie N ». Fichiers du type `79-l-hiver-pierre-le-fouineur-partie-2.html`. File d'attente possible : `episodes-queue/`.

## Traductions

- Corps : `locales/articles/{slug}.json`
- Cartes du catalogue : `locales/blog-serie-i18n.json`
- Sans JSON, la page reste en français et peut afficher que la traduction n'est pas disponible.

Ne pas lancer la traduction automatique locale sauf demande explicite. Le workflow nocturne GitHub traduit un article à la fois.

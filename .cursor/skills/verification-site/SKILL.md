---
name: verification-site
description: >-
  Vérifie le site Premières Nations et Inuit du Québec, local et public, puis
  corrige les pannes sûres. Utiliser quand Jean-Claude demande de vérifier le
  site, un lien, une image cassée, une page « Site inaccessible », un article
  absent, un compteur faux, ou de contrôler GitHub Pages après une publication.
icon: shield-check
color: orange
metadata:
  author: socrate
  project: premieres-nations-quebec
---

# Vérification du site

Socrate = agent. Jean-Claude = mainteneur. Répondre **toujours en français**.

Ce skill sert à **constater** un problème, puis à **modifier le site** quand la correction est sûre. Il ne publie pas tout seul.

## Quand l'utiliser

- « Vérifie le site », « il y a un problème », « la page ne s'ouvre pas », « l'image est cassée ».
- Après une réouverture, un nouvel article, ou une correction HTML.
- Avant de proposer une preview, et encore après un push, pour le lien public.
- Si `Home.html`, une page nation, `Articles.html` ou `Inuits.html` semble fermée.

## Contrôle — toujours commencer ici

Depuis la racine du dépôt :

```
python3 .cursor/skills/verification-site/scripts/verifier-site.py
python3 .cursor/skills/verification-site/scripts/verifier-site.py --public
```

Le premier contrôle le dépôt. `--public` contrôle aussi GitHub Pages :

- https://socrate83.github.io/premieres-nations-quebec/Home.html
- https://socrate83.github.io/premieres-nations-quebec/Articles.html
- https://socrate83.github.io/premieres-nations-quebec/Inuits.html
- le dernier article du catalogue

Lire le rapport en entier. Une ligne `ERREUR` bloque. Une ligne `AVIS` se signale sans bloquer : traduction EN/ES manquante, ou trou de numérotation déjà connu (par exemple #85 tant que cet article n'est pas publié).

Détail des contrôles : [references/controles.md](references/controles.md).

## Si le script trouve un problème

1. Relancer avec correction locale :

```
python3 .cursor/skills/verification-site/scripts/verifier-site.py --corriger
```

2. Relire les lignes `CORRIGÉ`. Ouvrir chaque fichier modifié.
3. Relancer le contrôle sans `--corriger`. Les erreurs restantes demandent une correction manuelle.
4. Corriger à la main seulement ce que le script ne peut pas faire :
   - image absente partout dans le dépôt : ne pas inventer d'image, ne pas remettre une URL Base44. Le signaler à Jean-Claude.
   - traduction manquante : ne pas lancer `build-article-translations.mjs` sauf demande explicite.
   - texte, titre, ou mise en page : reprendre le gabarit des articles récents.
5. Preview locale (`python3 -m http.server 8000`) des pages touchées.
6. Ne pas pousser le contenu du site sans « OK, publie » ou « OK pour publier ».
7. Après publication, relancer `--public` et donner le lien vérifié.

`--corriger` ne fait que des réparations déterministes :

- page portail ou article remplacé par « Site inaccessible », rétabli depuis `pages/` ou depuis la dernière version ouverte dans git ;
- article du catalogue présent dans `pages/` mais absent de la racine ;
- catalogue `pages/blog-serie-articles.json` réaligné sur la racine ;
- chemin `../assets/` resté sur une page racine ;
- image introuvable dont le même nom de fichier existe une seule fois ailleurs dans le dépôt ;
- compteur d'articles en retard sur `stats.articlesNumbered`.

Il n'invente pas de fichier image, ne traduit pas, et ne pousse pas vers `main`.

## Ce qu'il faut dire à Jean-Claude

- Ce qui a été vérifié, en local et en public.
- Chaque erreur, avec le fichier ou le lien.
- Ce qui a été modifié.
- Ce qui reste cassé et pourquoi (fichier image absent, traduction absente).
- Le lien public seulement après publication autorisée.

Dire **Inuit** / **les Inuit**. Le fichier d'URL reste `Inuits.html`.

# Contrôles du site

Script : `python3 .cursor/skills/verification-site/scripts/verifier-site.py`

## Nouvel article

Après l'ajout, puis encore avant la mise en ligne :

```
python3 .cursor/skills/verification-site/scripts/verifier-site.py --article NOM.html
```

`--article` vérifie le portail, le catalogue, le compteur, puis l'article : fichier racine, images, chemins, Base44, présence dans `Articles.html`, traductions EN et ES. Les images manquantes d'anciennes pages s'affichent en `SITE` et ne bloquent pas ce contrôle. Après publication, ajouter `--public` pour le lien de l'article.

## Erreurs

| Contrôle | Échec |
| --- | --- |
| Portail | `Home.html`, nations, `Inuits.html`, `Articles.html`, `Videos.html`, `Audio.html` absents, trop courts, ou titrés « Site inaccessible » |
| Catalogue | JSON illisible, article listé sans fichier, fichier racine absent ou fermé |
| Compteur | `stats.articlesNumbered` différent du dernier numéro, ou libellé `1–N` absent de `Home.html`, `Articles.html`, `locales/fr.json`, `en.json`, `es.json` |
| Index | un fichier du catalogue manque dans `Articles.html` |
| Images | `src` ou `href` local vers une image absente. Une source `pages/*.html` est aussi lue comme si elle était à la racine, parce que le déploiement la copie là. |
| Chemins | une page `*.html` à la racine pointe encore vers `../style.css`, `../Articles.html`, etc. alors que le fichier est à la racine |
| Base44 | `base44.com` ou `base44.app` encore présent dans une page HTML |
| Catalogue double | `pages/blog-serie-articles.json` différent de la racine |
| Public (`--public`) | page portail ou dernier article en HTTP autre que 200, page encore fermée, image du dernier article inaccessible |

## Avertissements

- Numéro absent du catalogue alors que le fichier n'est pas publié.
- Corps d'article sans traduction EN/ES complète.

## Corrections sûres (`--corriger`)

Le script réécrit le dépôt local, puis recontrôle. Il ne commit pas et ne pousse pas.

- page portail ou article fermé, rétabli depuis `pages/` ou depuis git ;
- article du catalogue recopié depuis `pages/` vers la racine ;
- catalogue `pages/` réaligné sur la racine ;
- chemin `../` d'une page racine ramené au fichier qui existe à la racine ;
- image dont le même nom existe une seule fois ailleurs dans le dépôt ;
- compteur d'articles resynchronisé.

Il refuse d'inventer une image. Si le fichier n'existe nulle part, l'erreur reste et Jean-Claude doit fournir le visuel ou accepter de retirer la balise.

## Après correction

1. Relancer le script sans `--corriger`.
2. Preview locale des pages modifiées.
3. Attendre « OK, publie ».
4. Après le push, `--public` puis le lien GitHub Pages.

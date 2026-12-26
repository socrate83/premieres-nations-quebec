# Nations autochtones du Québec — index du site

Source de vérité pour les noms, territoires et pages. Relire le fichier source avant de citer un chiffre.

Article de synthèse : `article63.html`  
https://socrate83.github.io/premieres-nations-quebec/article63.html

## Les 11 nations du projet

Le site d'accueil présente **11 Premières Nations + les Inuit**. L'article #63 précise que le Québec reconnaît **11 nations autochtones** : **10 Premières Nations et les Inuit**. Dans un texte nouveau, garder cette distinction.

| Nation (FR) | Nom dans la langue | Territoire principal (article #63) | Page | Fichiers dépôt |
| --- | --- | --- | --- | --- |
| Abénaquis | Wôbanakiak | Estrie, Beauce, Bécancour | `Abenaquis.html` | `Abenaquis.jsx`, `locales/nations-bodies/abenaquis.json` |
| Algonquins | Anishinaabeg | Outaouais, Laurentides | `Algonquins.html` | `Algonquins.jsx`, `locales/nations-bodies/algonquins.json` |
| Atikamekw | Atikamekw Nehirowisiwok | Haute-Mauricie, Lanaudière | `Atikamekw.html` | `Atikamekw.jsx`, `locales/nations-bodies/atikamekw.json` |
| Cris | Eeyou / Iyiyuu | Baie-James, Nord-du-Québec | `Cris.html` | `Cris.jsx`, `locales/nations-bodies/cris.json` |
| Hurons-Wendat | Wendat | Wendake (région de Québec) | `HuronsWendat.html` | `HuronsWendat.jsx`, `locales/nations-bodies/huronswendat.json` |
| Innus | Innu | Côte-Nord, Saguenay–Lac-Saint-Jean | `Innus.html` | `Innus.jsx`, `locales/nations-bodies/innus.json` |
| Malécites | Wolastoqiyik | Bas-Saint-Laurent | `Malecites.html` | `Malecites.jsx`, `locales/nations-bodies/malecites.json` |
| Micmacs | Mi'kmaq | Gaspésie | `Micmacs.html` | `Micmacs.jsx`, `locales/nations-bodies/micmacs.json` |
| Mohawks | Kanien'kehá:ka | Kahnawake, Kanesatake | `Mohawks.html` | `Mohawks.jsx`, `locales/nations-bodies/mohawks.json` |
| Naskapis | Naskapi | Grand Nord, Schefferville | `Naskapis.html` | `Naskapis.jsx`, `locales/nations-bodies/naskapis.json` |
| Inuit | Inuit | Nunavik | `Inuits.html` | `Inuits.jsx`, `locales/nations-bodies/inuit.json` |

Familles linguistiques souvent citées par le site : algonquienne (la plupart des Premières Nations), iroquoienne (Hurons-Wendat, Mohawks), inuit (inuktitut).

## Pages publiques

Base : `https://socrate83.github.io/premieres-nations-quebec/`

- Accueil : `Home.html`
- Nations : `Home.html#nations`
- Inuit : `Inuits.html`
- Articles : `Articles.html`

Métadonnées FR/EN/ES des cartes et des titres : `locales/nations.json`.

## Si la page nation affiche « Site inaccessible »

1. Lire le JSX de la nation (contenu français de référence).
2. Lire `locales/nations.json` et `locales/nations-bodies/{id}.json`.
3. Compléter avec l'article #63 et les articles thématiques du catalogue.
4. Donner le lien public de l'article le plus proche, et dire clairement l'état de la page nation.

## Articles souvent utiles

| Sujet | Fichier |
| --- | --- |
| Portrait des 11 nations | `article63.html` |
| Langues | `12-langues-autochtones.html`, `article64.html` |
| Aujourd'hui | `17-premieres-nations-aujourdhui.html`, `article70.html` |
| Pensionnats | `PensionnatsIndiens.html` |
| Famille | `famille-premieres-nations.html` |
| Chasse (#76) | `76-les-outils-de-chasse.html` |
| Pêche (#77) | `77-les-techniques-de-peche.html` |
| Habits (#81) | `81-les-habits-des-premieres-nations.html` |

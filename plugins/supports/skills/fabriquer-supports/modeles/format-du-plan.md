# Format du plan JSON et tableaux

Le plan décrit le support : la commande ajoute seule la couverture, le sommaire, les séparateurs
et la page de fin que prévoit le modèle (voir `reference/charte.md`).

## Structure

```json
{
  "titre": "Titre du support",
  "couverture": {"sous_titre": "Une ligne", "image": false},
  "chapitres": [
    {"titre": "Chapitre 1",
     "slides": [
       {"gabarit": "chiffres-cles", "titre": "Le titre porte la conclusion de la slide",
        "sur_titre": "Nom du dossier", "contenu": {"…": "…"}, "sources": ["Étude interne, 2026"]}
     ]}
  ]
}
```

Les slides se rangent sous `chapitres[].slides`, jamais à la racine. Le `titre` du support s'écrit
à la racine du plan, pas dans `couverture` : sans lui, le plan est refusé.

## Clés du plan

| Clé | Effet |
|---|---|
| `titre` | Titre de la couverture et nom du document. Obligatoire |
| `couverture` | `sous_titre`, `mention` (date, auteur : seulement si l'utilisateur les a donnés), `image` (chemin d'un fichier fourni, ou `false`). Un niveau de confidentialité dans la mention fait refuser le plan, sauf `"formes_assumees": ["confidentialite"]` quand l'utilisateur l'a demandé |
| `chapitres` | Liste de `{"titre", "slides"}`. Le sommaire apparaît à partir de trois chapitres |
| `"structure": "plate"` | Retire sommaire et séparateurs, pour un support court |
| `"sans_structure": true` | Ne produit que le contenu : une slide seule, ou à insérer dans un autre support |
| `titre_agenda` | Remplace le titre du sommaire |
| `fin` | Textes de la page de fin, quand le modèle en prévoit (clés données dans `reference/charte.md`) |
| `"destination": "lecture"` ou `"projection"` | Règle le seuil de remplissage des slides |
| `auteur` | Auteur inscrit dans les propriétés du fichier |
| `"donnees_fictives": true` | Marque la couverture et chaque slide de contenu. C'est la seule façon de marquer un support fictif : un plan qui l'écrit à la main est refusé. Pour un exemple fictif isolé dans un support réel : `"formes_assumees": ["fictif-partiel"]` |
| `"langue": "en"` | Support en anglais : les libellés que le skill écrit lui-même passent en anglais. Tout le plan s'écrit alors en anglais, montants compris (« €61,500 »). Défaut : `"fr"` |
| `formes_assumees` | Assume un choix que la commande refuserait : `"repetition:<gabarit>"`, `"confidentialite"`, `"fictif-partiel"`. Seulement à la demande de l'utilisateur |
| `maigres_assumees` | Numéros des slides volontairement aérées |

## Clés d'une slide

| Clé | Effet |
|---|---|
| `gabarit`, `contenu` | Une slide à gabarit : `reference/gabarits.md` donne le contenu attendu de chacun |
| `titre` | Obligatoire. Il porte la conclusion de la slide |
| `sur_titre` | Repère court : nom du dossier, du chapitre |
| `sources` | Chaînes, ou `{"libelle", "url"}` : rendues en hyperliens sous la slide |
| `"masquee": true` | Slide masquée dans PowerPoint, pour porter le détail en annexe. PowerPoint compte les slides masquées dans sa numérotation |
| `progression`, `bandeau`, `tampon` | Procédés communs des slides à gabarit : `reference/gabarits.md` |
| `"natif"` | Force ou refuse l'objet PowerPoint natif d'un gabarit qui en a un |
| `schema` | Chemin d'un schéma écrit avec les primitives du moteur : `reference/redaction-svg.md`. `message` y ajoute une phrase de synthèse sous le schéma |
| `recette` | `{"nom", "arguments", "hauteur"}` : un schéma composé par le moteur, sans script. Recettes admises : `acteurs_flux`, `barres`, `proportions`, `chiffres`, `chaine_etapes`, `etapes_cartes`, `chevrons`, `losanges`, `grille_cartes`, `duo_cartes`, `opposition`, `liste_numerotee`, `grille_blocs`, `matrice_cases`, `citation`. Paramètres : `reference/moteur-recettes.md` |
| `tableau` | Un tableau PowerPoint : voir plus bas |
| `externe` | `{"fichier", "slide"}` : greffe telle quelle une slide d'un autre `.pptx`. Le fichier doit venir du même modèle : format de page et thème sont comparés ; `"charte_differente": "assumee"` passe outre. Pour trouver le numéro de slide : `python $SKILL/scripts/importer_slides.py inventaire <fichier>` |

Ce skill ne produit pas de slides commerciales : les clés `chiffrage`, `phase` et `pattern`
commerciaux, et les gabarits de références de mission font refuser le plan.

## Tableaux

Pour un comparatif ou une grille au-delà de ce que `tableau-donnees` accepte (8 lignes, 6
colonnes), poser un tableau. Ne jamais appliquer un style de tableau Office : la commande pose une
mise en forme construite sur les couleurs de la charte.

```json
{"titre": "Le pilote ciblé est le seul scénario qui tienne le délai",
 "tableau": {
   "donnees": [["Critère", "A - Statu quo", "B - Pilote ciblé", "C - Déploiement large"],
               ["Délai de premier gain", "-", "4 mois", "9 mois"],
               ["Verdict", "Écarté", "Recommandé", "Prématuré"]],
   "variante": "lignes",
   "lignes_accentuees": [2],
   "legende": "La ligne mise en avant est celle qui a décidé de l'arbitrage.",
   "alignements": ["gauche", "droite", "droite", "droite"],
   "largeurs": [1.5, 1, 1, 1]}}
```

| Variante | Rendu | Quand l'employer |
|---|---|---|
| `lignes` (défaut) | Filets horizontaux seuls, aucun aplat | Le défaut |
| `bandes` | En-tête plein dans la couleur principale, lignes alternées gris clair | Comparatifs à en-tête lourd |
| `grille` | Corps gris, jours blancs entre les cellules | Quand chaque case doit se lire isolément |
| `dense` | Comme `bandes`, en 11 pt | Au-delà de dix lignes |

- La première ligne de `donnees` est l'en-tête (`"entete": false` pour une simple liste).
- `lignes_accentuees` met en avant les lignes qui portent la conclusion (index à partir de 0,
  en-tête comprise). **Toute accentuation exige `legende`** : sans elle, la commande lève une erreur.
- `alignements` par colonne : les nombres à droite, les libellés à gauche.
- `largeurs` : proportions relatives.
- Les statuts ne se traitent pas par un fond de cellule coloré.
- Trois contrôles se déclenchent : hauteur insuffisante, colonne trop étroite pour son contenu, et
  passage sous le plancher de 12 pt. Le second est le plus fréquent : raccourcir les libellés.

Saisir les textes accentués normalement : le plan est lu en UTF-8. Un support sans accents vient
du plan, pas de la commande.

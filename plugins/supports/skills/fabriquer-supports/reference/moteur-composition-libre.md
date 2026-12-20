# Composition libre en formes natives

Le troisieme mode de generation. Les deux premiers reprennent le template —
`add_slide` sur un layout structurel, clonage d'un pattern de contenu. Celui-ci ne
reprend que le **masque** : une slide `Headline only` (layout 5), qui conserve la
police et la couleur de titre, les deux sur-titres et la pagination, puis un schema
dessine en **formes PowerPoint natives**.

Natives, pas une image : le consultant qui reprend le support peut deplacer une
boite, corriger un libelle, changer une couleur. C'est ce qui separe ce mode d'un
PNG colle sur une slide.

## Quand l'employer

Des que le besoin sort des quatre patterns retenus, ou qu'il en deborde. Les trois
declencheurs sont detailles dans le SKILL.md ; en resume : le besoin n'est pas au
catalogue, le texte ne tient pas dans les budgets du pattern, ou le nombre d'items
depasse sa plage. Forcer un pattern hors de son domaine produit toujours moins bien
que composer.

## Prerequis

`cairosvg` n'est pas installe par defaut dans le conteneur : sans lui, la premiere
ecriture de schema echoue sur `ModuleNotFoundError`. A installer avant tout :

```bash
pip install cairosvg --break-system-packages
```

Il ne sert qu'au PNG de controle. Le depot en formes natives n'en depend pas.

## La chaine

```bash
# 1. Le schema est un script Python qui assemble des primitives et produit un SVG
python <charte>/scripts/generer.py exemples/frise_six_jalons     # -> .svg et .png de controle

# 2. Controle visuel du PNG : chevauchements, debordements, equilibre

# 3. Pose en formes natives sur une slide
python <charte>/scripts/generer.py composer exemples/frise-six-jalons.svg \
    --ancrage centre -t "Six jalons structurent la trajectoire" -o schema.pptx

# 4. Porte de livraison, comme pour tout support
python <charte>/scripts/generer.py verifier schema.pptx
```

Le PNG existe pour etre regarde. Un schema se corrige a l'oeil, pas au raisonnement :
c'est la seule facon de voir un chevauchement ou un desequilibre.

## Aide-memoire

`reference/aide-memoire-composition.md` liste toutes les fonctions appelables, leurs
parametres et ce qu'elles rendent. Il est genere depuis le code par
`scripts/aide_memoire.py` : le relancer apres toute modification de `commun.py` ou de
`recettes.py`.

## Le systeme graphique

`scripts/composition/commun.py` porte les primitives : `zone`, `boite`, `fleche`,
`legende`, `source`, `logo`, plus la palette.

**La couleur encode le sens, jamais l'editeur.** Une juridiction, la nature d'un
flux, un statut. Le trait aussi : plein pour la donnee metier, tirets pour la
politique et la telemetrie, pointilles pour les journaux. Pour opposer deux
positions, ambre foncé et vert sombre — jamais rouge et vert purs, illisibles pour
un daltonien et hors charte.

| Constante | Usage |
|---|---|
| `MARQUE` | Couleur de la charte, accent principal |
| `ENCRE` | Texte de titre de boite |
| `GRIS_TEXTE` | Texte courant |
| `ACCENT` | Accent de la charte, sous les 5 % de la slide |
| `ZONE_CLIENT` / `ZONE_US` / `ZONE_CSP` | Fonds de zone : perimetre client, juridiction americaine, fournisseur cloud |

Ce paquet n'embarque aucun logo d'editeur. `commun.logo` lit le fichier fourni par
l'utilisateur dans le dossier `LOGOS_CHARTE` (ou `assets/logos` du skill).

## Regles verifiees

- **Le schema ne porte ni titre, ni sous-titre, ni ligne de source.** La slide les
  porte, avec la police et la couleur de la charte. `svg2pptx` ignore d'ailleurs
  tout texte au-dessus de `y=80`.
- **Les `<defs>` du SVG sont ignores.** Ils portent les pointes de fleche : les
  parcourir creerait des chevrons parasites au milieu du schema.
- **Le retour a la ligne reste actif et la boite est dimensionnee au texte.** Sans
  retour a la ligne, une zone de texte PowerPoint grandit autour de son centre.
- **`--ancrage centre` pour un schema large et plat.** Une frise mise a l'echelle sur
  la largeur laisse sinon un grand vide sous elle.
- **Les sources se posent en hyperliens**, pas en texte mort : `composer.py` accepte
  `{"libelle": ..., "url": ...}` et les rend cliquables. La cle `sources` vaut
  desormais pour les trois modes, pas seulement en composition libre.
- **Degrades, polygones pleins et rotations** sont traduits depuis septembre 2026.
  Un `<rect>` qui porte `data-degrade="1D5BC2,4A7CCE,1F8155"` et `data-angle="20"`
  recoit un `gradFill` natif — une forme au lieu des trente rectangles juxtaposes
  qu'employaient les premieres recettes. Un `<polygon>` est depose en freeform
  native, ce qui rend les chevrons (`chevrons()`) et les losanges (`losanges()`)
  du fonds de reference reproductibles. `data-rotation` incline une forme, en
  degres horaires ; les `transform="rotate(...)"` du SVG restent, eux, ignores.
- **Un trajet coude s'ecrit avec `polyligne()`**, pas en `<path>` a la main : un
  chemin redige directement oubliait son `marker-end` et arrivait sans pointe.
  Les segments courbes n'ont pas d'equivalent en connecteur natif — `svg2pptx` les
  signale et les ignore plutot que de les redresser en silence.

## Controle de mise a l'echelle

`composer.surface_utilisee(slide)` rend la part de la zone de contenu couverte par le
schema. En dessous de 40 %, verifier : c'est presque toujours un probleme d'echelle
ou un schema trop maigre pour une slide entiere. Une frise plate tourne autour de
40-50 %, un schema d'architecture au-dela de 70 %.

## Depuis un plan

`build_deck.py` reconnait la cle `schema` dans une entree de plan :

```json
{"titre": "Six jalons structurent la trajectoire",
 "schema": "assets/exemples/frise-six-jalons.png",
 "ancrage": "centre",
 "sources": [{"libelle": "AI Act, article 50",
              "url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj"}]}
```

Ni `pattern` ni `layout` : la presence de `schema` suffit a basculer sur le layout
titre seul.


## Ce que le convertisseur garantit depuis le 19/09/2026

- **Interligne exact.** `svg2pptx` pose `a:spcPts` egal a l'interligne du SVG. Avant,
  un multiple (`1.3`) valait 1,3 x la hauteur naturelle de la police, soit 1,56 em :
  tout bloc de trois lignes ou plus debordait de son cadre au rendu PPTX alors que
  l'apercu SVG etait propre. C'etait la cause commune des sept rapports.
- **Paragraphes et puces.** Un `<tspan data-para="1">` ouvre un paragraphe ; les tspan
  suivants le continuent. `data-puces="#hex"` pose une puce native, `data-retrait`,
  `data-espace`, `data-taille-puce` la reglent. Un element `data-apercu="1"` n'est pas
  depose (cercles de puce de l'apercu).
- **Fond perdu.** `fond_perdu: true` dans le plan, ou un `<rect data-cadre="canevas">`
  (pose par `panneau_fond_perdu`), cale le viewBox entier sur la zone : x = 0 touche le
  bord. Le canevas doit avoir le rapport de la zone, sinon le journal le dit.
- **Echelle.** Un schema reduit sous 0,95 de l'echelle nominale fait passer ses textes
  sous le plancher : le journal dit s'il faut le resserrer en largeur ou en hauteur, avec la taille admise.
- **Libelles des trajets.** `fleche()` et `polyligne()` placent seuls leur libelle (au-dessus d'un segment
  horizontal, a cote d'un segment vertical, sur le plus long segment d'un trajet coude). `dx` et `dy` le decalent
  de la meme facon dans les deux : `dy=24` le passe sous le trait, `dx` negatif le met a gauche d'un trait vertical.
- **Titre de zone.** `zone()` avertit quand son titre est plus large qu'elle : l'elargir ou raccourcir le titre.
  Son `style` se nomme : "neutre", "de la couleur principale", "ambre" ou "vert". Un trait : "plein", "tirets" ou "points".
- **Libelle barre.** Le controle de rendu signale un libelle traverse par un trait (les traits pales d'une grille
  de graphique ne comptent pas) : le decaler avec `dx`, `dy`, ou le raccourcir.
- **Texte alternatif.** Les images posees par `picto()` et `logo()` portent une
  description (`descr`) lue par les lecteurs d'ecran.
- **Titre long.** Deux lignes de titre tiennent au-dessus de la zone par defaut ; a
  partir de trois, `composer` abaisse la zone de 0,4 po par ligne et le journal invite
  a raccourcir.
- **Chemins.** `schema` se resout depuis le dossier du plan, puis le repertoire courant,
  puis la racine du skill : persister plan et schemas ensemble dans `outputs/`.

# Recettes de composition libre

Sept formes prêtes a l'emploi, dans `scripts/composition/recettes.py`. Elles
remplacent les patterns retires du catalogue en aout 2026.

**Pourquoi elles existent.** Trois sessions de production ont montre que les
patterns de contenu etaient sur-utilises — neuf slides sur quinze dans chacune —
et rendaient mal : blocs de meme poids la ou le titre annonce une hierarchie,
budgets de caracteres qui forcent a raccourcir le message, pictogrammes
decoratifs herites au hasard. La regle de bascule etait ecrite mais rien ne
l'appliquait. Retirer les patterns ne suffisait pas : si composer est plus lent
que cloner, on retombe sur des slides bâclees. Ces recettes suppriment cet ecart.

**Elles n'ont pas de maximum.** C'est tout leur interet face aux patterns qu'elles
remplacent : plus de plage a respecter, plus de cle `items`, plus de cadres
fantomes quand on reduit.

## Les sept recettes

| Recette | Ce qu'elle rend | Remplace |
|---|---|---|
| `grille_blocs` | n blocs titre + description, encadres ou au filet | 39, 43 |
| `liste_numerotee` | items numerotes, une ou deux colonnes | 57, 65 |
| `opposition` | deux colonnes opposees, en-tetes pleins | 60, 61, 72, 73 |
| `chaine_etapes` | etapes reliees par des fleches | 15, 62, 68 |
| `barres` | barres horizontales de comparaison | 33, 35 |
| `proportions` | anneaux de pourcentage | 30 |
| `chiffres` | chiffres cles au filet vertical | 21, 31, 36, 66 |

## Usage

```python
from composition.commun import ecrire, svg
from composition.recettes import grille_blocs

corps = grille_blocs([
    ("Identité", ["Chaque agent porte une identité", "vérifiable dans le tenant."]),
    ("Sponsor",  ["Un humain nommé répond", "de chaque agent déployé."]),
], colonnes=2, hauteur=380)

ecrire("mon-schema", svg(1280, 600, corps))
```

Puis la pose sur une slide, comme tout schema :

```bash
python <charte>/scripts/generer.py composer mon-schema.svg -t "Titre qui porte la conclusion"
```

`scripts/exemples/recettes_demo.py` (moteur ; `generer.py exemples/recettes_demo`) produit un SVG par recette : c'est le banc
d'essai a relire apres toute modification de `recettes.py`.

**Les fichiers de `scripts/exemples/` ne sont jamais du contenu de production.** Ils
illustrent une forme, pas un propos. Un schema destine a un support vit dans
`scripts/schemas/`, avec les donnees de ce support. Pointer une demo depuis un plan
produit une slide qui se contredit — un titre annoncant quatre piliers au-dessus des
six blocs de la demo, cas reellement survenu.

## Regles a respecter

- **Ne pas rappeler `marqueurs()` dans le corps.** `svg()` pose deja les pointes
  de fleche dans `<defs>`, que `svg2pptx` ignore a dessein. Les ajouter au corps
  fait apparaitre des chevrons parasites en haut a gauche de la slide.
- **Ne rien ecrire au-dessus de `MARGE_HAUTE`** (80 px). `svg2pptx` ignore ce
  texte : la slide porte deja son titre. Les recettes le respectent par
  construction ; un schema ecrit a la main doit y penser. Depuis aout 2026,
  `composer.py` signale les textes ecartes au lieu de les perdre en silence.
- **Le pictogramme est un defaut, pas une decoration.** Aucune recette n'en pose.
  N'en ajouter un que s'il porte du sens et qu'il vient de `assets/pictograms/`.
- **Toute accentuation porte sa cle de lecture.** Un bloc, une ligne ou une barre
  mis en avant sans legende est indechiffrable — retour direct de session. Soit la
  slide dit ce que l'accent signifie, soit l'accent est retire. Sur un tableau,
  `build_deck.py` l'impose : `lignes_accentuees` sans `legende` leve une erreur.
- **Occuper la zone.** `ZONE` reprend le rapport largeur/hauteur de la zone de
  contenu d'une slide (2,236). Un schema plus plat est mis a l'echelle sur la
  largeur et laisse le reste vide. `grille_blocs` remplit la hauteur et centre le
  texte dans chaque boite ; `liste_numerotee` deduit son interligne de la hauteur
  disponible. `composer.py` centre les schemas verticalement par defaut.
- **Respecter le plancher typographique.** Un schema de 1200 px de large est mis a
  l'echelle sur 12,41 pouces : 1 px vaut 0,74 pt une fois depose. Les 12 pt de la
  charte correspondent donc a **17 px** (`PLANCHER_PX`). Ecrire en 13 px produit du
  9,6 pt, lisible a l'ecran et illisible en projection. Les recettes emploient
  `TITRE_PX` (23) et `CORPS_PX` (18) ; `commun.points(px)` donne l'equivalent en
  points.
- **Verifier le contraste.** Le gris de texte des recettes (`GRIS_TEXTE`,
  rôle `gris_texte`) tient largement ; tout gris plus clair est a mesurer. Un texte a
  2,87:1 reste lisible a l'ecran et disparait en projection.

## Choisir une recette

| Le titre annonce… | Recette |
|---|---|
| Une enumeration sans ordre | `grille_blocs` |
| Une sequence d'actions ou de decisions | `liste_numerotee` |
| Un contraste, un perimetre, un avant/apres | `opposition` |
| Un enchainement avec dependance | `chaine_etapes` |
| Une comparaison de grandeurs | `barres` |
| Une part d'un tout | `proportions` |
| Des ordres de grandeur a retenir | `chiffres` |

Une frise **datee** reste au pattern 16 tant qu'il y a quatre jalons. Au-dela,
composer un axe a l'echelle du temps : l'espacement porte alors de l'information,
ce qu'aucune recette generique ne fait.


## Recettes ajoutees le 18/09/2026 (verdict 11 : les procedes des favoris)

| Recette | Ce qu'elle rend | Favori d'origine |
|---|---|---|
| `matrice_cases(lignes, colonnes, takeaway=...)` | Cas d'usage x colonnes, une carte par cellule avec pastille de statut (`oui`, `non`, `partiel`), en-tetes sombres a pictogramme, bandeau « Key takeaway » | slide 20 |
| `matrice_en_tetes_degrade(en_tetes, lignes, bande=..., logos=...)` | En-tetes en chevrons degrades vert sombre -> de la couleur principale -> bleu, libelles de ligne de la couleur principale, filets pointilles, bande de chevrons et rangee de logos par colonne | slide 9 |
| `panneau_fond_perdu(cote, largeur, titre, lignes)` | Aplat degrade qui touche le bord de la slide ; s'emploie avec `"zone": [0, 1.1, 13.333, 6.4]` dans le plan (verdict 10) | slides 5, 11, 14, 17 |
| `capture_encadree(chemin, x, y, largeur, legende)` | Image fournie, cadre arrondi, ombre, legende ; hauteur au ratio de l'image | slides 12, 18 |
| `citation(texte, auteur)` | Guillemets du fonds (image111), texte en grand replie, auteur, panneau clair incline | slide 5 |

Trois mecanismes nouveaux dans les primitives, dont toutes les recettes profitent :
`_replier()` coupe un texte comme PowerPoint le fera dans sa boite (fini les
« debordement probable » sur les cellules) ; `_bloc(..., centre_vertical=y)` centre un bloc
replie sur une ordonnee ; les formes gardent l'ordre du SVG et seuls les textes sont
tries en ordre de lecture (une ombre dessinee avant sa carte reste dessous).


## Catalogue courant (genere depuis `recettes.CATALOGUE`, 19/09/2026)

Vingt-trois recettes et primitives. Cette liste est la reference ; les mentions
« sept recettes » plus haut datent de la premiere version.

| Recette | Usage |
|---|---|
| `grille_blocs` | n blocs titre + description (remplace 39, 43) |
| `liste_numerotee` | liste d'items numerotes (remplace 57, 65) |
| `opposition` | deux colonnes opposees (remplace 60, 61, 72, 73) |
| `chaine_etapes` | etapes reliees par des fleches (remplace 15, 62, 68) |
| `barres` | barres horizontales de comparaison (remplace 33, 35) |
| `proportions` | anneaux de pourcentage (remplace 30) |
| `chiffres` | chiffres cles alignes (remplace 21, 31, 36, 66) |
| `puces` | liste a puces en UNE zone de texte, puces natives (primitive) |
| `texte_en_boite` | texte contraint a une boite, taille descendue au plancher, avertit (primitive) |
| `grille_cartes` | grille de cartes a pictogramme — variante par defaut de grille_blocs (regle 9) |
| `duo_cartes` | opposition en deux cartes a en-tete plein et pictogramme |
| `etapes_cartes` | liste numerotee en cartes, pastille pleine |
| `chevrons` | processus en chevrons (formes natives) |
| `losanges` | options en losanges |
| `bandeau` | bandeau de section (primitive) |
| `panneau` | panneau de profondeur gris chaud (primitive) |
| `carte` | carte blanche a filet d'accent (primitive) |
| `matrice_cases` | matrice cas d'usage x colonnes a pastilles de statut, key takeaway (favoris 20) |
| `matrice_en_tetes_degrade` | matrice a en-tetes chevrons degrades, bande basse, logos (favoris 9) |
| `panneau_fond_perdu` | aplat degrade a fond perdu, avec zone etendue (favoris 5, 11, 14, 17) |
| `capture_encadree` | capture d'ecran fournie, encadree et legendee (favoris 12, 18) |
| `citation` | citation pleine page avec guillemets du fonds (favoris 5) |
| `legende_statuts` | ligne de lecture des pastilles oui / partiel / non (primitive) |

Regles communes depuis le 19/09/2026 :

- toute taille de texte passe par `commun.px_min()` : aucune recette n'ecrit sous le
  plancher de la destination (17 px en projection, 13 en lecture) ;
- le repli des textes se mesure sur les metriques de Carlito (`commun.replier`),
  majore de 8 % : l'apercu SVG et la slide rendue concordent a la ligne pres ;
- `carte`, `duo_cartes`, `opposition`, `chiffres`, `panneau_fond_perdu`, `boite`
  partent de `CORPS_PX` (18 px) et descendent jusqu'au plancher si le texte ne
  tient pas, puis deposent un avertissement que `build_deck` remonte au journal ;
- les listes sont des puces natives (`puces`), les arguments d'une carte des
  paragraphes distincts ;
- `chiffres` empile valeur / libelle / filet / lignes sur des hauteurs reelles et
  centre la pile ; les grands chiffres sont mesures avec la police ;
- `matrice_cases` pose une `legende_statuts` sous la matrice des qu'un statut est
  employe, et son bandeau bas s'appelle « À retenir » (`libelle_takeaway`) — preferer
  la cle `message` du plan ; couleurs des pastilles : vert sombre, ambre fonce, rouge
  sombre, glyphe blanc, jamais les teintes pures ;
- `matrice_en_tetes_degrade` : en-tetes uniformes par defaut (la couleur encode une
  information, jamais la position) ; `couleurs_en_tetes` / `couleurs_bande` pour un
  degrade voulu, avec legende ; logos repartis en fentes, `legendes_logos=True` sous
  les icones sans nom ; `retour_geometrie=True` rend `(svg, y_fin)` ;
- `panneau_fond_perdu` : `accroche` verte facultative, corps calcule ; s'emploie avec
  `"fond_perdu": true` et un canevas au rapport de la zone (`canevas_fond_perdu(zone)`) ;
- `citation` : texte exact et source, replie sur les metriques ; jamais une
  reformulation entre guillemets ;
- `courbe(p0, c1, c2, p1)` (commun) : Bezier avec pointe native, pour une courbe de
  cout ou d'adoption ;
- un canevas 1280 x 660 avec la cle `message` est reduit de 15 % : prendre
  `commun.CANEVAS_AVEC_MESSAGE` (1280 x 500) ; le journal le rappelle.

Recettes demandees une seule fois dans les tests et **non ajoutees** (escalier,
eventail, paires, barres logarithmiques, colonnes chiffrees, chevrons horizontaux,
cartes de decision, zones d'architecture) : se composent avec `panneau`, `carte`,
`puces`, `texte_en_boite`, `fleche`, `courbe`. Elles entreront au catalogue si le
besoin revient.

## Acteurs et flux (`acteurs_flux`, ajoutée le 07/12/2026)

Trois à cinq acteurs autour d'un acteur central, reliés par des flux nommés. La recette place les boîtes et trace
les flèches : aucune coordonnée à écrire. À choisir pour montrer qui échange quoi avec qui (un dispositif de
financement, une chaîne de validation, un circuit de données entre organisations).

```json
{"titre": "…", "recette": {"nom": "acteurs_flux", "arguments": {
  "acteurs": {
   "centre": {"nom": "…", "lignes": ["…", "…"]},
   "haut": {"nom": "…", "lignes": ["…"]},
   "gauche": {"nom": "…", "lignes": ["…", "…"]},
   "droite": {"nom": "…", "lignes": ["…", "…"]},
   "bas": {"nom": "…", "lignes": ["…"]}},
  "flux": [
   {"de": "haut", "vers": "centre", "label": "…"},
   {"de": "centre", "vers": "gauche", "label": "…", "nature": "suivi"},
   {"de": "haut", "vers": "droite", "label": "…"}],
  "legendes": ["Flux principal", "Suivi et information"]}}}
```

| Argument | Règle |
|---|---|
| `acteurs` | 3 à 5, par place : `centre` (obligatoire, celui par qui passent les flux), `haut`, `gauche`, `droite`, `bas`. `nom` : 24 caractères, sur une ligne. `lignes` : 2 lignes de 30 caractères en haut et en bas, 4 lignes de 28 caractères au centre et sur les côtés (une ligne plus longue se replie et compte pour deux) |
| `flux` | `de`, `vers` (deux places), `label`, et `nature` : `principal` (trait plein, par défaut) ou `suivi` (trait fin). Deux flux au plus entre deux acteurs, un dans chaque sens |
| `flux[].label` | 18 caractères entre le centre et un côté, 28 entre le centre et le haut ou le bas, 34 sur un flux en coude (du haut ou du bas vers un côté) |
| flux impossibles | de gauche à droite ou de haut en bas sans passer par le centre : la recette refuse, car la flèche traverserait la boîte centrale |
| `legendes` | facultatif : les deux libellés de la légende, 40 caractères au total quand un acteur est en bas |

Un refus s'affiche « RECETTE REFUSÉE » avec le champ en cause. Au-delà de 5 acteurs, ou pour des flux qui ne passent
pas par un centre, écrire un `schema` en composition libre (`reference/redaction-svg.md`).

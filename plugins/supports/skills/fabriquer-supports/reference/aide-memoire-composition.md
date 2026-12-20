# Aide-mémoire de la composition libre

Généré par `python scripts/aide_memoire.py` depuis le code : ne pas l'éditer à la main.
À lire avant d'écrire un script de schéma. Tout ce qui s'appelle est listé ici : ne lis
pas le code source pour deviner un nom, une signature ou un type de retour.

Avant d'écrire un script : si le schéma montre 3 à 5 acteurs qui échangent autour d'un
acteur central, la recette `acteurs_flux` place les boîtes et les flèches depuis le plan,
sans script (`reference/moteur-recettes.md`, dernière section).

## Les huit règles qui évitent les reprises

1. **Imports.** `from composition.commun import ecrire, svg, boite, fleche, logo` et
   `from composition import recettes as r`, après avoir ajouté `scripts` à
   `sys.path`. Un nom absent des tableaux ci-dessous n'existe pas.
2. **Retours.** Une fonction rend une chaîne SVG, sauf mention « (svg, valeur) » : c'est
   alors un tuple, dont on prend `[0]` pour le SVG.
3. **Pas de texte posé à la main.** Les fonctions préfixées `_` sont internes. Pour du
   texte dans un cadre : `boite()`, `r.carte()` ou `r.texte_en_boite()`, qui replient et
   placent seuls. Un `<rect>` et un `<text>` écrits à la main finissent à cheval l'un
   sur l'autre.
4. **Matrices.** `en_tetes` ne décrit que les colonnes de valeurs. La colonne des
   libellés de ligne, à gauche, n'a pas d'en-tête : trois colonnes de valeurs, trois
   en-têtes, trois cellules par ligne. Un écart lève une erreur.
5. **Canevas.** `svg(1280, hauteur, corps)`. Rien au-dessus de `y = 80` : le dépôt
   ignore tout texte plus haut, la slide portant déjà son titre. La zone utile fait
   1200 px de large à partir de `x = 40`.
6. **Couleur.** Elle encode un sens (statut, périmètre, nature d'un flux), jamais un
   éditeur : pas de bordure à la couleur d'une marque. Un logo suffit à l'identifier.
7. **Logos.** Un logo ne se pose jamais sur un titre ou un texte. `zone(..., logo_nom=...)`
   place le logo et son titre côte à côte. Avec `r.carte()`, pose le logo au-dessus de la
   carte et fais commencer la carte plus bas, ou choisis une autre recette.
8. **Styles et libellés.** Trait d'une flèche (`style`) : `"plein"`, `"tirets"` ou `"points"`. Zone
   (`style` de `zone()`) : `"neutre"`, `"violet"`, `"ambre"` ou `"vert"`. `fleche()` et `polyligne()`
   placent seuls leur `label` : au-dessus d'un trait horizontal, à côté d'un trait vertical. `dy=24` le
   passe sous le trait, `dx` négatif à gauche d'un trait vertical. Un libellé plus large que l'espace entre
   deux zones se raccourcit (« 1 », « 2 » et une légende) plutôt qu'il ne se déplace.

## Constantes de couleur

Aucune autre n'existe. Une couleur hors de cette liste se justifie par un sens, et
passe le contrôle de contraste.

| Constante | Valeur |
|---|---|
| `ACCENT` | rôle `accent` du contrat |
| `BLANC` | `#FFFFFF` |
| `ENCRE` | rôle `encre` du contrat |
| `GRIS_TEXTE` | rôle `gris_texte` du contrat |
| `MARQUE` | rôle `marque` du contrat |
| `VIOLET` | rôle `marque` du contrat |
| `AMBRE_FONCE` (recettes) | rôle `oppose` du contrat |
| `BLEU_MID` (recettes) | rôle `profond_mid` du contrat |
| `BLEU_PROFOND` (recettes) | rôle `profond` du contrat |
| `GRIS_FILET` (recettes) | rôle `filet` du contrat |
| `GRIS_FOND` (recettes) | rôle `fond_doux` du contrat |
| `GRIS_SEC` (recettes) | rôle `gris_sec` du contrat |
| `PANNEAU` (recettes) | rôle `panneau` du contrat |
| `ROUGE_SOMBRE` (recettes) | `#B3261E` |
| `VERT_CHARTE` (recettes) | rôle `accent` du contrat |
| `VERT_SOMBRE` (recettes) | rôle `accent_sombre` du contrat |
| `VIOLET_MID` (recettes) | rôle `marque_mid` du contrat |

## Primitives : `composition.commun`

| Appel | Rend | Rôle |
|---|---|---|
| `px_min(taille)` | nombre (px) | Borne une taille de texte au plancher de la destination courante. |
| `largeur_texte(texte, taille, gras=False)` | nombre (px) | Largeur en px SVG qu'occupera `texte` a `taille` px, marge comprise. |
| `replier(texte, largeur, taille, gras=False)` | liste de lignes | Coupe `texte` en lignes qui tiennent dans `largeur` px a `taille` px. |
| `logo(nom, x, y, h, l_max=None)` | **(svg, largeur)** | Insere un logo PNG detoure, contraint en hauteur et en largeur. |
| `picto(nom, x, y, h, cache=None)` | svg | Insere un pictogramme du template, rasterise en PNG et mis en cache. |
| `zone(x, y, w, h, titre, style='neutre', logo_nom=None, logo_h=26, logo_l=None)` | svg | Zone titree qui regroupe des boites. `style` : "neutre", "violet", "ambre" ou "vert", ou une constante ZONE_NEUTRE, ZONE_CLIENT, ZONE_US, ZONE_CSP, ou un dic... |
| `boite(x, y, w, h, titre, lignes=(), accent=VIOLET, fond=BLANC, taille=None, ancrage='centre')` | svg | Boite a titre centre et lignes de corps, replies dans sa largeur. |
| `fleche(x1, y1, x2, y2, style='plein', couleur=VIOLET, label=None, dx=0, dy=-8)` | svg | Fleche droite. Libelle facultatif : au-dessus du trait, ou a cote si la fleche est verticale (sans regler `dx`). |
| `polyligne(points, style='plein', couleur=VIOLET, label=None, dx=0, dy=-8, pointe=True, ancre_libelle=None)` | svg | Trace un chemin a plusieurs segments, avec sa pointe de fleche. |
| `courbe(p0, c1, c2, p1, style='plein', couleur=VIOLET, pointe=True)` | svg | Courbe de Bezier cubique de `p0` a `p1`, controles `c1` et `c2`, avec sa pointe de fleche (polygone oriente sur la tangente d'arrivee). `svg2pptx` rejoue la ... |
| `legende(x, y, entrees, taille=None)` | svg | entrees : liste de (style, couleur, libelle). `taille` au plancher. |
| `svg(largeur, hauteur, corps, titre=None, sous_titre=None)` | svg |  |
| `ecrire(nom, contenu, echelle=2.2)` | rien : écrit `nom.svg` et son PNG de contrôle | Ecrit le SVG, et son PNG de controle quand cairosvg est la. |
| `source(x, y, texte)` | svg |  |

## Recettes : `composition.recettes`

| Appel | Rend | Rôle |
|---|---|---|
| `hauteur_bloc(lignes, largeur, taille, interligne=None, gras=False, paragraphes=False, espace=None)` | nombre (px) | Hauteur en px qu'occupera `_bloc(lignes, largeur, taille)` une fois replie. |
| `texte_en_boite(x, y, w, h, lignes, taille=None, couleur=GRIS_TEXTE, gras=False, ancre='start', ancrage='haut', paragraphes=True, marge=0, taille_min=None, nom='')` | **(svg, hauteur)** | Texte contraint a une boite (x, y, w, h) : replie dans la largeur, taille descendue jusqu'au plancher si la hauteur ne suffit pas, puis avertissement (commen... |
| `puces(x, y, items, taille=None, interligne=None, couleur=None, couleur_puce=VIOLET, largeur=400, espace=None, retrait=None, taille_puce=1.2)` | **(svg, hauteur)** | Liste a puces en UNE zone de texte : un paragraphe par element, puce native. |
| `grille_blocs(items, colonnes=3, x=None, y=None, largeur=None, hauteur=None, gouttiere=24, encadre=True)` | svg | Remplace les patterns 39 et 43 : n blocs titre + description. |
| `liste_numerotee(items, colonnes=1, x=None, y=None, largeur=None, hauteur=None, accent=VIOLET)` | svg | Remplace les patterns 57 et 65 : liste d'items numerotes. |
| `opposition(gauche, droite, x=40, y=None, largeur=1200, hauteur=440, couleur_gauche=VIOLET, couleur_droite=_ch.couleur('oppose'))` | svg | Deux colonnes opposees — remplace les patterns 60, 61, 72, 73. |
| `chaine_etapes(etapes, x=40, y=None, largeur=1200, hauteur=110, accent=VIOLET)` | svg | Chaine d'etapes reliees — remplace les patterns 15, 62, 68. |
| `barres(series, x=40, y=None, largeur=1000, hauteur=380, unite='', accent=VIOLET)` | svg | Barres horizontales — remplace les patterns a graphique 33 et 35. |
| `proportions(parts, x=40, y=None, rayon=70, ecart=300, accent=VIOLET)` | svg | Anneaux de proportion — remplace le pattern 30. |
| `chiffres(items, x=None, y=None, largeur=None, hauteur=300, accent=VERT_SOMBRE, sur_panneau=True, taille_valeur=44)` | svg | Chiffres cles en cartes. |
| `bandeau(texte, x=None, y=None, largeur=None, numero=None, degrade='violet_vert', natif=True)` | svg | Bandeau de section : le procede le plus present dans le fonds de reference. |
| `panneau(x, y, w, h)` | svg | Panneau de profondeur : le gris chaud sur lequel les cartes se posent. |
| `carte(x, y, w, h, titre, lignes=(), pictogramme=None, accent=VIOLET, taille_titre=21, taille_corps=None, ancrage='centre', puces_natives=False)` | svg | Carte blanche a filet d'accent, avec pictogramme facultatif. |
| `grille_cartes(items, colonnes=2, x=None, y=None, largeur=None, hauteur=380, gouttiere=22, sur_panneau=True)` | svg | Grille de cartes — variante a pictogramme de `grille_blocs`. |
| `duo_cartes(gauche, droite, x=None, y=None, largeur=None, hauteur=340, couleur_gauche=VIOLET, couleur_droite=_ch.couleur('oppose'))` | svg | Opposition en deux cartes a en-tete plein, chacune avec son pictogramme. |
| `etapes_cartes(items, colonnes=2, x=None, y=None, largeur=None, hauteur=300, accent=VIOLET)` | svg | Liste numerotee en cartes, pastille pleine a gauche. |
| `chevrons(items, x=None, y=None, largeur=None, hauteur=52, ecart=10, degrade='violet_bleu')` | svg | Pile de chevrons convergents, relevee dans le fonds de reference. |
| `losanges(items, x=None, y=None, largeur=None, cote=180, accent=VIOLET)` | svg | Chaine de losanges enchaines, relevee dans le fonds de reference. |
| `legende_statuts(x, y, libelles=None, taille=None, statuts=('oui', 'partiel', 'non'))` | svg | Ligne de lecture des pastilles de statut, a poser sous une `matrice_cases`. Les deux skills exigent une legende pour tout encodage ; la recette n'en posait p... |
| `matrice_cases(lignes, colonnes, en_tete_lignes="Cas d'usage", x=None, y=None, largeur=None, hauteur=None, part_gauche=0.36, gouttiere=14, taille=None, takeaway=None, libelle_takeaway='À retenir', legende=True, libelles_statuts=None)` | svg | Matrice a cases : libelles de ligne a gauche, une carte par cellule avec pastille de statut et texte, en-tetes de colonne sur fond sombre, bandeau « Key take... |
| `matrice_en_tetes_degrade(en_tetes, lignes, x=None, y=None, largeur=None, part_gauche=0.16, h_entete=44, taille=None, bande=None, logos=None, couleurs_en_tetes=None, couleurs_bande=None, legendes_logos=False, retour_geometrie=False)` | svg, ou **(svg, y_fin)** si `retour_geometrie=True` | Matrice a en-tetes en chevrons (slide 9 des favoris) : libelles de ligne violets a gauche, colonnes texte, filets pointilles, puis bande de chevrons et range... |
| `canevas_fond_perdu(zone=None, largeur=1280)` | (largeur, hauteur) | (largeur, hauteur) du canevas SVG au rapport de `zone`, pour `svg()`. |
| `panneau_fond_perdu(cote, largeur_panneau, titre, lignes=(), degrade='violet_bleu', canevas=None, zone=None, accroche=None)` | svg | Panneau a fond perdu (slides 5, 11, 14, 17 des favoris) : un aplat degrade qui touche le bord de la slide, avec un titre blanc, une accroche verte facultativ... |
| `capture_encadree(chemin_png, x, y, largeur, legende=None, arrondi=10)` | svg | Capture d'ecran encadree (slides 12 et 18 des favoris) : image fournie par l'utilisateur, cadre gris arrondi, ombre portee legere, legende en dessous. La hau... |
| `citation(texte, auteur=None, x=None, y=None, largeur=None, taille=30, sur_fond=True)` | svg | Citation pleine page (slide 5 des favoris) : guillemets du fonds (image111), texte en grand, auteur en dessous, sur un panneau clair incline ou nu. Le repli ... |

# Une zone de texte par paragraphe

(Déplacé du SKILL.md le 19/09/2026 : la limite de 20 000 caractères d'Agent Builder.)

## Une zone de texte par paragraphe

Le livrable est repris a la main : chaque `<text>` du schema devient une zone de texte
PowerPoint. Emettre une ligne par `<text>` produit dix boites pour un paragraphe de dix
lignes, et l'utilisateur doit alors recouper chaque ligne des qu'il reformule. C'est le
defaut le plus signale sur les supports generes.

Regle : un paragraphe = un appel a `_bloc()` (`composition/recettes.py` du moteur), jamais une
boucle de `_texte()` ligne par ligne. Les recettes du skill l'utilisent deja via
`_lignes()`.

```python
from composition.recettes import _bloc, _texte

_texte(x, y, "Titre du bloc", 23, ENCRE, True)                  # une ligne = un _texte
_bloc(x, y + 34, ["premiere ligne", "seconde ligne"],            # n lignes = un _bloc
      18, 26, GRIS_TEXTE, largeur=largeur_bloc - 52)
```

`largeur` est la largeur utile du bloc porteur, pas une estimation. Quand elle est
fournie, le convertisseur produit **un seul paragraphe** qui se recoupe tout seul apres
reformulation (attribut `data-flux`). Sans elle, il conserve les coupures d'origine,
faute de savoir ou la boite s'arrete : acceptable pour une etiquette, pas pour un
paragraphe.

Consequence de composition : une largeur de bloc trop juste se paie en lignes
supplementaires dans PowerPoint. Verifier le rendu, pas seulement le SVG.

### Listes et textes contraints (19/09/2026)

| Besoin | Primitive | Ce qu'elle garantit |
|---|---|---|
| Plusieurs arguments dans une carte | `_bloc(..., paragraphes=True)` ou `carte(lignes=[...])` | un paragraphe par element de la meme zone, espace entre eux — plus de phrase continue |
| Liste a puces | `puces(x, y, items, largeur=...)` | UNE zone de texte, puce native `a:buChar` de la couleur voulue en retrait suspendu (`taille_puce=1.2`) ; rend `(svg, hauteur)` |
| Texte qui doit tenir dans une boite | `texte_en_boite(x, y, w, h, lignes)` | replie, descend la taille jusqu'au plancher, **avertit** si ca deborde encore ; rend `(svg, hauteur)` |
| Mesurer avant de placer | `commun.largeur_texte`, `commun.replier`, `recettes.hauteur_bloc` | metriques reelles de Carlito, majoree de 8 % pour Aptos |

Ne jamais dessiner une puce comme un cercle suivi d'une zone de texte par item : le
destinataire ne peut ni ajouter ni reformuler un element sans recaler des formes.
L'interligne est pose en **points exacts** par `svg2pptx`, egal a celui du SVG.


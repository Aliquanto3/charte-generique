#!/usr/bin/env python3
"""Genere reference/aide-memoire-composition.md depuis le code de composition.

  python scripts/aide_memoire.py            # ecrit le fichier
  python scripts/aide_memoire.py --verifier # sortie 1 si le fichier n'est plus a jour

Le fichier liste ce qu'un script de schema peut appeler : constantes,
primitives de `composition.commun`, recettes de `composition.recettes`, avec
leurs parametres et ce qu'elles rendent. Il existe pour qu'on n'ait jamais a
lire le code source, ni a deviner un nom ou un type de retour.
A relancer apres toute modification de commun.py ou de recettes.py.
"""
import ast
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "..", "reference", "aide-memoire-composition.md")

ENTETE = """# Aide-mémoire de la composition libre

Généré par `python scripts/aide_memoire.py` depuis le code : ne pas l'éditer à la main.
À lire avant d'écrire un script de schéma. Tout ce qui s'appelle est listé ici : ne lis
pas le code source pour deviner un nom, une signature ou un type de retour.

Avant d'écrire un script : si le schéma montre 3 à 5 acteurs qui échangent autour d'un
acteur central, la recette `acteurs_flux` place les boîtes et les flèches depuis le plan,
sans script (`reference/moteur-recettes.md`, dernière section).

## Les huit règles qui évitent les reprises

1. **Imports.** `from composition.commun import ecrire, svg, boite, fleche, logo` et
   `from composition import recettes as r`, après avoir ajouté `$SKILL/scripts` à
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
5. **Canevas.** `svg(1280, hauteur, corps)`. Rien au-dessus de `y = {marge}` : le dépôt
   ignore tout texte plus haut, la slide portant déjà son titre. La zone utile fait
   {zl} px de large à partir de `x = {zx}`.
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
"""


def _signature(n):
    a = n.args
    noms = [x.arg for x in a.args]
    defauts = [None] * (len(noms) - len(a.defaults)) + [ast.unparse(d) for d in a.defaults]
    parts = [x if d is None else f"{x}={d}" for x, d in zip(noms, defauts)]
    parts += [f"{k.arg}={ast.unparse(d)}" if d is not None else k.arg
              for k, d in zip(a.kwonlyargs, a.kw_defaults)]
    return f"{n.name}({', '.join(parts)})"


RETOURS = {   # ce que l'analyse du code ne peut pas dire seule
    "px_min": "nombre (px)", "largeur_texte": "nombre (px)", "replier": "liste de lignes",
    "hauteur_bloc": "nombre (px)", "canevas_fond_perdu": "(largeur, hauteur)",
    "ecrire": "rien : écrit `nom.svg` et son PNG de contrôle",
    "logo": "**(svg, largeur)**", "texte_en_boite": "**(svg, hauteur)**", "puces": "**(svg, hauteur)**",
    "matrice_en_tetes_degrade": "svg, ou **(svg, y_fin)** si `retour_geometrie=True`",
}


def _retour(n):
    if n.name in RETOURS:
        return RETOURS[n.name]
    genres = set()
    for r in ast.walk(n):
        if isinstance(r, ast.Return) and r.value is not None:
            genres.add("tuple" if isinstance(r.value, ast.Tuple) else "svg")
    if not genres:
        return "rien (écrit le fichier)"
    if genres == {"tuple"}:
        return "**(svg, valeur)**"
    if genres == {"svg"}:
        return "svg"
    return "svg, ou **(svg, valeur)** selon un paramètre"


def _role(n):
    doc = (ast.get_docstring(n) or "").strip().split("\n\n")[0]
    doc = " ".join(doc.split())
    return (doc[:157] + "...") if len(doc) > 160 else doc


def _fonctions(chemin, exclues=()):
    arbre = ast.parse(open(chemin, encoding="utf-8").read())
    lignes = ["| Appel | Rend | Rôle |", "|---|---|---|"]
    for n in arbre.body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_") and n.name not in exclues:
            lignes.append(f"| `{_signature(n)}` | {_retour(n)} | {_role(n).replace('|', '/')} |")
    return "\n".join(lignes)


def generer():
    sys.path.insert(0, ICI)
    from composition import commun, recettes
    constantes = ["| Constante | Valeur |", "|---|---|"]
    for nom in sorted(vars(commun)):
        v = getattr(commun, nom)
        if nom.isupper() and not nom.startswith("_") and isinstance(v, str) and v.startswith("#"):
            constantes.append(f"| `{nom}` | `{v}` |")
    for nom in sorted(set(vars(recettes)) - set(vars(commun))):
        v = getattr(recettes, nom)
        if nom.isupper() and not nom.startswith("_") and isinstance(v, str) and v.startswith("#"):
            constantes.append(f"| `{nom}` (recettes) | `{v}` |")
    entete = (ENTETE.replace("{marge}", str(commun.MARGE_HAUTE))
              .replace("{zl}", str(recettes.ZONE["largeur"])).replace("{zx}", str(recettes.ZONE["x"])))
    return "\n".join([
        entete,
        "## Constantes de couleur", "",
        "Aucune autre n'existe. Une couleur hors de cette liste se justifie par un sens, et",
        "passe le contrôle de contraste.", "", "\n".join(constantes), "",
        "## Primitives : `composition.commun`", "",
        _fonctions(os.path.join(ICI, "composition", "commun.py"),
                   exclues=("e", "regler_destination", "plancher_px", "points", "picto_est_clair", "marqueurs")), "",
        "## Recettes : `composition.recettes`", "",
        _fonctions(os.path.join(ICI, "composition", "recettes.py")), "",
    ])


if __name__ == "__main__":
    texte = generer()
    if "--verifier" in sys.argv:
        actuel = open(SORTIE, encoding="utf-8").read() if os.path.exists(SORTIE) else ""
        if actuel != texte:
            print("aide-memoire-composition.md n'est plus a jour : relancer scripts/aide_memoire.py")
            sys.exit(1)
        print("aide-memoire-composition.md est a jour")
    else:
        open(SORTIE, "w", encoding="utf-8").write(texte)
        print(f"ecrit : {os.path.normpath(SORTIE)} ({len(texte)} caracteres)")

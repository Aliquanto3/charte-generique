"""Installe la charte dans un dépôt cible : fichiers de `dist/` et polices utiles, avec les licences OFL.

Usage : uv run --no-project python -I installer.py --cible <dépôt> --supports web,streamlit,python,office,readme
        [--dossier static/charte] [--forcer] [--seulement polices,favicon,pictogramme]

`--seulement` ne garde que certains groupes : `polices` (polices et licences), `favicon`, `pictogramme`, `css`,
`modeles` (`charte.potx` et `charte.dotx`), `design` (le seul `DESIGN.md`), ou un nom de fichier exact. `DESIGN.md` se pose à la racine du dépôt cible (pas dans
le dossier de la charte), avec tout support ; un `DESIGN.md` existant est laissé tel quel sans `--forcer`. Licences : `polices/OFL-<famille>.txt`
(famille en minuscules, sans espace ni tiret).
N'écrase rien sans `--forcer`. Affiche les fichiers posés et l'extrait à coller dans le `CLAUDE.md` du dépôt cible.
Bibliothèque standard seulement.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DIST, POLICES, MODELES = RACINE / "dist", RACINE / "polices", RACINE / "modeles"

WOFF2 = ["sora-latin-600-normal.woff2", "atkinson-hyperlegible-latin-400-normal.woff2", "atkinson-hyperlegible-latin-700-normal.woff2",
         "jetbrains-mono-latin-400-normal.woff2"]
TTF = [n.replace(".woff2", ".ttf") for n in WOFF2]
SUPPORTS: dict[str, dict[str, list[str]]] = {
    "web": {"dist": ["charte.css", "charte-base.css", "favicon.svg", "pictogramme.svg"], "polices": WOFF2},
    "streamlit": {"dist": ["streamlit-clair.toml", "streamlit-sombre.toml"], "polices": WOFF2},
    "python": {"dist": ["charte.py", "charte-clair.mplstyle", "charte-sombre.mplstyle", "plotly-clair.json", "plotly-sombre.json"], "polices": TTF},
    "office": {"dist": ["charte.thmx", "theme-office.xml"], "modeles": ["charte.potx", "charte.dotx"], "polices": TTF},
    "readme": {"dist": ["pictogramme.svg", "mermaid-clair.json", "mermaid-sombre.json"], "polices": []},
}
DESIGN = DIST / "DESIGN.md"
LICENCES = ["OFL-sora.txt", "OFL-atkinsonhyperlegible.txt", "OFL-jetbrainsmono.txt"]


GROUPES = {
    "polices": lambda k: k.startswith("polices/"),
    "favicon": lambda k: k.startswith("favicon."),
    "pictogramme": lambda k: k.startswith("pictogramme."),
    "css": lambda k: k.endswith(".css"),
    "modeles": lambda k: k.endswith((".potx", ".dotx")),
}


def filtrer(fichiers: dict[str, Path], seulement: list[str]) -> dict[str, Path]:
    """Garde les fichiers d'un des groupes (ou noms exacts) demandés ; refuse un groupe inconnu ou qui ne retient rien."""
    out: dict[str, Path] = {}
    for g in seulement:
        sel = {k: v for k, v in fichiers.items() if (GROUPES[g](k) if g in GROUPES else k == g)}
        if not sel:
            raise ValueError(f"--seulement {g} : aucun fichier correspondant dans ces supports (groupes : {', '.join(GROUPES)})")
        out.update(sel)
    return out


def plan(supports: list[str]) -> dict[str, Path]:
    """Destination relative → source, pour les supports demandés."""
    inconnus = [s for s in supports if s not in SUPPORTS]
    if inconnus:
        raise ValueError(f"support inconnu : {', '.join(inconnus)} (choix : {', '.join(SUPPORTS)})")
    out: dict[str, Path] = {}
    for s in supports:
        for n in SUPPORTS[s]["dist"]:
            out[n] = DIST / n
        for n in SUPPORTS[s].get("modeles", []):  # modèles Office, construits par specimens/office/modeles.py
            out[n] = MODELES / n
        for n in SUPPORTS[s]["polices"]:
            out[f"polices/{n}"] = POLICES / n
    if any(k.startswith("polices/") for k in out):
        for n in LICENCES:
            out[f"polices/{n}"] = POLICES / n
    return out


def installer(cible: Path, supports: list[str], dossier: str, forcer: bool, seulement: list[str] | None = None) -> list[str]:
    fichiers = plan(supports)
    if seulement is not None:
        if not seulement:
            raise ValueError(f"--seulement vide : donner au moins un groupe ({', '.join(GROUPES)}) ou un nom de fichier")
        fichiers = filtrer(fichiers, seulement)
    base = cible / dossier
    existants = [k for k in fichiers if (base / k).exists()]
    if existants and not forcer:
        raise FileExistsError(f"refus d'écraser sans --forcer : {', '.join(sorted(existants))}")
    for k, src in fichiers.items():
        (base / k).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, base / k)
    return sorted(fichiers)


def poser_design(cible: Path, forcer: bool) -> bool:
    """Pose `DESIGN.md` à la racine de `cible`. Rend False (rien écrit) s'il existe déjà et que `forcer` est faux."""
    dest = cible / "DESIGN.md"
    if dest.exists() and not forcer:
        return False
    cible.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(DESIGN, dest)
    return True


def extrait_claude_md(dossier: str, supports: list[str], design: bool = True) -> str:
    return (f"- **Charte graphique** : ce dépôt suit la charte générique (supports : {', '.join(supports)}). "
            f"Les fichiers prêts à l'emploi sont dans `{dossier}/` ; aucune couleur en dur, on les prend dans ces fichiers. "
            + ("Les mêmes règles tiennent en un fichier `DESIGN.md` à la racine, lisible par tout agent de code. " if design else "")
            + "Contrôle : `/charte audit`. Source : https://github.com/Aliquanto3/charte-generique")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cible", type=Path, required=True)
    ap.add_argument("--supports", required=True, help="liste séparée par des virgules : " + ",".join(SUPPORTS))
    ap.add_argument("--dossier", default="static/charte")
    ap.add_argument("--forcer", action="store_true")
    ap.add_argument("--seulement", help="groupes à installer, séparés par des virgules : " + ",".join([*GROUPES, "design"]))
    a = ap.parse_args(argv)
    supports = [s.strip() for s in a.supports.split(",") if s.strip()]
    seulement = [s.strip() for s in a.seulement.split(",") if s.strip()] if a.seulement is not None else None
    try:
        if seulement is not None and "design" in seulement:
            plan(supports)  # valide les supports
            reste = [g for g in seulement if g != "design"]
            poses = installer(a.cible, supports, a.dossier, a.forcer, reste) if reste else []
            avec_design = True
        else:
            poses = installer(a.cible, supports, a.dossier, a.forcer, seulement)
            avec_design = seulement is None
    except (ValueError, FileExistsError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    if poses:
        print(f"Fichiers posés dans {a.cible / a.dossier} :")
        print("\n".join(f"  {p}" for p in poses))
    if avec_design:
        if poser_design(a.cible, a.forcer):
            print(f"DESIGN.md posé à la racine : {a.cible / 'DESIGN.md'}")
        else:
            print(f"DESIGN.md existe déjà dans {a.cible} : laissé tel quel (--forcer pour l'écraser).")
    print("\nÀ coller dans le CLAUDE.md du dépôt cible :\n")
    print(extrait_claude_md(a.dossier, supports, avec_design))
    return 0


if __name__ == "__main__":
    sys.exit(main())

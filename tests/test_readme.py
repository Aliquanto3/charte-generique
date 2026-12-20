"""README racine : images référencées présentes, texte alternatif non vide, bannière propre au dépôt."""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
TEXTE = (RACINE / "README.md").read_text(encoding="utf-8")
ATTR = r"""\s{nom}\s*=\s*(["'])(.*?)\1"""  # valeur entre guillemets doubles ou simples
PLANCHE = {
    "specimens/html/rendus/specimen-sombre.png",
    "specimens/html/rendus/specimen-clair.png",
    "specimens/graphiques/rendus/mpl-lignes-sombre.png",
    "specimens/graphiques/rendus/mpl-lignes-sombre-simulation.png",
    "specimens/office/rendus/deck-1.png",
    "specimens/office/rendus/rapport-1.png",
}
BANNIERES = {"specimens/readme/banniere-charte-sombre.svg", "specimens/readme/banniere-charte-clair.svg"}


def _balises(nom: str) -> list[str]:
    return re.findall(rf"<{nom}\b[^>]*>", TEXTE)


def _attr(balise: str, nom: str) -> str | None:
    m = re.search(ATTR.format(nom=nom), balise)
    return m.group(2) if m else None


def _sources() -> list[str]:
    liens = re.findall(r"!\[[^\]]*\]\(([^)\s]+)", TEXTE)
    liens += [_attr(b, "src") for b in _balises("img")]
    liens += [_attr(b, "srcset") for b in _balises("source")]
    return liens


def test_images_existent():
    sources = _sources()
    assert None not in sources
    assert PLANCHE | BANNIERES <= set(sources), (PLANCHE | BANNIERES) - set(sources)
    for src in sources:
        if src.startswith("http"):
            continue
        assert (RACINE / src).is_file(), src


def test_img_avec_alt_non_vide():
    balises = _balises("img")
    assert len(balises) == len(PLANCHE) + 1  # planche + repli de la bannière
    for b in balises:
        assert (_attr(b, "alt") or "").strip(), b


def test_banniere_sombre_et_repli_clair():
    """Bannière du dépôt (pas celle du témoin) : sombre sur thème sombre, clair en repli."""
    assert re.search(r'media="\(prefers-color-scheme: dark\)"\s+srcset="specimens/readme/banniere-charte-sombre.svg"',
                     TEXTE)
    repli = next(b for b in _balises("img") if "banniere" in (_attr(b, "src") or ""))
    assert _attr(repli, "src") == "specimens/readme/banniere-charte-clair.svg"
    for svg in BANNIERES:
        contenu = (RACINE / svg).read_text(encoding="utf-8")
        assert "Charte générique" in contenu and "Projet témoin" not in contenu, svg

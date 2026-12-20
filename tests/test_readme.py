"""README racine : images référencées présentes, texte alternatif non vide."""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
TEXTE = (RACINE / "README.md").read_text(encoding="utf-8")


def _sources() -> list[str]:
    liens = re.findall(r"!\[[^\]]*\]\(([^)\s]+)", TEXTE)
    liens += re.findall(r'<img[^>]*\ssrc="([^"]+)"', TEXTE)
    liens += re.findall(r'<source[^>]*\ssrcset="([^"]+)"', TEXTE)
    return liens


def test_images_existent():
    sources = _sources()
    assert len(sources) >= 9
    for src in sources:
        if src.startswith("http"):
            continue
        assert (RACINE / src).is_file(), src


def test_img_avec_alt_non_vide():
    balises = re.findall(r"<img[^>]*>", TEXTE)
    assert len(balises) >= 7
    for b in balises:
        assert re.search(r'\salt="[^"]+"', b), b


def test_planche_contenu_minimal():
    for fichier in ("specimen-sombre", "specimen-clair", "mpl-lignes-sombre.png",
                    "mpl-lignes-sombre-simulation", "deck-1"):
        assert fichier in TEXTE, fichier
    assert "prefers-color-scheme: dark" in TEXTE

# ruff: noqa: E501
"""Construit les modèles Office de la charte : `skills/charte/modeles/charte.potx` et `charte.dotx`.

    uv run --group specimens python specimens/office/modeles.py

Mêmes briques que le spécimen (`construire.py` : thème `dist/theme-office.xml`, logotype, styles du rapport ;
`incorporer.py` : polices incorporées). Thème clair ; couverture et fin sur aplat `encre-pleine`, pictogramme et filet
en valeurs sombres (règle A4). Reproductible : `docProps` fixés, horodatage des entrées du zip fixé.

- `.potx` (16:9) : aucune diapositive, un masque et sept dispositions (Titre, Titre et contenu, Deux contenus, Section,
  Titre seul, Vide, Fin). Polices en références du thème (`+mj-lt`, `+mn-lt`), couleurs en références du thème sauf aplats
  et textes sur aplat sombre, qui prennent un jeton en RVB.
- `.dotx` (A4) : styles Title, Heading 1 à 3, Normal, Quote, Caption, Code et « Tableau de la charte » ; un paragraphe vide.
  Les noms de styles intégrés restent ceux d'Office en anglais (Word les affiche localisés).
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from construire import (  # noqa: E402
    CHARTE,
    NOM,
    POLICE_CODE,
    POLICE_TEXTE,
    TITRE_DIAPO_PT,
    C,
    J,
    S,
    aplat_formes,
    bordure_paragraphe,
    fonte,
    inserer_ppr,
    logotype_formes,
    pt,
    remplacer_theme,
    styles_charte,
)
from incorporer import incorporer_docx, incorporer_pptx  # noqa: E402

DOSSIER = CHARTE / "modeles"
POTX, DOTX = DOSSIER / "charte.potx", DOSSIER / "charte.dotx"
EMPREINTE = DOSSIER / "empreinte.txt"  # relu en CI (bibliothèque standard) : un modèle non reconstruit se voit
ENTREES = ["specimens/office/modeles.py", "specimens/office/construire.py", "specimens/office/incorporer.py",
           "skills/charte/jetons/charte.tokens.json", "skills/charte/dist/theme-office.xml"]
FIGE = dt.datetime(2026, 12, 20, 12, 0, 0)  # date de construction figée : reproductibilité
TYPE_POTX = "application/vnd.openxmlformats-officedocument.presentationml.template.main+xml"
TYPE_DOTX = "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml"
TYPE_PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"
TYPE_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
APP_XML = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
           f"<Application>{NOM}</Application></Properties>")
DISPOSITIONS = ["Titre", "Titre et contenu", "Deux contenus", "Section", "Titre seul", "Vide", "Fin"]
STYLES_DOCX = ["Normal", "Title", "Heading 1", "Heading 2", "Heading 3", "Quote", "Caption", "Code", "Tableau de la charte"]
GARDES_DOCX = {"Header", "Footer", "Default Paragraph Font", "Normal Table", "No List", "List Bullet", "List Number", "Table Grid", *STYLES_DOCX}
NS_PPTX = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
           'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
NS_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def hexa(couleur: str) -> str:
    return couleur.lstrip("#").upper()


def srgb(couleur: str) -> str:
    return f'<a:solidFill><a:srgbClr val="{hexa(couleur)}"/></a:solidFill>'


def centi(taille_pt: float) -> int:
    return round(taille_pt * 100)


# ---------------------------------------------------------------- finition des paquets

def finaliser(chemin: Path, ancien: str, nouveau: str, retirer: tuple[str, ...]) -> None:
    """Type de contenu de modèle, parties parasites retirées (miniature, imprimante…), `app.xml` minimal, zip reproductible."""
    tmp = chemin.with_suffix(chemin.suffix + ".tmp")
    noms_retires = {Path(p).name for p in retirer}
    with zipfile.ZipFile(chemin) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            if info.filename in retirer:
                continue
            data = src.read(info.filename)
            if info.filename == "[Content_Types].xml":
                s = data.decode("utf-8")
                assert ancien in s, "type de contenu principal inattendu"
                s = s.replace(ancien, nouveau)
                for p in retirer:
                    s = re.sub(rf'<Override PartName="/{re.escape(p)}"[^>]*/>', "", s)
                data = s.encode("utf-8")
            elif info.filename.endswith(".rels"):
                s = data.decode("utf-8")
                for n in noms_retires:
                    s = re.sub(rf'<Relationship [^>]*Target="[^"]*{re.escape(n)}"[^>]*/>', "", s)
                data = s.encode("utf-8")
            elif info.filename == "docProps/app.xml":
                data = APP_XML.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, FIGE.timetuple()[:6])
            zi.compress_type, zi.external_attr = zipfile.ZIP_DEFLATED, 0o600 << 16
            dst.writestr(zi, data)
    tmp.replace(chemin)


# ---------------------------------------------------------------- .potx

def _ph(id_: int, nom: str, attrs: str, xfrm: tuple[int, int, int, int] | None = None, corps: str = "<a:bodyPr/>",
        lst: str = "<a:lstStyle/>", invite: str = "Cliquez pour modifier le style du titre du masque", niveaux: int = 1) -> str:
    geom = f'<a:xfrm><a:off x="{xfrm[0]}" y="{xfrm[1]}"/><a:ext cx="{xfrm[2]}" cy="{xfrm[3]}"/></a:xfrm>' if xfrm else ""
    niveaux_txt = ["Cliquez pour modifier le style du texte du masque", "Deuxième niveau", "Troisième niveau", "Quatrième niveau", "Cinquième niveau"]
    lignes = niveaux_txt[:niveaux] if niveaux > 1 else [invite]
    paras = "".join(f'<a:p><a:pPr lvl="{n}"/><a:r><a:rPr lang="fr-FR"/><a:t>{t}</a:t></a:r></a:p>' if niveaux > 1 else
                    f'<a:p><a:r><a:rPr lang="fr-FR"/><a:t>{t}</a:t></a:r></a:p>' for n, t in enumerate(lignes))
    return (f'<p:sp {NS_PPTX}><p:nvSpPr><p:cNvPr id="{id_}" name="{nom}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            f"<p:nvPr><p:ph {attrs}/></p:nvPr></p:nvSpPr><p:spPr>{geom}</p:spPr><p:txBody>{corps}{lst}{paras}</p:txBody></p:sp>")


def _pied(id0: int, avec_xfrm: bool, L: int, marge: int, bas: int, hauteur: int) -> list[str]:
    """Date, pied de page et numéro : dans le masque avec position, dans les dispositions sans (elle vient du masque)."""
    attenue = f'<a:lstStyle><a:lvl1pPr algn="{{al}}"><a:defRPr sz="{centi(pt(J["taille"]["petit"]))}">{srgb(C["texte-attenue"])}</a:defRPr></a:lvl1pPr></a:lstStyle>'
    pos = {"dt": (marge, bas, 2_600_000, hauteur), "ftr": (4_000_000, bas, L - 8_000_000, hauteur), "sldNum": (L - marge - 1_400_000, bas, 1_400_000, hauteur)}
    out = []
    vide = '<a:endParaRPr lang="fr-FR"/>'
    for i, (typ, nom, idx, al, fld) in enumerate((("dt", "Espace réservé de la date", 2, "l", "datetimeFigureOut"),
                                                  ("ftr", "Espace réservé du pied de page", 3, "ctr", None),
                                                  ("sldNum", "Espace réservé du numéro de diapositive", 4, "r", "slidenum"))):
        champ = (f'<a:fld id="{{5BCAD085-E8A6-8845-BD4E-CB4CCA05900{i}}}" type="{fld}"><a:rPr lang="fr-FR"/><a:t>{"‹N°›" if fld == "slidenum" else "20/12/2026"}</a:t></a:fld>'
                 if fld else "")
        sz = ' sz="half"' if typ == "dt" else ' sz="quarter"'
        if avec_xfrm:
            lst, corps = attenue.format(al=al), '<a:bodyPr vert="horz" lIns="91440" tIns="45720" rIns="91440" bIns="45720" rtlCol="0" anchor="ctr"/>'
        else:
            lst, corps = "<a:lstStyle/>", "<a:bodyPr/>"
        geom = f'<a:xfrm><a:off x="{pos[typ][0]}" y="{pos[typ][1]}"/><a:ext cx="{pos[typ][2]}" cy="{pos[typ][3]}"/></a:xfrm>' if avec_xfrm else ""
        idx_layout = {"dt": 10, "ftr": 11, "sldNum": 12}[typ]
        ph_idx = idx if avec_xfrm else idx_layout
        out.append(f'<p:sp {NS_PPTX}><p:nvSpPr><p:cNvPr id="{id0 + i}" name="{nom}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
                   f'<p:nvPr><p:ph type="{typ}"{sz} idx="{ph_idx}"/></p:nvPr></p:nvSpPr><p:spPr>{geom}</p:spPr>'
                   f"<p:txBody>{corps}{lst}<a:p>{champ or vide}</a:p></p:txBody></p:sp>")
    return out


def _decor(prs_cls, L: int, H: int, dessiner) -> list:
    """Dessine sur une diapositive d'appoint (python-pptx ne dessine pas sur une disposition) et rend les formes à greffer."""
    tmp = prs_cls()
    tmp.slide_width, tmp.slide_height = L, H
    s = tmp.slides.add_slide(tmp.slide_layouts[6])
    dessiner(s.shapes)
    return [copy.deepcopy(e) for e in s.shapes._spTree if e.tag.endswith("}sp")]


def potx(chemin: Path) -> None:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.oxml import parse_xml
    from pptx.util import Inches

    prs = Presentation()
    prs.slide_width, prs.slide_height = 12192000, 6858000  # 16:9 exact
    prs.part._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz").attrib.pop("type", None)  # « screen4x3 » : plus vrai
    L, H = prs.slide_width, prs.slide_height
    marge, largeur = Inches(0.8), prs.slide_width - 2 * Inches(0.8)
    bas, haut_pied = Inches(6.9), Inches(0.4)
    P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    sz = {k: centi(pt(J["taille"][k])) for k in J["taille"]}
    titre_sz = max(sz["titre-2"], TITRE_DIAPO_PT * 100)

    # ---- masque
    m = prs.slide_master
    arbre = m._element.find(f"{P}cSld/{P}spTree")
    for e in arbre.findall(f"{P}sp"):
        arbre.remove(e)
    filet = (f'<p:sp {NS_PPTX}><p:nvSpPr><p:cNvPr id="7" name="Filet or"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{marge}" y="{Inches(1.62)}"/>'
             f'<a:ext cx="{Inches(1.6)}" cy="{Inches(0.06)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr val="accent2"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
             "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang=\"fr-FR\"/></a:p></p:txBody></p:sp>")
    formes = [
        _ph(2, "Titre", 'type="title"', (marge, Inches(0.5), largeur, Inches(1.1)), '<a:bodyPr vert="horz" lIns="91440" tIns="45720" rIns="91440" bIns="45720" rtlCol="0" anchor="ctr"><a:normAutofit/></a:bodyPr>'),
        _ph(3, "Texte", 'type="body" idx="1"', (marge, Inches(1.9), largeur, Inches(4.6)), '<a:bodyPr vert="horz" lIns="91440" tIns="45720" rIns="91440" bIns="45720" rtlCol="0"><a:normAutofit/></a:bodyPr>', niveaux=5),
        *_pied(4, True, L, marge, bas, haut_pied)[:3],
        filet,
    ]
    for x in formes:
        arbre.append(parse_xml(x))
    ts = m._element.find(f"{P}txStyles")
    lv = ts.find(f"{P}titleStyle/{A}lvl1pPr")
    lv.set("algn", "l")
    lv.find(f"{A}defRPr").set("sz", str(titre_sz))
    for n, cle_t in enumerate(("titre-3", "titre-4", "grand", "base", "petit"), 1):
        lvn = ts.find(f"{P}bodyStyle/{A}lvl{n}pPr")
        lvn.find(f"{A}defRPr").set("sz", str(sz[cle_t]))
        bf = lvn.find(f"{A}buFont")
        bf.addprevious(parse_xml(f"<a:buFontTx {NS_PPTX}/>"))  # puce dans la police du texte, pas Arial
        lvn.remove(bf)

    # ---- dispositions : on garde sept des onze, réécrites
    garde = {"Title Slide": "Titre", "Title and Content": "Titre et contenu", "Two Content": "Deux contenus", "Section Header": "Section",
             "Title Only": "Titre seul", "Blank": "Vide", "Content with Caption": "Fin"}
    for lay in list(prs.slide_layouts):
        if lay.name not in garde:
            prs.slide_layouts.remove(lay)
    lst = m._element.find(f"{P}sldLayoutIdLst")
    ids = list(lst)
    ids[2].addprevious(ids[3])  # ordre : Titre, Titre et contenu, Deux contenus, Section…
    sombre = ("<p:bg><p:bgPr>" + srgb(C["encre-pleine"]) + "<a:effectLst/></p:bgPr></p:bg>")
    fin_pied = lambda i: _pied(i, False, L, marge, bas, haut_pied)  # noqa: E731
    petit_gris = f'<a:lvl1pPr marL="0" indent="0"><a:buNone/><a:defRPr sz="{sz["titre-4"]}">{srgb(C["texte-attenue"])}</a:defRPr></a:lvl1pPr>'

    def logotype(formes_):
        logotype_formes(formes_, marge, Inches(0.7), Inches(0.6), C["sur-encre"], "sombre")

    def couverture(formes_, y_filet):
        logotype(formes_)
        aplat_formes(formes_, MSO_SHAPE.RECTANGLE, marge, y_filet, Inches(1.6), Inches(0.08), S["accent"])

    def bande(formes_):
        aplat_formes(formes_, MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.25), H, C["accent-aplat"])

    def sous_titre(id_, xfrm, tx):
        return _ph(id_, "Sous-titre", 'type="subTitle" idx="1"', xfrm, '<a:bodyPr anchor="t"/>',
                   f'<a:lstStyle><a:lvl1pPr marL="0" indent="0" algn="l"><a:buNone/><a:defRPr sz="{sz["titre-4"]}">{srgb(tx)}</a:defRPr></a:lvl1pPr></a:lstStyle>', "Cliquez pour modifier le sous-titre")

    def titre_sombre(id_, xfrm, taille, ancre):
        return _ph(id_, "Titre", 'type="ctrTitle"', xfrm, f'<a:bodyPr anchor="{ancre}"><a:normAutofit/></a:bodyPr>',
                   f'<a:lstStyle><a:lvl1pPr algn="l"><a:defRPr sz="{taille}">{srgb(C["sur-encre"])}</a:defRPr></a:lvl1pPr></a:lstStyle>')

    gros = centi(pt(J["taille"]["titre-1"]))
    plans = {
        "Titre": dict(type="title", bg=sombre, masque=False, decor=lambda f: couverture(f, Inches(4.25)),
                      ph=[titre_sombre(2, (marge, Inches(1.9), Inches(11.5), Inches(2.2)), round(gros * 1.25), "b"),
                          sous_titre(3, (marge, Inches(4.5), Inches(10), Inches(1)), C["sur-encre-attenue"])]),
        "Titre et contenu": dict(type="obj", masque=True, ph=[_ph(2, "Titre", 'type="title"'), _ph(3, "Contenu", 'idx="1"', niveaux=5), *fin_pied(4)]),
        "Deux contenus": dict(type="twoObj", masque=True,
                              ph=[_ph(2, "Titre", 'type="title"'),
                                  _ph(3, "Contenu gauche", 'sz="half" idx="1"', (marge, Inches(1.9), Inches(5.6), Inches(4.6)), niveaux=5),
                                  _ph(4, "Contenu droite", 'sz="half" idx="2"', (marge + Inches(6.133), Inches(1.9), Inches(5.6), Inches(4.6)), niveaux=5), *fin_pied(5)]),
        "Section": dict(type="secHead", masque=False, decor=bande,
                        ph=[_ph(2, "Titre", 'type="title"', (marge, Inches(2.4), Inches(11.5), Inches(1.6)), '<a:bodyPr anchor="b"><a:normAutofit/></a:bodyPr>',
                                f'<a:lstStyle><a:lvl1pPr algn="l"><a:defRPr sz="{gros}"/></a:lvl1pPr></a:lstStyle>'),
                            _ph(3, "Texte", 'type="body" sz="quarter" idx="1"', (marge, Inches(4.35), Inches(10), Inches(1)), "<a:bodyPr/>", f"<a:lstStyle>{petit_gris}</a:lstStyle>", "Cliquez pour modifier le style du texte du masque")]),
        "Titre seul": dict(type="titleOnly", masque=True, ph=[_ph(2, "Titre", 'type="title"'), *fin_pied(3)]),
        "Vide": dict(type="blank", masque=False, ph=[]),
        "Fin": dict(type=None, bg=sombre, masque=False, decor=lambda f: logotype(f),
                    ph=[titre_sombre(2, (marge, Inches(2.9), Inches(11), Inches(1.2)), round(gros * 1.5), "t"),
                        sous_titre(3, (marge, Inches(4.4), Inches(10), Inches(0.8)), C["sur-encre-attenue"])]),
    }
    # le filet or de la section est une forme de disposition (le masque est masqué) : sous le titre
    plans["Section"]["decor2"] = lambda f: aplat_formes(f, MSO_SHAPE.RECTANGLE, marge, Inches(4.1), Inches(1.6), Inches(0.08), C["accent"])
    por_nom = {lay.name: lay for lay in prs.slide_layouts}
    for ancien, nouveau in garde.items():
        lay = por_nom[ancien]
        plan = plans[nouveau]
        el = lay._element
        csld = el.find(f"{P}cSld")
        csld.set("name", nouveau)
        if plan["type"]:
            el.set("type", plan["type"])
        else:
            el.attrib.pop("type", None)
            el.set("userDrawn", "1")
        if plan["masque"]:
            el.attrib.pop("showMasterSp", None)
        else:
            el.set("showMasterSp", "0")
        for b in csld.findall(f"{P}bg"):
            csld.remove(b)
        if plan.get("bg"):
            csld.insert(0, parse_xml(plan["bg"].replace("<p:bg>", f"<p:bg {NS_PPTX}>", 1)))
        arbre = csld.find(f"{P}spTree")
        for e in arbre.findall(f"{P}sp"):
            arbre.remove(e)
        greffes = []
        for cle_d in ("decor", "decor2"):
            if cle_d in plan:
                greffes += _decor(Presentation, L, H, plan[cle_d])
        for n, e in enumerate(greffes):
            e.find(f"{P}nvSpPr/{P}cNvPr").set("id", str(20 + n))
            arbre.append(e)
        for x in plan["ph"]:
            arbre.append(parse_xml(x))
    prs.core_properties.title = NOM
    prs.core_properties.author = prs.core_properties.last_modified_by = NOM
    prs.core_properties.comments = prs.core_properties.subject = prs.core_properties.keywords = ""
    prs.core_properties.created = prs.core_properties.modified = FIGE
    prs.core_properties.revision = 1

    chemin.parent.mkdir(parents=True, exist_ok=True)
    prs.save(chemin)
    remplacer_theme(chemin, "ppt/theme/theme1.xml")
    incorporer_pptx(chemin, "eot")
    finaliser(chemin, TYPE_PPTX, TYPE_POTX, ("docProps/thumbnail.jpeg", "ppt/printerSettings/printerSettings1.bin"))


# ---------------------------------------------------------------- .dotx

def dotx(chemin: Path) -> None:
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    d = Document()
    styles_charte(d)
    st = d.styles
    base_pt = st["Normal"].font.size.pt

    q = st["Quote"]
    fonte(q, POLICE_TEXTE, base_pt, C["texte"])
    q.font.italic = True
    q.paragraph_format.left_indent = Cm(0.8)
    q.paragraph_format.space_before = q.paragraph_format.space_after = Pt(8)
    bordure_paragraphe(q.element.get_or_add_pPr(), "left", C["accent"], 24, 10)
    leg = st["Caption"]
    fonte(leg, POLICE_TEXTE, 10, C["texte-attenue"])
    leg.font.bold = False
    code = st.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
    code.base_style = st["Normal"]
    code.quickstyle = True
    fonte(code, POLICE_CODE, 9.5, C["texte"])
    code.paragraph_format.space_before = code.paragraph_format.space_after = Pt(4)
    code.paragraph_format.line_spacing = 1.15
    shd = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", hexa(C["surface-alt"]))):
        shd.set(qn(k), v)
    inserer_ppr(code.element.get_or_add_pPr(), shd)

    def fond_cellule(cle_c):
        return f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{hexa(C[cle_c])}"/></w:tcPr>'

    bords = "".join(f'<w:{c} w:val="single" w:sz="4" w:space="0" w:color="{hexa(C["trait"])}"/>' for c in ("top", "left", "bottom", "right", "insideH", "insideV"))
    tableau = (f'<w:style {NS_W} w:type="table" w:customStyle="1" w:styleId="TableauCharte"><w:name w:val="Tableau de la charte"/><w:basedOn w:val="TableNormal"/>'
               '<w:uiPriority w:val="59"/><w:qFormat/><w:pPr><w:spacing w:before="0" w:after="40" w:line="240" w:lineRule="auto"/></w:pPr>'
               f'<w:tblPr><w:tblStyleRowBandSize w:val="1"/><w:tblBorders>{bords}</w:tblBorders>'
               '<w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr>'
               f'<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:color w:val="{hexa(C["sur-encre"])}"/></w:rPr>{fond_cellule("encre-pleine")}</w:tblStylePr>'
               f'<w:tblStylePr w:type="band1Horz">{fond_cellule("surface")}</w:tblStylePr>'
               f'<w:tblStylePr w:type="band2Horz">{fond_cellule("surface-alt")}</w:tblStylePr></w:style>')
    st.element.append(parse_xml(tableau))

    racine = st.element  # styles hérités du gabarit de python-docx (couleurs Office, styles de tableaux) : on ne garde que ceux de la charte
    for s in list(st):
        if s.name not in GARDES_DOCX:
            racine.remove(s.element)
    ids = {e.get(qn("w:styleId")) for e in racine.findall(qn("w:style"))}
    for e in racine.findall(qn("w:style")):
        for lien in ("w:link", "w:next", "w:basedOn"):
            ref = e.find(qn(lien))
            if ref is not None and ref.get(qn("w:val")) not in ids:
                e.remove(ref)

    if not d.paragraphs:
        d.add_paragraph()
    cp = d.core_properties
    cp.title, cp.author, cp.last_modified_by = NOM, NOM, NOM
    cp.comments = cp.subject = cp.keywords = cp.category = ""
    cp.created = cp.modified = FIGE
    cp.revision = 1
    chemin.parent.mkdir(parents=True, exist_ok=True)
    d.save(chemin)
    remplacer_theme(chemin, "word/theme/theme1.xml")
    incorporer_docx(chemin)
    finaliser(chemin, TYPE_DOCX, TYPE_DOTX, ("docProps/thumbnail.jpeg", "word/stylesWithEffects.xml"))


def empreinte() -> str:
    """Sommes SHA-256 des entrées (sources de construction, jetons, thème) et des modèles produits, une ligne par fichier."""
    racine = CHARTE.parent.parent
    chemins = [*ENTREES, *(p.relative_to(racine).as_posix() for p in (POTX, DOTX))]
    return "".join(f"{somme(racine / c)}  {c}\n" for c in chemins)


def somme(chemin: Path) -> str:
    """SHA-256 du fichier ; fins de ligne CRLF ramenées à LF hors modèles binaires (copie de travail Windows)."""
    donnees = chemin.read_bytes()
    return hashlib.sha256(donnees if chemin.suffix in (".potx", ".dotx") else donnees.replace(b"\r\n", b"\n")).hexdigest()


def main() -> None:
    potx(POTX)
    dotx(DOTX)
    EMPREINTE.write_text(empreinte(), encoding="utf-8", newline="\n")
    print("Construit :", *(f"{p.name} ({p.stat().st_size // 1024} Kio)" for p in (POTX, DOTX)))


if __name__ == "__main__":
    main()

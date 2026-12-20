#!/usr/bin/env python3
"""Lit un modèle PowerPoint et propose le contrat de charte que le moteur de supports attend.

Convention d'entrée : le modèle porte une slide par type, dans cet ordre —
couverture, sommaire, séparateur de chapitre, contenu (vide), fin.
La disposition de chaque slide donne l'ossature ; le thème et le masque donnent
les couleurs et les polices.

Usage :
  python analyser.py modele.pptx -o dossier [--reponses reponses.json] [--organisation "Nom"]

Écrit dans le dossier : contrat.json (proposition), questions.json (ce qui reste
à confirmer par l'utilisateur) et analyse.md (ce qui a été compris, en clair).
Rien n'est deviné en silence : tout choix incertain figure dans les questions.
"""
import argparse
import colorsys
import json
import os
import re
import sys
import zlib

from pptx import Presentation
from pptx.oxml.ns import qn

ICI = os.path.dirname(os.path.abspath(__file__))
ROLES = ("couverture", "agenda", "chapitre", "contenu", "fin")
PIED = ("dt", "ftr", "sldNum")
INVITES = re.compile(r"modifiez|cliquez|click|edit|ins[ée]rer|insert|ajouter|add |votre |your ", re.I)
MOTS = {"couverture": ("couv", "cover", "titre pp", "title slide", "garde"),
        "agenda": ("sommaire", "agenda", "contents", "plan"),
        "chapitre": ("chapitre", "partie", "section", "séparateur", "separateur", "divider"),
        "fin": ("fin", "merci", "remerciement", "conclusion", "end", "thank")}


# ------------------------------------------------------------------ mesures
def po(emu):
    return None if emu is None else round(emu / 914400, 2)


def boite(forme):
    if forme.left is None or forme.top is None or forme.width is None or forme.height is None:
        return None
    return {"x": po(forme.left), "y": po(forme.top), "largeur": po(forme.width), "hauteur": po(forme.height)}


def genre(ph):
    """Type d'une zone réservée, en clair : title, body, pic, dt, ftr, sldNum…"""
    return ph._element.find(".//" + qn("p:ph")).get("type") or "body"


def zones(disposition):
    """Zones réservées d'une disposition, hors celles sans géométrie propre."""
    sortie = []
    for ph in disposition.placeholders:
        b = boite(ph)
        if b is None:
            continue
        texte = ph.text_frame.text.strip() if ph.has_text_frame else ""
        sortie.append(dict(b, idx=ph.placeholder_format.idx, genre=genre(ph), invite=texte, forme=ph))
    return sortie


def fixes(disposition):
    """Formes non modifiables que la slide hérite : celles de la disposition et celles du masque."""
    formes = [f for f in disposition.shapes if not f.is_placeholder]
    if disposition._element.get("showMasterSp", "1") != "0":
        formes += [f for f in disposition.slide_master.shapes if not f.is_placeholder]
    return [b for b in (boite(f) for f in formes) if b]


def taille_pt(forme, masque_xml, style):
    """Corps du premier niveau d'une zone : la zone, puis le style de titre ou de corps du masque."""
    m = re.search(r'sz="(\d+)"', forme._element.xml.split("<p:txBody>")[-1]) if forme is not None else None
    if m:
        return int(m.group(1)) / 100
    m = re.search(rf"<p:{style}>.*?sz=\"(\d+)\"", masque_xml, re.S)
    return int(m.group(1)) / 100 if m else 18.0


# ------------------------------------------------------------------ couleurs
def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(h):
    def canal(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste_blanc(h):
    return 1.05 / (luminance(h) + 0.05)


def saturation(h):
    r, g, b = (v / 255 for v in rgb(h))
    return colorsys.rgb_to_hls(r, g, b)[2]


def neutre(h):
    return saturation(h) < 0.15 or luminance(h) > 0.92 or luminance(h) < 0.012


def theme_du_masque(masque):
    """(couleurs du thème {nom: hex}, police des titres, police du corps)."""
    partie = next(r.target_part for r in masque.part.rels.values() if r.reltype.endswith("/theme"))
    xml = partie.blob.decode("utf-8", "replace")
    couleurs = dict(re.findall(r"<a:(dk1|lt1|dk2|lt2|accent\d|hlink)>.*?(?:srgbClr val|lastClr)=\"([0-9A-Fa-f]{6})\"", xml, re.S))
    polices = dict(re.findall(r"<a:(majorFont|minorFont)>\s*<a:latin typeface=\"([^\"]*)\"", xml))
    return {k: v.upper() for k, v in couleurs.items()}, polices.get("majorFont", "Arial"), polices.get("minorFont", "Arial")


def couleur_du_titre(masque_xml, theme):
    m = re.search(r"<p:titleStyle>.*?<a:solidFill>\s*<a:(srgbClr|schemeClr) val=\"(\w+)\"", masque_xml, re.S)
    if not m:
        return None
    if m.group(1) == "srgbClr":
        return m.group(2).upper()
    return theme.get({"tx1": "dk1", "tx2": "dk2", "bg1": "lt1", "bg2": "lt2"}.get(m.group(2), m.group(2)))


def palette(masque_xml, theme, questions):
    accents = [theme[k] for k in ("accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "dk2") if k in theme]
    titre = couleur_du_titre(masque_xml, theme)
    colores = [c for c in dict.fromkeys(accents) if not neutre(c)]
    sure = bool(titre and not neutre(titre))
    if sure:
        marque = titre
    else:
        fonces = [c for c in colores if contraste_blanc(c) >= 4.5]
        marque = fonces[0] if fonces else (min(colores, key=luminance) if colores else "333333")
    clairs = [c for c in colores if c != marque and luminance(c) > luminance(marque) and saturation(c) > 0.3
              and max(abs(a - b) for a, b in zip(rgb(c), rgb(marque))) > 40]
    accent = clairs[0] if clairs else None
    autres = [c for c in colores if c not in (marque, accent)]
    if not sure:
        questions.append({"cle": "palette_moteur.marque", "retenu": marque, "choix": [marque] + [c for c in colores if c != marque][:4],
                          "question": "Les titres du modèle sont noirs : quelle couleur doit porter les aplats et les éléments forts des slides ? "
                                      f"J'ai retenu #{marque}, première couleur foncée du thème."})
    if accent is None:
        accent = marque
        questions.append({"cle": "palette_moteur.accent", "retenu": accent, "choix": autres[:4],
                          "question": "Le thème n'a pas de couleur d'accent claire : laquelle employer pour les mises en avant ?"})
    elif len(clairs) > 1:
        questions.append({"cle": "palette_moteur.accent", "retenu": accent, "choix": clairs[:4],
                          "question": f"Plusieurs couleurs claires peuvent servir d'accent : j'ai retenu #{accent}, la première du thème. Est-ce la bonne ?"})
    return {"marque": marque, "accent": accent}


# ------------------------------------------------------------------ polices
def chasse(police):
    with open(os.path.join(os.path.dirname(ICI), "assets", "polices.json"), encoding="utf-8") as f:
        table = json.load(f)
    return table.get(police.lower())


def substitut(police):
    """Police installée qui tiendra lieu de `police` au rendu de contrôle ; None si elle est installée elle-même."""
    import subprocess
    try:
        familles = {f.strip().lower() for ligne in subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30).stdout.splitlines()
                    for f in ligne.split(",")}
    except Exception:
        return "Carlito"
    if police.lower() in familles:
        return None
    jumelle = re.match(r"metriques de (.+)", (chasse(police) or {}).get("source", ""))
    return jumelle.group(1) if jumelle and jumelle.group(1).lower() in familles else "Carlito"


# « descente » (em) : débord du texte sous son cadre au rendu LibreOffice, au-delà de celui de Carlito, que la
# tolérance du contrôle absorbe déjà. Étalonnage du 2026-12-20 (témoin rendu sous Windows, polices incorporées) :
# le débord vaut la descente `hhea` de la police moins 0,20 em (Carlito 0,25 -> 0,05 ; Atkinson Hyperlegible et
# Sora 0,29 -> 0,09 ; JetBrains Mono 0,30 -> 0,10 ; Georgia 0,22 -> 0,02 ; Arial 0,21 -> 0,01). La tolérance du
# contrôle absorbe déjà le débord de Carlito (table : 0,0) : on retient donc la descente `hhea` moins celle de
# Carlito (0,25), soit 0,04 pour Atkinson Hyperlegible et Sora, 0,05 pour JetBrains Mono.
DESCENTE_CARLITO = 0.25
DESCENTE_PRUDENTE = 0.1  # em : dernier recours, police ni dans la table ni lisible dans le modèle
MAGIES_POLICE = (b"\x00\x01\x00\x00", b"OTTO", b"true")


def _police_brute(donnees):
    """TTF ou OTF d'un fichier de police incorporée : brut, ou extrait d'une enveloppe Embedded OpenType non
    compressée (XOR 0x50 défait). None si illisible (compression MTX, format inconnu)."""
    import struct
    if donnees[:4] in MAGIES_POLICE:
        return donnees
    if len(donnees) < 16:
        return None
    taille, taille_police, _, drapeaux = struct.unpack("<IIII", donnees[:16])
    if taille != len(donnees) or taille_police > taille or drapeaux & 0x4:
        return None
    police = donnees[taille - taille_police:]
    if drapeaux & 0x10000000:
        police = bytes(b ^ 0x50 for b in police)
    return police if police[:4] in MAGIES_POLICE else None


def descente_hhea(police):
    """Descente `hhea` d'un TTF/OTF, en em (positive) ; None si les tables manquent ou sont tronquées."""
    import struct
    try:
        n = struct.unpack(">H", police[4:6])[0]
        tables = {police[12 + 16 * i:16 + 16 * i]: struct.unpack(">I", police[20 + 16 * i:24 + 16 * i])[0] for i in range(n)}
        unites = struct.unpack(">H", police[tables[b"head"] + 18:tables[b"head"] + 20])[0]
        descente = struct.unpack(">h", police[tables[b"hhea"] + 6:tables[b"hhea"] + 8])[0]
    except (struct.error, KeyError):
        return None
    return -descente / unites if unites else None


def polices_incorporees(chemin):
    """{nom de police en minuscules: [fichiers de police]} des polices incorporées au modèle (p:embeddedFontLst)."""
    import html
    import zipfile
    try:
        with zipfile.ZipFile(chemin) as z:
            xml = z.read("ppt/presentation.xml").decode("utf-8", "replace")
            rels = z.read("ppt/_rels/presentation.xml.rels").decode("utf-8", "replace")
            cibles = {}
            for rel in re.findall(r"<Relationship\b[^>]*>", rels):
                rid, cible = re.search(r'\bId="([^"]+)"', rel), re.search(r'\bTarget="([^"]+)"', rel)
                if rid and cible:
                    cibles[rid.group(1)] = cible.group(1)
            trouvees = {}
            for bloc in re.findall(r"<p:embeddedFont>(.*?)</p:embeddedFont>", xml, re.S):
                nom = re.search(r'<p:font\b[^>]*\btypeface="([^"]*)"', bloc)
                if not nom:
                    continue
                for rid in re.findall(r'<p:(?:regular|bold|italic|boldItalic)\b[^>]*\br:id="([^"]+)"', bloc):
                    cible = cibles.get(rid, "")
                    chemin_part = cible.lstrip("/") if cible.startswith("/") else "ppt/" + cible
                    try:
                        trouvees.setdefault(html.unescape(nom.group(1)).lower(), []).append(z.read(chemin_part))
                    except (KeyError, zlib.error):  # partie absente ou flux deflate corrompu : police ignorée
                        continue
            return trouvees
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error):
        return {}


def descente(police, incorporees):
    """(descente en em, origine) : table des polices, sinon métriques de la police incorporée au modèle, sinon
    la marge prudente (origine None)."""
    entree = chasse(police) or {}
    if "descente" in entree:
        return entree["descente"], "table"
    mesures = [d for d in (descente_hhea(p) for p in map(_police_brute, incorporees.get(police.lower(), [])) if p) if d is not None]
    if mesures:
        return round(max(0.0, max(mesures) - DESCENTE_CARLITO), 3), "police incorporée"
    return DESCENTE_PRUDENTE, None


def typographie(titres, corps, moteur, questions, incorporees=None, avis=None):
    c = chasse(corps)
    if c is None:
        c = {"normal": 1.08, "gras": 1.12}
        questions.append({"cle": "typographie.mesure.ajustement", "retenu": {"normal": 112, "gras": 116}, "choix": [],
                          "question": f"Je ne connais pas la largeur de la police « {corps} » : j'ai pris une marge prudente. Après un premier support, "
                                      "dites-moi si des textes passent à la ligne dans PowerPoint alors qu'ils tenaient à l'aperçu."})
    # Les grands chiffres sont posés dans la police de corps comme dans celle des titres, et le contrôle applique une
    # seule marge à tous les textes : le débord retenu est celui de la plus profonde des deux.
    profondeurs = []
    for police in dict.fromkeys((corps, titres)):
        valeur, origine = descente(police, incorporees or {})
        if origine is None and avis is not None:
            avis.append(f"descente estimée pour la police « {police} » (ni dans la table ni incorporée au modèle) : marge prudente de {valeur} em")
        profondeurs.append(valeur)
    c = {**c, "descente": max(profondeurs)}
    ajust = {"normal": max(100, round(c["normal"] * 100 + 4)), "gras": max(100, round(c["gras"] * 100 + 4))}
    polices = os.path.join(moteur, "assets", "polices") if moteur else os.path.join("assets", "polices")
    return {"titres": titres, "corps": corps, "plancher_pt": 12,
            "pile_svg": ["Carlito", corps, "Liberation Sans", "sans-serif"],
            "mesure": {"normal": os.path.join(polices, "Carlito-Regular.ttf"), "gras": os.path.join(polices, "Carlito-Bold.ttf"),
                       "marge": round(ajust["normal"] / 100, 2), "ajustement": ajust},
            "alias_rendu": {p: s for p, s in ((p, substitut(p)) for p in dict.fromkeys((corps, titres))) if s}}, c


# ------------------------------------------------------------------ rôles
def attribuer(prs, questions):
    """{rôle: slide du modèle}. Cinq slides : leur ordre fait foi. Sinon, le nom des dispositions."""
    slides = list(prs.slides)
    if len(slides) == 5:
        return dict(zip(ROLES, slides))
    trouves = {}
    for slide in slides:
        nom = slide.slide_layout.name.lower()
        role = next((r for r, mots in MOTS.items() if any(m in nom for m in mots)), "contenu")
        trouves.setdefault(role, slide)
    manquants = [r for r in ROLES if r not in trouves]
    questions.append({"cle": "modele", "retenu": {r: s.slide_layout.name for r, s in trouves.items()}, "choix": [],
                      "question": f"Le modèle porte {len(slides)} slides au lieu de cinq (couverture, sommaire, séparateur, contenu, fin). "
                                  + (f"Je n'ai pas trouvé : {', '.join(manquants)}. " if manquants else "")
                                  + "Pouvez-vous fournir un modèle réduit à ces cinq slides, dans cet ordre ?"})
    return trouves


def rang(prs, disposition):
    return next(i for i, d in enumerate(prs.slide_masters[0].slide_layouts) if d.part is disposition.part)


def texte_de(slide, idx):
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == idx and ph.has_text_frame:
            return ph.text_frame.text.strip()
    return ""


def utile(z):
    return z["genre"] not in PIED


def couverture(prs, slide):
    d = slide.slide_layout
    zs = [z for z in zones(d) if utile(z)]
    titre = next((z for z in zs if z["genre"] in ("title", "ctrTitle")), None)
    image = next((z for z in zs if z["genre"] == "pic"), None)
    textes = sorted((z for z in zs if z["genre"] in ("subTitle", "body") and z is not titre), key=lambda z: z["y"])
    sous = next((z for z in textes if z["genre"] == "subTitle"), textes[0] if textes else None)
    o = {"layout": rang(prs, d), "titre": titre["idx"] if titre else 0}
    if sous:
        o["sous_titre"] = sous["idx"]
    # La même couverture, avec ou sans image : deux dispositions qui ne diffèrent que par la zone d'image.
    signature = lambda zz, sans: sorted((z["idx"], z["genre"]) for z in zz if utile(z) and not (sans and z["genre"] == "pic"))
    for i, autre in enumerate(prs.slide_masters[0].slide_layouts):
        if autre.part is d.part:
            continue
        za = zones(autre)
        a_image = any(z["genre"] == "pic" for z in za)
        if image and not a_image and signature(za, False) == signature(zs, True):
            o.update(sans_image=i, image=image["idx"])
            break
        if not image and a_image and signature(za, True) == signature(zs, False):
            o.update(layout=i, sans_image=rang(prs, d), image=next(z["idx"] for z in za if z["genre"] == "pic"))
            break
    else:
        if image:
            o["image"] = image["idx"]
    return o


def agenda(prs, slide):
    d = slide.slide_layout
    zs = [z for z in zones(d) if utile(z)]
    corps = max((z for z in zs if z["genre"] in ("body", "obj")), key=lambda z: z["largeur"] * z["hauteur"])
    titre = next((z for z in zs if z["genre"] in ("title", "ctrTitle")), None)
    defaut = texte_de(slide, titre["idx"]) if titre else ""
    if not defaut and titre and not INVITES.search(titre["invite"]):
        defaut = titre["invite"]
    o = {"seuil_chapitres": 3, "variantes": [{"max": 8, "layout": rang(prs, d)}], "remplissage": "liste", "zone": corps["idx"],
         "titre_defaut": defaut or "Sommaire"}
    numerotation = re.search(r'<a:buAutoNum type="(\w+)"', slide._element.xml)
    if numerotation:
        o["numerotation"] = numerotation.group(1)
    return o


def chapitre(prs, slide, questions):
    d = slide.slide_layout
    zs = [z for z in zones(d) if utile(z) and z["genre"] != "pic"]
    exemple = lambda z: texte_de(slide, z["idx"]) or z["invite"]
    est_numero = lambda z: bool(re.fullmatch(r"\s*\d+\s*\.?\s*", texte_de(slide, z["idx"]) or z["invite"])) \
        or bool(re.search(r"n°|num[ée]ro|number", z["invite"], re.I))
    numero = next((z for z in zs if est_numero(z)), None)
    reste = [z for z in zs if z is not numero]
    titre = next((z for z in reste if z["genre"] in ("title", "ctrTitle")), None) \
        or next((z for z in reste if re.search(r"titre|title", z["invite"], re.I)), None) \
        or (max(reste, key=lambda z: z["largeur"] * z["hauteur"]) if reste else None)
    o = {"layout": rang(prs, d), "titre": titre["idx"] if titre else 0}
    suite = [z for z in reste if z is not titre and abs(z["x"] - titre["x"]) < 0.1 and 0 <= z["y"] - titre["y"] <= titre["hauteur"] + 0.3] if titre else []
    if suite:
        o["titre_ligne_2"] = suite[0]["idx"]
    if numero:
        o["numero"] = numero["idx"]
        modele = exemple(numero)
        if re.fullmatch(r"\s*0\d\s*", modele):
            o["format_numero"] = "{n:02d}"
        elif re.fullmatch(r"\s*\d+\.\s*", modele):
            o["format_numero"] = "{n}."
        elif re.fullmatch(r"\s*\d+\s*", modele):
            o["format_numero"] = "{n}"
        else:
            o["format_numero"] = "Partie {n}" if re.search(r"partie", modele, re.I) else "{n}"
            questions.append({"cle": "ossature.chapitre.format_numero", "retenu": o["format_numero"], "choix": ["Partie {n}", "{n}", "{n:02d}", "{n}."],
                              "question": f"Le séparateur a une zone de numéro (« {modele[:40]} ») sans exemple rempli : "
                                          f"comment l'écrire ? J'ai retenu « {o['format_numero'].format(n=1)} »."})
    return o


def fin(prs, slide):
    d = slide.slide_layout
    zs = sorted((z for z in zones(d) if utile(z) and z["genre"] != "pic"), key=lambda z: z["y"])
    o = {"layout": rang(prs, d)}
    rempli = next((z for z in zs if texte_de(slide, z["idx"])), None)
    titre = next((z for z in zs if z["genre"] in ("title", "ctrTitle")), None)
    porteur = rempli or titre or (zs[0] if zs else None)
    if porteur is None:
        return o
    o["texte"] = porteur["idx"]
    o["texte_defaut"] = texte_de(slide, porteur["idx"]) or (porteur["invite"] if not INVITES.search(porteur["invite"]) else "Merci")
    autres = [z for z in zs if z is not porteur]
    if autres:
        o["zones"] = {nom: z["idx"] for nom, z in zip(("accroche", "texte"), autres)}
    return o


def contenu(prs, slide, masque_xml, graisse_titre, a_pied):
    d = slide.slide_layout
    H, L = po(prs.slide_height), po(prs.slide_width)
    tout = zones(d)
    zs = [z for z in tout if utile(z)]
    titre = next((z for z in zs if z["genre"] in ("title", "ctrTitle")), None)
    corps = max((z for z in zs if z is not titre and z["genre"] in ("body", "obj", "tbl", "chart")), key=lambda z: z["largeur"] * z["hauteur"], default=None)
    if corps is None:                                    # disposition « titre seul » : la zone va du titre au pied
        y = round((titre["y"] + titre["hauteur"] if titre else 1.2) + 0.3, 2)
        corps = {"x": titre["x"] if titre else 0.5, "y": y, "largeur": titre["largeur"] if titre else L - 1.0, "hauteur": H - y - 0.9, "idx": None}
    petits = [z for z in zs if z is not titre and z is not corps and z["genre"] == "body" and z["hauteur"] < 0.7]
    sur = min(petits, key=lambda z: z["y"]) if petits else None
    natifs = fixes(d)
    # Bas de la zone : au-dessus du pied (zones de date, de pied et de numéro, formes fixes du bas), une ligne de sources entre les deux.
    bas = [z["y"] for z in tout if z["genre"] in PIED and z["y"] > H * 0.75] + [b["y"] for b in natifs if b["y"] > H * 0.85]
    limite = min(bas, default=H - 0.35)
    tete = max([z["y"] + z["hauteur"] for z in (titre, sur) if z], default=corps["y"])
    y = round(min(corps["y"], tete + 0.30), 2)
    zone = {"x": corps["x"], "y": y, "largeur": corps["largeur"], "hauteur": round(limite - 0.35 - y, 2)}
    y_sources = round(zone["y"] + zone["hauteur"] + 0.05, 2)
    droite_libre = min([b["x"] for b in natifs if b["y"] < y_sources + 0.3 and b["y"] + b["hauteur"] > y_sources and b["x"] > L / 2],
                       default=zone["x"] + zone["largeur"] + 0.2)
    sources = {"x": zone["x"], "y": y_sources,
               "largeur": round(min(zone["largeur"], droite_libre - 0.2 - zone["x"]), 2), "hauteur": 0.3}
    c = {"layout_titre_seul": rang(prs, d), "sur_titre": sur["idx"] if sur else None, "mention": None,
         "zone": zone, "zone_gabarits": zone, "zone_tableau": zone, "zone_sources": sources}
    if a_pied:
        c["pied_du_modele"] = True
    c["mise_en_forme_du_modele"] = True       # tailles et graisses réglées à la main sur les slides du modèle : reprises
    # Habillage (tampon, étapes) : juste au-dessus de la zone, calé à droite ; si le titre occupe cette bande, au-dessus du titre.
    droite = round(zone["x"] + zone["largeur"], 2)
    if tete <= zone["y"] - 0.28:
        c["habillage"] = {"x_droite": droite, "y": round(zone["y"] - 0.30, 2)}
    elif titre and titre["y"] - 0.33 >= 0.15:
        yh = round(titre["y"] - 0.33, 2)
        genants = [b["x"] for b in natifs if b["y"] < yh + 0.25 and b["y"] + b["hauteur"] > yh and b["x"] > L / 2]
        c["habillage"] = {"x_droite": round(min(genants) - 0.15, 2) if genants else droite, "y": yh}
    if sur is None and titre and titre["y"] - 0.31 >= 0.15:
        x_max = c.get("habillage", {}).get("x_droite", droite) - 2.6 if c.get("habillage", {}).get("y", 9) < titre["y"] else droite
        c["zone_sur_titre"] = {"x": titre["x"], "y": round(titre["y"] - 0.31, 2), "largeur": round(min(8.2, x_max - titre["x"]), 2),
                               "hauteur": 0.25, "taille_pt": 12}
    # Titre prévu en grand corps pour un texte court : le moteur le réduit pour qu'il tienne.
    if titre:
        corps_titre = taille_pt(titre["forme"], masque_xml, "titleStyle")
        if corps_titre >= 28:
            c["titre_ajuste"] = {"largeur_pt": round((titre["largeur"] - 0.2) * 72), "hauteur_pt": round((titre["hauteur"] - 0.1) * 72),
                                 "taille_pt": min(int(corps_titre), 36), "taille_min_pt": 20,
                                 "chasse": round(graisse_titre * 1.05, 2), "interligne": 1.25}
    # Bandes du bas que le modèle occupe lui-même : le contrôle de débordement les ignore.
    bandes = sorted((max(0.0, round(b["x"] / L - 0.02, 2)), min(1.0, round((b["x"] + b["largeur"]) / L + 0.02, 2)))
                    for b in natifs + [z for z in tout if z["genre"] in PIED] if b["y"] + b["hauteur"] > H * 0.955 and b["y"] > H * 0.6)
    fusion = []
    for a, b in bandes:
        if fusion and a <= fusion[-1][1] + 0.03:
            fusion[-1][1] = max(fusion[-1][1], b)
        else:
            fusion.append([a, b])
    return c, fusion


def dispositions_a_purger(prs, employees):
    """Dispositions inutilisées qui portent un objet incorporé partagé : source de fichiers à réparer, à retirer."""
    fautives = [i for i, d in enumerate(prs.slide_masters[0].slide_layouts)
                if i not in employees and any("oleObject" in r.reltype or "/package" in r.reltype for r in d.part.rels.values())]
    if not fautives:
        return None
    debut, fin_ = min(fautives), max(fautives)
    return None if any(debut <= i <= fin_ for i in employees) else [debut, fin_ + 1]


# ------------------------------------------------------------------ assemblage
def analyser(chemin, organisation=None, moteur=None):
    prs = Presentation(chemin)
    questions, rapport = [], []
    masque = prs.slide_masters[0]
    masque_xml = masque._element.xml
    theme, police_titres, police_corps = theme_du_masque(masque)
    roles = attribuer(prs, questions)
    manquants = [r for r in ROLES if r not in roles]
    if "contenu" not in roles or "couverture" not in roles:
        return None, questions, ["Modèle illisible : il manque au moins la couverture ou la slide de contenu."]

    avis = []
    typo, mesures = typographie(police_titres, police_corps, moteur, questions, polices_incorporees(chemin), avis)
    graisse_titre = (chasse(police_titres) or {"gras": 1.12})["gras"]
    a_pied = any(genre(ph) in PIED for s in prs.slides for ph in s.placeholders)
    ossature = {"couverture": couverture(prs, roles["couverture"])}
    if "agenda" in roles:
        ossature["agenda"] = agenda(prs, roles["agenda"])
    if "chapitre" in roles:
        ossature["chapitre"] = chapitre(prs, roles["chapitre"], questions)
    if "fin" in roles:
        ossature["fin"] = fin(prs, roles["fin"])
    cont, bas_natif = contenu(prs, roles["contenu"], masque_xml, graisse_titre, a_pied)
    employees = {cont["layout_titre_seul"]} | {v for o in ossature.values() for k, v in o.items() if k in ("layout", "sans_image")} \
        | {v["layout"] for o in ossature.values() for v in o.get("variantes", [])}
    purge = dispositions_a_purger(prs, employees)
    if purge:
        cont["purger_layouts"] = purge
    nom = organisation or re.sub(r"(?i)\b(template|mod[èe]le|masque|charte)\b|[_\-]+", " ", os.path.splitext(os.path.basename(chemin))[0]).strip() or "Organisation"
    if not organisation:
        questions.append({"cle": "organisation", "retenu": nom, "choix": [],
                          "question": f"Quel nom d'organisation écrire dans les supports ? J'ai lu « {nom} » dans le nom du fichier."})
    rendu = {"bas_natif": bas_natif or [[0.85, 1.0]]}
    if mesures.get("descente"):
        rendu["marge_descente"] = round(mesures["descente"] + 0.02, 2)
    contrat = {
        "nom": re.sub(r"[^a-z0-9]+", "-", nom.lower()).strip("-") + "-supports", "organisation": nom, "version": "1",
        "template": os.path.abspath(chemin) if moteur else os.path.join("assets", os.path.basename(chemin)),
        "typographie": typo, "palette_moteur": palette(masque_xml, theme, questions),
        "ossature": ossature, "contenu": cont, "rendu": rendu,
        "patterns_retenus": {}, "liste_noire": {}, "modules": {"commercial": False},
        "accents_exceptions": [],
    }
    d = lambda i: f"« {prs.slide_masters[0].slide_layouts[i].name.strip()} » (n° {i})"
    z = cont["zone"]
    rapport += [f"# Ce que j'ai lu dans {os.path.basename(chemin)}", "",
                f"- Format : {po(prs.slide_width)} × {po(prs.slide_height)} pouces, {len(masque.slide_layouts)} dispositions, {len(prs.slides)} slides d'exemple.",
                f"- Polices : {police_titres} pour les titres, {police_corps} pour le texte.",
                f"- Couleurs : principale #{contrat['palette_moteur']['marque']}, accent #{contrat['palette_moteur']['accent']}.",
                f"- Couverture : {d(ossature['couverture']['layout'])}" + (f", sans image : {d(ossature['couverture']['sans_image'])}" if "sans_image" in ossature["couverture"] else "") + ".",
                *([f"- Sommaire : {d(ossature['agenda']['variantes'][0]['layout'])}, une ligne par chapitre."] if "agenda" in ossature else []),
                *([f"- Séparateur : {d(ossature['chapitre']['layout'])}" + (f", numéro écrit « {ossature['chapitre']['format_numero'].format(n=1)} »" if "format_numero" in ossature["chapitre"] else "") + "."] if "chapitre" in ossature else []),
                f"- Contenu : {d(cont['layout_titre_seul'])}, zone utile de {z['largeur']} × {z['hauteur']} pouces à partir de {z['y']} du haut"
                + (", ligne sous le titre reprise comme sur-titre" if cont["sur_titre"] is not None else ", sur-titre posé au-dessus du titre" if "zone_sur_titre" in cont else ", pas de sur-titre") + ".",
                *([f"- Fin : {d(ossature['fin']['layout'])}, texte par défaut « {ossature['fin'].get('texte_defaut', '')} »."] if "fin" in ossature else []),
                *(["- Pied de page (date, texte, numéro) : repris des slides du modèle."] if a_pied else []),
                *([f"- Dispositions {purge[0]} à {purge[1] - 1} : inutilisées et porteuses d'un objet incorporé, retirées des fichiers produits."] if purge else []),
                *([f"- Absent du modèle : {', '.join(manquants)}."] if manquants else []),
                *[f"- AVIS - {a}." for a in avis],
                "", f"## À confirmer ({len(questions)})", ""] + [f"{i}. {q['question']}" for i, q in enumerate(questions, 1)]
    return contrat, questions, rapport


def appliquer(contrat, questions, reponses):
    """Reporte les réponses de l'utilisateur ({chemin.de.la.valeur: valeur}) dans le contrat. Rend les refus."""
    refus = []
    for cle, valeur in reponses.items():
        if cle == "nom":
            continue
        if cle.startswith("palette_moteur."):
            valeur = str(valeur).lstrip("#").upper()
            if not re.fullmatch(r"[0-9A-F]{6}", valeur):
                refus.append(f"{cle} : « {valeur} » n'est pas une couleur en six caractères hexadécimaux")
                continue
        noeud, chemin = contrat, cle.split(".")
        for etape in chemin[:-1]:
            noeud = noeud.setdefault(etape, {}) if isinstance(noeud, dict) else None
            if noeud is None:
                break
        if not isinstance(noeud, dict):
            refus.append(f"{cle} : ce chemin n'existe pas dans le contrat")
            continue
        noeud[chemin[-1]] = valeur
        if cle == "organisation":
            contrat["nom"] = re.sub(r"[^a-z0-9]+", "-", str(valeur).lower()).strip("-") + "-supports"
    if "nom" in reponses:
        contrat["nom"] = re.sub(r"[^a-z0-9-]+", "-", str(reponses["nom"]).lower()).strip("-")
    questions[:] = [q for q in questions if q["cle"] not in reponses]
    return refus


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("modele")
    a.add_argument("-o", "--sortie", required=True)
    a.add_argument("--organisation")
    a.add_argument("--reponses", help="fichier JSON des réponses de l'utilisateur : {chemin.de.la.valeur: valeur}")
    a.add_argument("--moteur", help="dossier du skill moteur : écrit des chemins absolus, pour un essai avant assemblage du paquet")
    o = a.parse_args()
    contrat, questions, rapport = analyser(o.modele, o.organisation, o.moteur and os.path.abspath(o.moteur))
    os.makedirs(o.sortie, exist_ok=True)
    if contrat and o.reponses:
        with open(o.reponses, encoding="utf-8") as f:
            reponses = json.load(f)
        refus = appliquer(contrat, questions, reponses)
        coupe = rapport.index(next(l for l in rapport if l.startswith("## À confirmer")))
        rapport = rapport[:coupe] + [f"## Réponses reportées ({len(reponses) - len(refus)})", ""] + [f"- `{k}` : {v}" for k, v in reponses.items()] \
            + [f"- REFUS : {r}" for r in refus] + ["", f"Nom du skill : `{contrat['nom']}`.", "", f"## Reste à confirmer ({len(questions)})", ""] \
            + [f"{i}. {q['question']}" for i, q in enumerate(questions, 1)]
    if contrat:
        with open(os.path.join(o.sortie, "contrat.json"), "w", encoding="utf-8") as f:
            json.dump(contrat, f, ensure_ascii=False, indent=1)
    with open(os.path.join(o.sortie, "questions.json"), "w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=1)
    with open(os.path.join(o.sortie, "analyse.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rapport) + "\n")
    print("\n".join(rapport))
    if not contrat:
        sys.exit(1)


if __name__ == "__main__":
    main()

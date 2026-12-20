#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gabarits de slides du skill de supports.

Un gabarit est une slide entière déjà composée : le plan ne fournit que le contenu.
Chaque fonction contrôle son contenu puis renvoie le HTML de la zone de contenu
(1191 x 517 px, soit la zone utile du layout « Headline only » du masque de l'organisation).
La mise en page est calculée par le navigateur, jamais par le plan.

Ajouter un gabarit : écrire sa fonction, l'inscrire dans GABARITS, ajouter ses règles
CSS dans assets/gabarits-css.txt, puis le décrire dans reference/gabarits.md. Le HTML ne doit employer que
ce que `dom2pptx.py` sait déposer (voir l'en-tête de ce fichier).
"""
import html
import math
import os
import pathlib
import re
from langue import anglais, t as traduire
import charte
import teintes

# Constantes des f-strings (pas de barre oblique inverse dans une expression avant Python 3.12).
_NUMERO = re.compile(r"^\s*\d+\s*[.):–-]\s*")
_TIRETS = ' stroke-dasharray="7 5"'
MOINS = "\u2212"

ZONE_L = round(charte.ZONE_GABARITS["largeur"] * 96) if charte.ZONE_GABARITS else 1191
ZONE_H = round(charte.ZONE_GABARITS["hauteur"] * 96) if charte.ZONE_GABARITS else 517

MARQUE, PROFOND, NUIT, ACCENT = teintes.teinte("marque"), teintes.teinte("profond"), teintes.teinte("encre"), teintes.teinte("accent")


class ErreurPlan(ValueError):
 """Contenu de gabarit absent, mal formé ou hors capacité : le message dit quoi corriger."""


def typo(texte):
 """Typographie française : apostrophe courbe, espaces insécables avant : ; ? ! et dans « »."""
 t = str(texte).strip().replace("'", "’")
 t = re.sub(r" ([:;?!»])", " \\1", t)
 return t.replace("« ", "« ")


def e(texte):
 return html.escape(typo(texte), quote=True)


def riche(texte):
 """Texte courant : `**gras**` est le seul balisage admis."""
 return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e(texte))


def exiger(condition, message):
 if not condition:
  raise ErreurPlan(message)


def champ(c, cle, ou, obligatoire=True):
 v = c.get(cle) if isinstance(c, dict) else None
 if obligatoire:
  exiger(v not in (None, "", [], {}), f"{ou} : `{cle}` manque")
 return v


def liste(c, cle, mini, maxi, ou):
 v = champ(c, cle, ou)
 exiger(isinstance(v, list) and mini <= len(v) <= maxi,
  f"{ou} : `{cle}` attend {mini} à {maxi} éléments, {len(v) if isinstance(v, list) else 'pas une liste'} fourni(s)")
 return v


def paires(valeur, ou, maxi):
 """Liste de couples [libellé, texte]."""
 valeur = valeur or []
 exiger(isinstance(valeur, list) and len(valeur) <= maxi and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in valeur),
  f"{ou} : attend au plus {maxi} couples [libellé, texte]")
 return valeur


COURBES = ('<svg data-deco viewBox="0 0 420 220" aria-label=""><path d="M-10 60C120 190 300 210 440 120" fill="none" '
  f'stroke="{ACCENT}" stroke-width="1.6"/><path d="M190 230C230 150 320 80 430 60" fill="none" stroke="#fff" stroke-width="1.4"/></svg>')

ICONES = {
 "couvert": ("Couvert", '<circle cx="10" cy="10" r="10" fill="' + teintes.teinte("accent_sombre") + '"/><path d="M5.5 10.4l3 3 6-6.4" fill="none" stroke="#fff" '
      'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'),
 "partiel": ("Partiel", f'<circle cx="10" cy="10" r="9" fill="#fff" stroke="{MARQUE}" stroke-width="2"/>'
      f'<path d="M10 1a9 9 0 0 1 0 18z" fill="{MARQUE}"/>'),
 "a_qualifier": ("À qualifier", '<circle cx="10" cy="10" r="10" fill="' + teintes.teinte("oppose") + '"/><path d="M10 5v6.2" stroke="#fff" stroke-width="2.4" '
        'stroke-linecap="round"/><circle cx="10" cy="14.6" r="1.4" fill="#fff"/>'),
 "absent": ("Absent", '<circle cx="10" cy="10" r="10" fill="' + teintes.teinte("encre+34") + '"/><path d="M6.4 6.4l7.2 7.2M13.6 6.4l-7.2 7.2" stroke="#fff" '
      'stroke-width="2.2" stroke-linecap="round"/>'),
}
LEGENDE_DEFAUT = {"couvert": "couvert", "partiel": "partiel", "a_qualifier": "à qualifier", "absent": "absent"}


def icone(statut, ou):
 exiger(statut in ICONES, f"{ou} : statut `{statut}` inconnu ({', '.join(ICONES)})")
 alt, dessin = ICONES[statut]
 return f'<svg class="st" aria-label="{alt}" viewBox="0 0 20 20">{dessin}</svg>'


def bande(texte, etiquette="À retenir"):
 return f'<div class="ret" data-centrev="1" data-champ="a_retenir"><b>{e(traduire(etiquette))}</b>{riche(texte)}</div>' if texte else ""


def puces(points, ou, mini=2, maxi=5):
 exiger(isinstance(points, list) and mini <= len(points) <= maxi, f"{ou} : `points` attend {mini} à {maxi} lignes")
 return "<ul class='pts'>" + "".join(f"<li>{riche(p)}</li>" for p in points) + "</ul>"


def these_et_lignes(c, ctx):
 """Une thèse sur aplat à gauche, 2 à 4 options comparées à droite (logo, message, détails)."""
 ou = "these-et-lignes"
 th = champ(c, "these", ou)
 lignes = liste(c, "lignes", 2, 4, ou)
 avec_logo = any(l.get("logo") for l in lignes)
 out = [f'<div class="s1"><div class="these" data-groupe="these" data-champ="these"><small>{e(th.get("etiquette") or traduire("Ce qui décide"))}</small>'
  f'<p class="g">{e(champ(th, "phrase", ou + ".these"))}</p>{COURBES}'
  f'<p class="n">{riche(th.get("note") or "")}</p></div>'
  f'<div class="offres n{len(lignes)}{"" if avec_logo else " sanslogo"}">']
 for i, l in enumerate(lignes):
  o = f"{ou}.lignes[{i}]"
  logo = ctx.logo(l.get("logo"), l.get("nom")) if l.get("logo") else ""
  details = "".join(f"<dt>{e(a)}</dt><dd>{riche(b)}</dd>" for a, b in paires(l.get("details"), o + ".details", 3))
  out.append(f'<div class="o" data-groupe="ligne_{i}" data-champ="lignes[{i}]">{("<div class=lg>" + logo + "</div>") if avec_logo else ""}'
    f'<div><h2>{e(champ(l, "nom", o))}</h2><p class="fit">{e(champ(l, "message", o))}</p></div>'
    f'<dl>{details}</dl></div>')
 return "".join(out) + "</div></div>"


def matrice_statuts(c, ctx):
 """Critères en lignes, 2 à 4 options en colonnes, un statut et un texte court par case."""
 ou = "matrice-statuts"
 cols = liste(c, "colonnes", 2, 4, ou)
 lignes = liste(c, "lignes", 3, 7, ou)
 tete = f'<div>{e(c.get("critere") or "Critère")}</div>'
 for j, col in enumerate(cols):
  col = col if isinstance(col, dict) else {"nom": col}
  logo = ctx.logo(col.get("logo"), col.get("nom")) if col.get("logo") else ""
  tete += f'<div data-champ="colonnes[{j}]">{logo}{e(champ(col, "nom", f"{ou}.colonnes[{j}]"))}</div>'
 corps, vus = "", []
 for i, l in enumerate(lignes):
  o = f"{ou}.lignes[{i}]"
  cellules = champ(l, "cellules", o)
  exiger(len(cellules) == len(cols), f"{o} : {len(cellules)} cellule(s) pour {len(cols)} colonne(s). "
   "`colonnes` ne décrit que les options comparées ; le libellé de ligne va dans `libelle`.")
  corps += f'<div class="r{" hl" if l.get("accent") else ""}" data-champ="lignes[{i}]"><div class="rl">{e(champ(l, "libelle", o))}</div>'
  for cel in cellules:
   cel = cel if isinstance(cel, dict) else {"texte": cel}
   st = cel.get("statut")
   if st and st not in vus:
    vus.append(st)
   corps += f'<div class="c">{icone(st, o) if st else ""}<span>{riche(cel.get("texte") or "")}</span></div>'
  corps += "</div>"
 libelles = {**LEGENDE_DEFAUT, **(c.get("legende") or {})}
 legende = "".join(f"<span>{icone(s, ou)}{e(libelles[s])}</span>" for s in ICONES if s in vus)
 bas = f'<div class="bas"><div class="leg">{legende}</div>{bande(c.get("a_retenir"))}</div>' if (legende or c.get("a_retenir")) else ""
 return (f'<div class="s2" style="--n:{len(cols)}"><div class="h">{tete}</div><div class="m">{corps}</div>{bas}</div>')


def entonnoir_et_recommandation(c, ctx):
 """3 ou 4 filtres successifs à gauche, la recommandation sur aplat à droite."""
 ou = "entonnoir-et-recommandation"
 etapes = liste(c, "etapes", 3, 4, ou)
 rec = champ(c, "recommandation", ou)
 n, out = len(etapes), ['<div class="s3"><div class="filtres">']
 for i, et in enumerate(etapes):
  o = f"{ou}.etapes[{i}]"
  largeur = round(400 - i * 110 / (n - 1))
  out.append(f'<div class="f" style="--w:{largeur}px" data-champ="etapes[{i}]"><div class="b"><i>{i + 1}</i>'
    f'<strong>{e(_NUMERO.sub("", str(champ(et, "titre", o))))}</strong></div>{puces(et.get("points"), o, 1, 3)}</div>')
 criteres = "".join(f"<dt>{e(a)}</dt><dd>{riche(b)}</dd>" for a, b in paires(rec.get("criteres"), ou + ".recommandation.criteres", 3))
 out.append(f'</div><div class="reco" data-champ="recommandation"><small>{e(rec.get("etiquette") or "Recommandation")}</small>'
   f'<p>{e(champ(rec, "phrase", ou + ".recommandation"))}</p>{f"<dl>{criteres}</dl>" if criteres else "<span></span>"}</div></div>')
 return "".join(out)


def chiffres_cles(c, ctx):
 """3 ou 4 chiffres hiérarchisés (1 Hero sombre + 2/3 cartes claires alignées par grille fixe)."""
 ou = "chiffres-cles"
 chiffres = liste(c, "chiffres", 3, 4, ou)
 has_acc = any(ch.get("accent") for ch in chiffres)
 cartes = ""
 for i, ch in enumerate(chiffres):
  o = f"{ou}.chiffres[{i}]"
  est_hero = bool(ch.get("accent")) if has_acc else (i == 0)
  tag = f'<div class="ck-tag">{maj(ch["etiquette"])}</div>' if ch.get("etiquette") else '<div class="ck-tag"></div>'
  detail = f'<p class="ck-det">{riche(ch["detail"])}</p>' if ch.get("detail") else '<p class="ck-det"></p>'
  cartes += (f'<div class="ck-card{" hero" if est_hero else ""}" data-groupe="kpi_{i}" data-champ="chiffres[{i}]">'
    f'{tag}<p class="ck-val">{e(champ(ch, "valeur", o))}</p>'
    f'<p class="ck-lib">{e(champ(ch, "libelle", o))}</p><div class="ck-sep"></div>{detail}</div>')
 return (f'<div class="s4-v2"><div class="ck-grid n{len(chiffres)}">{cartes}</div>{bande(c.get("a_retenir"))}</div>')

def avant_apres(c, ctx):
 """Deux états face à face : départ en clair, cible sur aplat ; libellé de dimension facultatif par ligne."""
 ou = "avant-apres"
 dims_communes = c.get("dimensions") or []
 blocs = ""
 for cle, defaut in (("avant", "Aujourd’hui"), ("apres", "Cible")):
  b = champ(c, cle, ou)
  pts = liste(b, "points", 2, 5, f"{ou}.{cle}")
  lignes_html = ""
  for idx, pt in enumerate(pts):
   if isinstance(pt, dict):
    dim = pt.get("dimension") or (dims_communes[idx] if idx < len(dims_communes) else "")
    txt_p = champ(pt, "texte", f"{ou}.{cle}.points[{idx}]")
   else:
    dim = dims_communes[idx] if idx < len(dims_communes) else ""
    txt_p = pt
   if dim:
    lignes_html += f'<div class="aa-row"><div class="aa-dim">{maj(dim)}</div><div class="aa-txt">{riche(txt_p)}</div></div>'
   else:
    lignes_html += f'<div><p>{riche(txt_p)}</p></div>'
  blocs += (f'<div class="{cle}" data-groupe="bloc_{cle}" data-champ="{cle}"><small>{e(b.get("etiquette") or defaut)}</small>'
    f'<p class="t">{e(champ(b, "titre", f"{ou}.{cle}"))}</p><div class="lgn">{lignes_html}</div></div>')
 fleche = '<div class="pivot" data-groupe="pivot"><div class="fl"></div></div>'
 return f'<div class="s5"><div class="cols">{blocs}{fleche}</div>{bande(c.get("a_retenir"))}</div>' 

def phrase_forte(c, ctx):
 """Une phrase seule sur aplat pleine largeur, appuyée par 0 à 3 faits chiffrés."""
 ou = "phrase-forte"
 appuis = c.get("appuis") or []
 exiger(isinstance(appuis, list) and len(appuis) <= 3, f"{ou} : `appuis` attend au plus 3 éléments")
 bas = ""
 for i, a in enumerate(appuis):
  o = f"{ou}.appuis[{i}]"
  bas += (f'<div class="ap" data-champ="appuis[{i}]"><p class="v">{e(champ(a, "valeur", o))}</p>'
    f'<p class="l">{riche(champ(a, "libelle", o))}</p></div>')
 complement = f'<p class="cp">{riche(c["complement"])}</p>' if c.get("complement") else "<span></span>"
 arcs = ('<svg data-deco viewBox="0 0 1191 400" preserveAspectRatio="none" aria-label=""><path d="M610 410C770 360 1010 300 1200 120" fill="none" '
   f'stroke="{ACCENT}" stroke-width="1.8" vector-effect="non-scaling-stroke"/><path d="M930 410C1000 320 1100 250 1200 215" fill="none" '
   'stroke="#fff" stroke-width="1.4" vector-effect="non-scaling-stroke"/></svg>')
 return (f'<div class="s6{"" if appuis else " seule"}"><div class="aplat" data-champ="phrase">{arcs}'
   f'<small>{e(c.get("etiquette") or traduire("Notre conviction"))}</small><p class="ph">{e(champ(c, "phrase", ou))}</p>{complement}</div>'
   f'{f"""<div class="appuis" style="--n:{len(appuis)}">{bas}</div>""" if appuis else ""}</div>')


def _nombre(v, ou):
 exiger(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0, f"{ou} : `valeur` attend un nombre positif (l'unité se donne dans `unite`)")
 return v


def _fr(v):
 """Nombre à la française : espace insécable des milliers, virgule décimale."""
 texte = f"{v:,.1f}" if isinstance(v, float) and v != int(v) else f"{int(v):,}"
 return texte.replace(",", " ").replace(".", ",")


def barres_classees(c, ctx):
 """Graphique : 3 à 8 barres horizontales classées, les barres du message accentuées, un chiffre clé sur aplat."""
 ou = "barres-classees"
 series = liste(c, "series", 3, 8, ou)
 unite = str(c.get("unite") or "")
 longue = len(unite) > 3
 maxi = max(_nombre(s_.get("valeur"), f"{ou}.series[{i}]") for i, s_ in enumerate(series))
 exiger(maxi > 0, f"{ou} : toutes les valeurs sont nulles")
 lignes = ""
 for i, s_ in enumerate(series):
  o = f"{ou}.series[{i}]"
  part = max(0.012, s_["valeur"] / maxi)
  lignes += (f'<div class="bl{" acc" if s_.get("accent") else ""}" data-champ="series[{i}]"><p class="lb">{e(champ(s_, "libelle", o))}</p>'
    f'<div class="piste"><div class="ba" style="width:calc((100% - 112px) * {part:.4f})"></div>'
    f'<p class="vl">{e(_fr(s_["valeur"]) + (" " + unite if unite and not longue else ""))}</p></div></div>')
 note = f'<p class="nt" data-champ="note">{riche(c["note"])}</p>' if c.get("note") else ""
 cle = c.get("cle")
 panneau = ""
 if cle:
  panneau = (f'<div class="cle" data-champ="cle">{COURBES}<small>{e(cle.get("etiquette") or traduire("À retenir"))}</small>'
    f'<p class="kv">{e(champ(cle, "valeur", ou + ".cle"))}</p><p class="kl">{riche(champ(cle, "libelle", ou + ".cle"))}</p>'
    f'<p class="kn">{riche(cle.get("note") or "")}</p></div>')
 legende = f'<p class="un">en {e(unite)}</p>' if longue else "<span></span>"
 return (f'<div class="s7{" aveccle" if cle else ""}"><div class="gra">{legende}<div class="brs n{len(series)}">{lignes}</div>{note}</div>{panneau}</div>')


TEINTES = (teintes.teinte("marque+63"), teintes.teinte("marque+79"), teintes.teinte("marque+88"), teintes.teinte("marque+93"))


def repartition(c, ctx):
 """Graphique : 2 à 5 parts d'un tout, en barre segmentée et en cartes ; la part du message est accentuée."""
 ou = "repartition"
 parts = liste(c, "parts", 2, 5, ou)
 total = sum(_nombre(p.get("valeur"), f"{ou}.parts[{i}]") for i, p in enumerate(parts))
 exiger(total > 0, f"{ou} : la somme des parts est nulle")
 unite = c.get("unite", "%")
 if unite == "%":
  exiger(abs(total - 100) <= 1, f"{ou} : les parts font {total} et non 100 ; corriger les valeurs, ou donner une autre `unite` pour des valeurs brutes")
 segments, cartes, claires = "", "", iter(TEINTES)
 for i, p in enumerate(parts):
  o = f"{ou}.parts[{i}]"
  pct = round(100 * p["valeur"] / total)
  acc = bool(p.get("accent"))
  teinte = "" if acc else f"background:{next(claires)};"
  chiffre = f"{_fr(p['valeur'])} {unite}" if unite else _fr(p["valeur"])
  segments += (f'<div class="sg{" acc" if acc else ""}" style="flex:{max(p["valeur"], total * 0.03):.3f};{teinte}">'
     f'{f"<p>{pct}&nbsp;%</p>" if pct >= 7 else ""}</div>')
  details = p.get("details") or []
  exiger(isinstance(details, list) and len(details) <= 3, f"{o} : `details` attend au plus 3 lignes")
  cartes += (f'<div class="ca{" acc" if acc else ""}" data-groupe="part_{i}" data-champ="parts[{i}]"><div class="pt" style="{teinte}"></div>'
    f'<p class="cv">{e(chiffre)}</p><p class="cl">{e(champ(p, "libelle", o))}</p>'
    + "".join(f'<p class="cd">{riche(d)}</p>' for d in details) + "</div>")
 return (f'<div class="s8"><div class="seg">{segments}</div><div class="cartes" style="--n:{len(parts)}">{cartes}</div>'
   f'{bande(c.get("a_retenir"))}</div>')


JALONS = {
 "atelier": ("Atelier", '<circle cx="8" cy="8" r="3.2"/><circle cx="17" cy="9" r="2.6"/><path d="M2.5 20c0-3.6 2.4-6 5.5-6s5.5 2.4 5.5 6M14.5 14.6c.8-.4 1.6-.6 2.5-.6 2.6 0 4.5 2 4.5 5"/>'),
 "entretien": ("Entretien", '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20.5c0-4.2 3.2-7 7.5-7s7.5 2.8 7.5 7"/>'),
 "restitution": ("Restitution", '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M12 16v4M8 20.5h8"/><path d="M7 12.5l3.2-3.2 2.6 2.2L17 8" stroke="' + teintes.teinte("accent") + '"/>'),
 "arbitrage": ("Arbitrage", '<path d="M12 2.5l9.5 9.5-9.5 9.5L2.5 12z"/><path d="M8 12.2l2.8 2.8 5.2-5.6" stroke="' + teintes.teinte("accent") + '"/>'),
 "jalon": ("Jalon", '<path d="M6 21V3.5M6 4.5h11l-2.6 4 2.6 4H6"/>'),
}
FORMATS = {"powerpoint": "PPT", "ppt": "PPT", "word": "WORD", "excel": "EXCEL", "pdf": "PDF", "sharepoint": "SITE", "web": "WEB"}
ICONES_FORMAT = {"powerpoint": ("powerpoint", "PowerPoint"), "ppt": ("powerpoint", "PowerPoint"), "pptx": ("powerpoint", "PowerPoint"),
    "word": ("word", "Word"), "doc": ("word", "Word"), "docx": ("word", "Word"),
    "excel": ("excel", "Excel"), "xls": ("excel", "Excel"), "xlsx": ("excel", "Excel"), "pdf": ("pdf", "PDF")}
DOSSIER_FORMATS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "formats")


def _format(nom):
 """Marque du format d'un livrable : son icône si elle existe, sinon une étiquette en texte."""
 cle_format = str(nom or "").strip().lower()
 fichier, lu = ICONES_FORMAT.get(cle_format, (None, None))
 chemin = os.path.join(DOSSIER_FORMATS, f"{fichier}.png") if fichier else ""
 if fichier and os.path.isfile(chemin):
  return f'<img class="pl-ic" src="{html.escape(pathlib.Path(chemin).resolve().as_uri())}" alt="Format {lu}">'
 return f'<span class="pl-bd">{e(FORMATS.get(cle_format, str(nom or "DOC").upper()[:6]))}</span>'


def _picto(type_, taille=24):
 alt, dessin = JALONS[type_]
 return (f'<svg class="pl-jp" aria-label="{alt}" viewBox="0 0 24 24" width="{taille}" height="{taille}" fill="none" stroke="{MARQUE}" '
   f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{dessin}</svg>')


def planning(c, ctx):
 """Planning : 2 à 5 phases sur 3 à 8 périodes, avec jalons, livrables et ligne de pilotage."""
 ou = "planning"
 periodes = liste(c, "periodes", 3, 8, ou)
 phases = liste(c, "phases", 2, 5, ou)
 n = len(periodes)

 def ligne(v, quoi, o, fin=False):
  exiger(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= n - 1 and (v * 2) == int(v * 2),
   f"{o} : `{quoi}` = {v!r} ; attendu un rang de période de 0 à {n - 1} (les demi-périodes s'écrivent 0.5, 1.5…)")
  return 2 + int(round(v * 2))

 grille = f"grid-template-columns:236px repeat({2 * n},minmax(0,1fr))"
 tete = f'<div class="pl-t" style="{grille}">'
 if c.get("bandeau"):
  tete += f'<div class="pl-an" style="grid-column:2/-1">{e(c["bandeau"])}</div>'
 tete += "".join(f'<div class="pl-mo" style="grid-column:{2 + 2 * i}/span 2">{e(m)}</div>' for i, m in enumerate(periodes)) + "</div>"
 corps, vus, formats_vus = "", [], []
 for i, ph in enumerate(phases):
  o = f"{ou}.phases[{i}]"
  d, f = ligne(champ(ph, "debut", o, False) if ph.get("debut") is not None else 0, "debut", o), ligne(ph.get("fin", ph.get("debut", 0)), "fin", o)
  exiger(f >= d, f"{o} : `fin` précède `debut`")
  jalons, livrables = ph.get("jalons") or [], ph.get("livrables") or []
  exiger(len(jalons) <= n and len(livrables) <= 3, f"{o} : au plus {n} jalons et 3 livrables par phase")
  exiger(len(phases) < 5 or not livrables, f"{o} : à 5 phases, le planning ne porte que des jalons ; retirer les `livrables` "
   "(les citer dans l'objectif de la phase) ou regrouper deux phases")
  cols = [j.get("col") for j in jalons]
  exiger(len(set(cols)) == len(cols), f"{o} : deux jalons sur la même période ; les fusionner ou en décaler un d'une demi-période")
  rangs = 2 + len(livrables)
  corps += (f'<div class="pl-ph{" pl-pair" if i % 2 else ""}" style="{grille}" data-champ="phases[{i}]">'
    + "".join(f'<div class="pl-sep" style="left:calc(236px + (100% - 236px) * {k} / {n})"></div>' for k in range(1, n))
    + f'<div class="pl-lib" style="grid-row:1/span {rangs}"><p class="pl-pt">{e(champ(ph, "titre", o))}</p>'
    f'<p class="pl-po">{riche(ph.get("objectif") or "")}</p></div>'
    f'<div class="pl-bar" style="grid-column:{d}/{f + 2};grid-row:1"></div>')
  for k, j in enumerate(jalons):
   oj = f"{o}.jalons[{k}]"
   t = j.get("type") or "jalon"
   exiger(t in JALONS, f"{oj} : type `{t}` inconnu ({', '.join(JALONS)})")
   if t not in vus:
    vus.append(t)
   corps += (f'<div class="pl-ja" style="grid-column:{ligne(j.get("col"), "col", oj)}/span 2;grid-row:2">{_picto(t)}'
     f'<p>{e(champ(j, "libelle", oj))}</p></div>')
  for k, lv in enumerate(livrables):
   ol = f"{o}.livrables[{k}]"
   col = ligne(lv.get("col"), "col", ol)
   a_droite = col >= 2 + 2 * (n - 1)
   if str(lv.get("format") or "").strip().lower() not in formats_vus:
    formats_vus.append(str(lv.get("format") or "").strip().lower())
   corps += (f'<div class="pl-lv{" pl-dr" if a_droite else ""}" style="grid-column:{"2/-1" if a_droite else f"{col}/-1"};grid-row:{3 + k}">'
     f'{_format(lv.get("format"))}<p>{e(champ(lv, "libelle", ol))}</p></div>')
  corps += "</div>"
 pied = ""
 pil = c.get("pilotage")
 if pil:
  points = "".join(f'<div class="pl-pp" style="grid-column:{ligne(x, "points", ou + ".pilotage")}/span 2"><i></i></div>' for x in (pil.get("points") or []))
  pied = (f'<div class="pl-pil" style="{grille}" data-champ="pilotage"><div class="pl-lib"><p class="pl-pt">{e(pil.get("titre") or "Pilotage")}</p>'
    f'<p class="pl-po">{riche(pil.get("detail") or "")}</p></div>{points}</div>')
 legende = "".join(f"<span>{_picto(t, 17)}{JALONS[t][0]}</span>" for t in JALONS if t in vus)
 if any(ph.get("livrables") for ph in phases):
  legende += f'<span>{"".join(list(dict.fromkeys(_format(f) for f in formats_vus))[:4])}Livrable et son format</span>'
 return (f'<div class="s9{" pl-dense" if len(phases) >= 4 else ""}" style="--p:{len(phases)}"><div class="pl-lgd">{legende}</div>{tete}'
   f'<div class="pl-phs">{corps}</div>{pied}</div>')


MATURITES = {"mur": ("Mûr", "vert"), "en_essor": ("En essor", "violet"), "emergent": ("Émergent", "ambre")}


def maj(texte):
 """Petite étiquette en capitales : le convertisseur ne reprend pas `text-transform`."""
 return e(str(texte).upper())


def etiquette(valeur, ou):
 """Étiquette de maturité : une clé de MATURITES, ou {"texte": ..., "ton": "vert" | "violet" | "ambre"}."""
 if not valeur:
  return ""
 if isinstance(valeur, dict):
  texte, ton = champ(valeur, "texte", ou + ".maturite"), valeur.get("ton", "violet")
 else:
  exiger(valeur in MATURITES, f"{ou} : maturité `{valeur}` inconnue ({', '.join(MATURITES)}), ou donner {{\"texte\", \"ton\"}}")
  texte, ton = MATURITES[valeur]
  texte = traduire(texte)
 exiger(ton in ("vert", "violet", "ambre"), f"{ou} : ton `{ton}` inconnu (vert, violet, ambre)")
 exiger(len(str(texte)) <= 14, f"{ou} : étiquette « {texte} » trop longue (14 caractères au plus)")
 return f'<span class="etq {ton}">{e(texte)}</span>'


def jauges(criteres, notes, ou):
 """Jauges à trois points : une ligne par critère, note de 0 à 3."""
 if not notes:
  return ""
 exiger(isinstance(criteres, list) and 1 <= len(criteres) <= 4, f"{ou} : `criteres` attend 1 à 4 libellés pour les jauges")
 exiger(isinstance(notes, list) and len(notes) == len(criteres) and all(isinstance(n, int) and 0 <= n <= 3 for n in notes),
  f"{ou} : `jauges` attend {len(criteres)} note(s) entière(s) de 0 à 3, une par critère")
 lignes = "".join(f'<span class="jl">{e(c)}</span><span class="jp">' + "".join(f'<u class="{"p" if k < n else "v"}"></u>' for k in range(3)) + "</span>"
     for c, n in zip(criteres, notes))
 return f'<div class="jg">{lignes}</div>'


def colonne_constat(c, ou):
 """Colonne violette : étiquette, chiffre-héros, légende, un ou deux paragraphes, source."""
 textes = c.get("texte") or []
 textes = [textes] if isinstance(textes, str) else textes
 exiger(len(textes) <= 2, f"{ou} : `texte` attend au plus 2 paragraphes")
 exiger(len(str(champ(c, "valeur", ou))) <= 9, f"{ou} : `valeur` trop longue pour un chiffre-héros (9 caractères au plus)")
 return (f'<div class="col" data-groupe="constat" data-champ="constat"><small>{maj(c.get("etiquette") or traduire("Le constat"))}</small>'
   f'<div class="hv">{e(c["valeur"])}</div><div class="hl">{riche(champ(c, "legende", ou))}</div>'
   + ('<div class="sep"></div>' + "".join(f"<p>{riche(t)}</p>" for t in textes) if textes else "")
   + (f'<div class="src">{e(c["source"])}</div>' if c.get("source") else "") + "</div>")


def constat_et_echelle(c, ctx):
 """Un constat chiffré en colonne à gauche, 3 à 5 niveaux numérotés et gradués à droite (échelle de maturité, stepper)."""
 ou = "constat-et-echelle"
 niveaux = liste(c, "niveaux", 3, 5, ou)
 lignes = ""
 for i, n in enumerate(niveaux):
  o = f"{ou}.niveaux[{i}]"
  comp = n.get("complement")
  if comp:
   comp = comp if isinstance(comp, dict) else {"etiquette": comp[0], "texte": comp[1]}
   comp = f'<div class="e-p"><b>{maj(champ(comp, "etiquette", o + ".complement"))}</b><span>{riche(champ(comp, "texte", o + ".complement"))}</span></div>'
  lignes += (f'<div class="e-r ombre{"" if comp else " court"}" data-groupe="niveau_{i}" data-champ="niveaux[{i}]"><div class="e-n t{round(3 * i / (len(niveaux) - 1))}">{i + 1}</div>'
    f'<div class="e-t"><b>{e(champ(n, "nom", o))}</b><span>{riche(champ(n, "texte", o))}</span></div>{comp or ""}'
    f'<div class="e-q">{etiquette(n.get("maturite"), o)}</div></div>')
 return (f'<div class="ce">{colonne_constat(champ(c, "constat", ou), ou + ".constat")}'
   f'<div class="ech m{len(niveaux)}"><div class="rail"></div>{lignes}</div></div>')


def options_cartes(c, ctx):
 """2 ou 3 options en cartes ombrées, avec jauges à trois points ; l'option `recommande` est mise en avant (pricing table)."""
 ou = "options-cartes"
 options = liste(c, "options", 2, 3, ou)
 criteres = c.get("criteres") or []
 reco = [o for o in options if o.get("recommande")]
 exiger(len(reco) <= 1, f"{ou} : une seule option peut porter `recommande`")
 if any(o.get("jauges") for o in options):
  ctx.avis.append(f"{ou} : les notes des jauges sont une appréciation. Dire à l'utilisateur sur quoi elles reposent et les lui faire "
      "valider ; si la matière ne permet pas de noter, retirer les jauges")
 cartes = ""
 for i, o in enumerate(options):
  ici = f"{ou}.options[{i}]"
  est_reco = bool(o.get("recommande"))
  tete = (f'<div class="oc-h t{i}">' + ('<span class="badge" data-centrev="1" data-nowrap="1">' + traduire("RECOMMANDÉ") + '</span>' if est_reco else "")
    + f'<small>{maj(champ(o, "etiquette", ici))}</small><strong>{e(champ(o, "nom", ici))}</strong></div>')
  valeur = (f'<div class="oc-v"><b>{e(o["valeur"])}</b><span>{e(o.get("unite") or "")}</span></div>' if o.get("valeur") else "")
  pts = o.get("points") or []
  exiger(isinstance(pts, list) and 2 <= len(pts) <= 4, f"{ici} : `points` attend 2 à 4 lignes")
  liste_pts = "<ul class='oc-p'>" + "".join(f"<li>{riche(p)}</li>" for p in pts) + "</ul>"
  pourquoi = (f'<div class="oc-g"><b>{traduire("POURQUOI CE CHOIX")}</b><span>{riche(o["pourquoi"])}</span></div>' if est_reco and o.get("pourquoi") else "")
  pied = o.get("pied")
  if pied:
   pied = pied if isinstance(pied, dict) else {"etiquette": pied[0], "texte": pied[1]}
   pied = f'<div class="oc-g oc-pied"><b>{maj(champ(pied, "etiquette", ici + ".pied"))}</b><span>{riche(champ(pied, "texte", ici + ".pied"))}</span></div>'
  cartes += (f'<div class="oc-c{" oc-reco ombre" if est_reco else (" ombre" if not reco else " oc-plat")}" data-groupe="option_{i}" data-champ="options[{i}]">{tete}'
    f'<div class="oc-in">{valeur}{liste_pts}{pourquoi}<div class="oc-esp"></div>{jauges(criteres, o.get("jauges"), ici)}{pied or ""}</div></div>')
 return f'<div class="mil"><div class="oc {"avec-reco" if reco else "plateau"} k{len(options)}">{cartes}</div></div>'


def etape_active(c, ctx):
 """Slide-repère : 3 à 5 étapes en chevrons, l'étape en cours mise en avant, et jusqu'à 3 cartes de détail (stepper, fil d'Ariane)."""
 ou = "etape-active"
 etapes = liste(c, "etapes", 3, 5, ou)
 active = c.get("active")
 exiger(isinstance(active, int) and 1 <= active <= len(etapes), f"{ou} : `active` attend le numéro de l'étape en cours, de 1 à {len(etapes)}")
 lecture = c.get("lecture", "avancement")
 exiger(lecture in ("avancement", "mise-en-avant"), f"{ou} : `lecture` vaut `avancement` ou `mise-en-avant`")
 repere = c.get("repere", traduire("Vous êtes ici") if lecture == "avancement" else "")
 exiger(isinstance(repere, str) and len(repere) <= 26, f"{ou} : `repere` tient en 26 caractères au plus")
 chevrons = ""
 for i, et in enumerate(etapes):
  o = f"{ou}.etapes[{i}]"
  if lecture == "avancement":
   etat, suffixe = ("fait", " · TERMINÉE") if i + 1 < active else ("on", " · EN COURS") if i + 1 == active else ("futur", "")
  else:
   etat, suffixe = ("on" if i + 1 == active else "fait"), ""
  chevrons += (f'<div class="ea-s {etat}" data-champ="etapes[{i}]"><small>{maj(f"Étape {i + 1}")}{suffixe}</small>'
     f'<b>{e(champ(et, "nom", o))}</b><span>{riche(champ(et, "texte", o))}</span></div>')
 details = c.get("details") or []
 exiger(isinstance(details, list) and len(details) <= 3, f"{ou} : `details` attend au plus 3 cartes")
 cartes = "".join(f'<div class="ea-c ombre" data-groupe="detail_{i}" data-champ="details[{i}]"><small>{maj(champ(d, "etiquette", f"{ou}.details[{i}]"))}</small>'
     f'<b>{e(champ(d, "titre", f"{ou}.details[{i}]"))}</b><span>{riche(champ(d, "texte", f"{ou}.details[{i}]"))}</span></div>'
     for i, d in enumerate(details))
 position = 100 * (active - 1) / len(etapes)
 ici = (f'<div class="ea-ici" style="margin-left:calc({position:.2f}% + 44px)" data-champ="repere"><i></i><span>{e(maj(repere))}</span></div>'
  if repere else '<div class="ea-ici"></div>' if details else "")
 return (f'<div class="mil"><div class="ea k{len(etapes)}{" seul" if not details else ""}"><div class="ea-ch">{chevrons}</div>'
   f'{ici}'
   + (f'<div class="ea-bas k{len(details)}">{cartes}</div>' if details else "") + "</div></div>")


def exemple_file(c, ctx):
 """Un mécanisme en étapes à gauche (boucle), un cas concret déroulé pas à pas à droite (exemple filé, worked example)."""
 ou = "exemple-file"
 boucle = champ(c, "boucle", ou)
 etapes = liste(boucle, "etapes", 3, 5, ou + ".boucle")
 exiger(all(len(str(x)) <= 12 for x in etapes), f"{ou}.boucle : une étape tient en 12 caractères au plus")
 retour = boucle.get("retour")
 if retour:
  exiger(isinstance(retour, list) and len(retour) == 2 and all(isinstance(n, int) for n in retour) and 1 <= retour[1] < retour[0] <= len(etapes),
   f"{ou}.boucle : `retour` attend [étape de départ, étape d'arrivée], l'arrivée avant le départ")
 pas = "".join(f'<div class="xf-p{" fin" if i == len(etapes) - 1 else ""}">{maj(x)}</div>' + ('<div class="xf-f"><i></i></div>' if i < len(etapes) - 1 else "")
    for i, x in enumerate(etapes))
 fleche = ""
 if retour:
  h, ecart = 40, 22
  haut, bas = (retour[1] - 1) * (h + ecart) + h / 2, (retour[0] - 1) * (h + ecart) + h / 2
  fleche = f'<div class="xf-r" style="top:{haut:.0f}px;height:{bas - haut:.0f}px"></div><div class="xf-t" style="top:{haut - 7:.0f}px"></div>'
 titre = boucle.get("titre") or [traduire("Le mécanisme"), ""]
 titre = titre if isinstance(titre, list) else [titre, ""]
 ex = champ(c, "exemple", ou)
 lignes = liste(ex, "lignes", 4, 8, ou + ".exemple")
 noms = [str(x).upper() for x in etapes]
 corps = ""
 for i, l in enumerate(lignes):
  o = f"{ou}.exemple.lignes[{i}]"
  nom = str(champ(l, "etape", o)).upper()
  exiger(nom in noms, f"{o} : étape « {l['etape']} » absente de `boucle.etapes`")
  rang = noms.index(nom)
  ton = "fin" if rang == len(noms) - 1 else f"t{rang % 3}"
  corps += (f'<div class="xf-l{" retour" if l.get("retour") else ""}" data-champ="exemple.lignes[{i}]"><div class="xf-e {ton}">{e(nom)}</div>'
    f'<div class="xf-x">{riche(champ(l, "texte", o))}</div></div>')
 return (f'<div class="xf"><div class="xf-b"><small>{maj(titre[0])}</small><b>{maj(titre[1])}</b><div class="xf-pile">{pas}{fleche}</div></div>'
   f'<div class="xf-d m{len(lignes)}"><h3 data-champ="exemple.titre">{e(champ(ex, "titre", ou + ".exemple"))}</h3>{corps}</div>'
   f'{bande(c.get("a_retenir"))}</div>')


def bento_synthese(c, ctx):
 """Synthèse en tuiles inégales (bento grid) : un message en grande tuile, deux chiffres, des décisions, l'avancement, une alerte, une échéance."""
 ou = "bento-synthese"
 m = champ(c, "message", ou)
 chiffres = liste(c, "chiffres", 2, 2, ou)
 dec, av, al, ech = (champ(c, k, ou) for k in ("decisions", "avancement", "alerte", "echeance"))
 points = dec.get("points") or []
 exiger(isinstance(points, list) and 2 <= len(points) <= 3, f"{ou}.decisions : `points` attend 2 ou 3 lignes")
 etapes = liste(av, "etapes", 3, 4, ou + ".avancement")
 active = av.get("active")
 exiger(isinstance(active, int) and 1 <= active <= len(etapes), f"{ou}.avancement : `active` attend un numéro d'étape de 1 à {len(etapes)}")

 def chiffre(x, zone, o, maxi=8):
  exiger(len(str(champ(x, "valeur", o))) <= maxi, f"{o} : `valeur` trop longue ({maxi} caractères au plus)")
  avant = f'<small>{e(x["avant"])} → </small>' if x.get("avant") else ""
  return (f'<div class="bt-t ombre" style="grid-area:{zone}" data-groupe="bt_{zone}" data-champ="{o.split(".", 1)[1]}"><small class="bt-e">{maj(champ(x, "etiquette", o))}</small>'
    f'<div class="bt-n{" petit" if maxi > 8 else ""}">{avant}{e(x["valeur"])}</div><div class="bt-d">{riche(champ(x, "legende", o))}</div></div>')
 pas = "".join(f'<div class="{"pf" if k + 1 < active else "po" if k + 1 == active else ""}" data-centrev="1">{e(x)}</div>' for k, x in enumerate(etapes))
 return (f'<div class="bt"><div class="bt-t bt-h" data-groupe="bt_h" data-champ="message"><small class="bt-e">{maj(m.get("etiquette") or traduire("Le message"))}</small>'
   f'<p>{riche(champ(m, "phrase", ou + ".message"))}</p><div class="bt-sep"></div><div class="bt-s">{riche(m.get("note") or "")}</div></div>'
   + chiffre(chiffres[0], "a", ou + ".chiffres[0]") + chiffre(chiffres[1], "b", ou + ".chiffres[1]")
   + f'<div class="bt-t ombre" style="grid-area:l" data-groupe="bt_l" data-champ="decisions"><small class="bt-e">{maj(champ(dec, "etiquette", ou + ".decisions"))}</small>'
   f'<ul class="bt-p">{"".join(f"<li>{riche(x)}</li>" for x in points)}</ul></div>'
   + f'<div class="bt-t ombre" style="grid-area:e" data-groupe="bt_e" data-champ="avancement"><small class="bt-e">{maj(champ(av, "etiquette", ou + ".avancement"))}</small>'
   f'<div class="bt-x">{riche(champ(av, "texte", ou + ".avancement"))}</div><div class="bt-pas k{len(etapes)}">{pas}</div></div>'
   + f'<div class="bt-t bt-r" style="grid-area:r" data-groupe="bt_r" data-champ="alerte"><small class="bt-e">{maj(champ(al, "etiquette", ou + ".alerte"))}</small>'
   f'<div class="bt-x">{riche(champ(al, "texte", ou + ".alerte"))}</div></div>'
   + chiffre(ech, "c", ou + ".echeance", 12) + "</div>")


SANS_BANDEAU = ("barres-annotees", "cascade", "pente", "couches", "matrice-2x2", "radar", "tableau-donnees")


def natif(largeur, hauteur, contenu, style=""):
 return (f'<svg data-natif viewBox="0 0 {largeur:g} {hauteur:g}" aria-label="" '
   f'style="position:absolute;left:0;top:0;width:{largeur:g}px;height:{hauteur:g}px;{style}">{contenu}</svg>')


def trait(points, couleur, epaisseur=2, tirets=False):
 d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
 return f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{epaisseur}"{_TIRETS if tirets else ""}/>'


def decimales(valeurs):
 """Nombre de décimales à écrire pour toute la série : 0, 1 ou 2, selon la valeur la plus précise."""
 return max((next((n for n in (0, 1) if abs(v - round(v, n)) < 1e-9), 2) for v in valeurs), default=0)


def nombre(v, unite="", dec=None):
 """Nombre à la française : virgule décimale, deux décimales au plus, espace insécable avant l'unité."""
 dec = decimales([v]) if dec is None else int(dec)
 t = f"{v:.{dec}f}".replace(".", ",").replace("-", "\u2212")
 return t + ("\u00a0" + unite.strip() if unite and unite.strip() else "")


def graduations(maxi):
 pas = next(p for p in (0.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 5000, 10000) if maxi / p <= 6)
 return [k * pas for k in range(int(maxi / pas) + 1)]


def valeur(x, ou, cle="valeur"):
 v = x.get(cle) if isinstance(x, dict) else None
 exiger(isinstance(v, (int, float)) and not isinstance(v, bool), f"{ou} : `{cle}` attend un nombre")
 return float(v)


def cote_graphique(c, ou, contenu):
 """Un graphique à gauche (820 px), la colonne de constat à droite, la source en légende."""
 source = f'<div class="gr-src">{e(c["source"])}</div>' if c.get("source") else ""
 return f'<div class="gr"><div class="gr-g">{contenu}{source}</div>{colonne_constat(champ(c, "constat", ou), ou + ".constat")}</div>'


def secteur(cx, cy, r, quarts, couleur):
 """Secteur de disque en polygone (le convertisseur ne rejoue pas les arcs) : `quarts` quarts de tour depuis midi."""
 if quarts <= 0:
  return ""
 if quarts >= 4:
  return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{couleur}"/>'
 n = 10 * quarts
 pts = [(cx, cy)] + [(cx + r * math.sin(math.pi / 2 * quarts * k / n), cy - r * math.cos(math.pi / 2 * quarts * k / n)) for k in range(n + 1)]
 return f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{couleur}"/>'


def tableau_harvey(c, ctx):
 """Options en colonnes, critères en lignes, une boule de Harvey par case (Harvey balls) ; une colonne peut être `recommande`."""
 ou = "tableau-harvey"
 cols = [x if isinstance(x, dict) else {"nom": x} for x in liste(c, "colonnes", 2, 4, ou)]
 lignes = liste(c, "lignes", 3, 6, ou)
 exiger(sum(1 for x in cols if x.get("recommande")) <= 1, f"{ou} : une seule colonne peut porter `recommande`")
 lecture = c.get("lecture")
 exiger(lecture is None or (isinstance(lecture, list) and len(lecture) == len(cols)), f"{ou} : `lecture` attend un texte par colonne ({len(cols)})")
 n, rangs = len(cols), len(lignes) + 1 + (1 if lecture else 0)
 out = [f'<div class="hy-leg">{e(c.get("legende") or traduire("Plus le disque est plein, mieux l’option répond au critère"))}</div>']
 for k, col in enumerate(cols):
  out.append(f'<div class="hy-col{" hy-reco ombre" if col.get("recommande") else ""}" style="grid-column:{k + 2};grid-row:1/{rangs + 1}"></div>')
 for k, col in enumerate(cols):
  sur = '<span class="badge-s">' + traduire("RECOMMANDÉ") + '</span>' if col.get("recommande") else (f'<small>{maj(col["etiquette"])}</small>' if col.get("etiquette") else "")
  out.append(f'<div class="hy-e" style="grid-column:{k + 2};grid-row:1" data-champ="colonnes[{k}]">{sur}<b>{e(champ(col, "nom", f"{ou}.colonnes[{k}]"))}</b></div>')
 for i, l in enumerate(lignes):
  o = f"{ou}.lignes[{i}]"
  notes = champ(l, "notes", o)
  exiger(isinstance(notes, list) and len(notes) == n and all(isinstance(q, int) and 0 <= q <= 4 for q in notes),
   f"{o} : `notes` attend {n} entier(s) de 0 (vide) à 4 (plein), un par colonne")
  out.append(f'<div class="hy-l" style="grid-column:1;grid-row:{i + 2}" data-champ="lignes[{i}]"><b>{e(champ(l, "critere", o))}</b>'
    f'<span>{e(l.get("detail") or "")}</span></div>')
  for k, q in enumerate(notes):
   boule = (f'<svg data-natif class="hy-b" viewBox="0 0 36 36" aria-label="">{secteur(18, 18, 15, q, MARQUE)}'
     f'<circle cx="18" cy="18" r="15" fill="none" stroke="{MARQUE}" stroke-width="2.5"/></svg>')
   out.append(f'<div class="hy-c" style="grid-column:{k + 2};grid-row:{i + 2}">{boule}</div>')
 if lecture:
  out.append(f'<div class="hy-v hy-vt" style="grid-column:1;grid-row:{rangs}">{maj(c.get("etiquette_lecture") or "Notre lecture")}</div>')
  for k, t in enumerate(lecture):
   out.append(f'<div class="hy-v" style="grid-column:{k + 2};grid-row:{rangs}" data-champ="lecture[{k}]">{e(t)}</div>')
 gabarit_rangs = f"74px repeat({len(lignes)},1fr)" + (" 58px" if lecture else "")
 return f'<div class="hy" style="grid-template-columns:330px repeat({n},1fr);grid-template-rows:{gabarit_rangs}">{"".join(out)}</div>'


def couches(c, ctx):
 """Objet central : 3 à 5 couches concentriques, accent sur le cœur ou l'enveloppe, tracé garanti sans croisement."""
 ou = "couches"
 items = liste(c, "couches", 3, 5, ou)
 accent = c.get("accent", "coeur")
 exiger(accent in ("coeur", "enveloppe"), f"{ou} : `accent` vaut `coeur` ou `enveloppe`")
 n, H, ecart = len(items), ZONE_H - 77, 10
 h = (H - ecart * (n - 1)) / n
 yc = [j * (h + ecart) + h / 2 for j in range(n)]
 R, r_coeur, x0 = min(210.0, H / 2 - 10), 56.0, 560.0
 rayons = [R - j * (R - r_coeur) / (n - 1) for j in range(n)]
 cxs = [320.0 + 0.44 * (R - r) for r in rayons]
 cy = H / 2
 if accent == "enveloppe":
  pal = {5: [teintes.teinte("accent_sombre+1"), MARQUE, teintes.teinte("marque+23"), teintes.teinte("marque+48"), PROFOND],
   4: [teintes.teinte("accent_sombre+1"), MARQUE, teintes.teinte("marque+30"), PROFOND],
   3: [teintes.teinte("accent_sombre+1"), MARQUE, PROFOND]}
  nuances = pal[n]
 else:
  nuances = [PROFOND, MARQUE, teintes.teinte("marque+30"), teintes.teinte("marque+62"), ACCENT] if n == 5 else [PROFOND, MARQUE, teintes.teinte("marque+30"), ACCENT] if n == 4 else [PROFOND, teintes.teinte("marque+30"), ACCENT]

 d_fin, d_debut = 0.45 * rayons[-1], -0.62 * R
 pas_y = (d_fin - d_debut) / (n - 1)
 dys = [d_debut + j * pas_y for j in range(n)]
 MARGE = 12.0
 bandes = []
 for j, dy in enumerate(dys):
  gauche = cxs[j] - math.sqrt(rayons[j] ** 2 - dy ** 2)
  if j + 1 < n and abs(dy) < rayons[j + 1]:
   droite = cxs[j + 1] - math.sqrt(rayons[j + 1] ** 2 - dy ** 2)
  else:
   droite = cxs[j] + math.sqrt(rayons[j] ** 2 - dy ** 2)
  bandes.append((gauche + MARGE, droite - MARGE))
 meilleur = None
 for pas_x in range(16, 90):
  bas = max(g - j * pas_x for j, (g, _) in enumerate(bandes))
  haut = min(d_ - j * pas_x for j, (_, d_) in enumerate(bandes))
  if haut >= bas and (meilleur is None or haut - bas > meilleur[0]):
   meilleur = (haut - bas, (bas + haut) / 2, pas_x)
 if meilleur:
  pxs = [meilleur[1] + j * meilleur[2] for j in range(n)]
 else:
  pxs = [(g + d_) / 2 for g, d_ in bandes]

 coude_a, coude_b = 26.0, cxs[0] - R - 10.0
 dehors, dedans, points = [], [], []
 for j in range(n):
  py, px = cy + dys[j], pxs[j]
  if abs(yc[j] - py) > 1.0:
   chemin = [(0.0, yc[j]), (coude_a, yc[j]), (coude_b, py), (px, py)]
  else:
   chemin = [(0.0, yc[j]), (px, py)]
  ext, inte, entre = [chemin[0]], [], False
  for a_, b_ in zip(chemin, chemin[1:]):
   if entre:
    inte.append(b_)
    continue
   dx_, dy_ = b_[0] - a_[0], b_[1] - a_[1]
   fx, fy = a_[0] - cxs[0], a_[1] - cy
   AA, BB, CC = dx_ ** 2 + dy_ ** 2, 2 * (fx * dx_ + fy * dy_), fx ** 2 + fy ** 2 - R ** 2
   disc = BB ** 2 - 4 * AA * CC
   t = (-BB - math.sqrt(disc)) / (2 * AA) if disc >= 0 and AA else -1
   if 0 <= t <= 1:
    coupe = (a_[0] + t * dx_, a_[1] + t * dy_)
    ext.append(coupe)
    inte = [coupe, b_]
    entre = True
   else:
    ext.append(b_)
  est_accent = (j == 0) if accent == "enveloppe" else (j == n - 1)
  dehors.append(trait(ext, teintes.teinte("accent_sombre+1") if est_accent else MARQUE))
  if len(inte) > 1:
   dedans.append(trait(inte, "#FFFFFF"))
  points.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{PROFOND if (accent == "coeur" and j == n - 1) else "#FFFFFF"}"/>')
 disques = "".join(f'<circle cx="{cxs[j]:.1f}" cy="{cy}" r="{rayons[j]:.1f}" fill="{nuances[j]}"/>' for j in range(n))
 legendes = "".join(
  f'<div class="cz-e{" coeur" if ((j == 0) if accent == "enveloppe" else (j == n - 1)) else ""}" data-groupe="couche_{j}" data-champ="couches[{j}]">'
  f'<b>{maj(champ(x, "nom", f"{ou}.couches[{j}]"))}</b><span>{riche(champ(x, "texte", f"{ou}.couches[{j}]"))}</span></div>'
  for j, x in enumerate(items)
 )
 dessin = natif(ZONE_L - x0, H, "".join(dehors) + disques + "".join(dedans) + "".join(points), f"left:{x0:g}px;")
 return (f'<div class="cz"><div class="cz-g" style="grid-template-rows:repeat({n},1fr)">{legendes}</div>{dessin}'
   f'{bande(c.get("a_retenir"))}</div>')

def barres_annotees(c, ctx):
 """Barres dans le temps avec la conclusion écrite sur le graphique : période mise en avant, cible en pointillés, annotation (callout)."""
 ou = "barres-annotees"
 barres = liste(c, "barres", 4, 10, ou)
 unite = c.get("unite") or ""
 vals = [valeur(b, f"{ou}.barres[{i}]") for i, b in enumerate(barres)]
 exiger(min(vals) >= 0, f"{ou} : les barres attendent des valeurs positives")
 dec = decimales(vals)
 n, X0, X1, Y0 = len(vals), 60.0, 810.0, ZONE_H - 87.0
 HAUT = 104.0 if c.get("periode") else 70.0
 cible = c.get("cible")
 maxi = max(vals + ([valeur(cible, ou + ".cible")] if cible else []))
 px = (Y0 - HAUT) / maxi
 pas = (X1 - X0) / n
 lb = pas * 0.62
 xs = [X0 + i * pas + (pas - lb) / 2 for i in range(n)]
 per = c.get("periode")
 de, a = (per.get("de"), per.get("a")) if per else (None, None)
 if per:
  exiger(isinstance(de, int) and isinstance(a, int) and 1 <= de <= a <= n, f"{ou}.periode : `de` et `a` attendent des numéros de barre de 1 à {n}")
 svg, html_ = [], []
 if per:
  gx = xs[de - 1] - (pas - lb) / 2 + 4
  svg.append(f'<rect x="{gx:.1f}" y="30" width="{(a - de + 1) * pas - 8:.1f}" height="{Y0 - 30:.1f}" rx="10" fill="{teintes.teinte("fond_doux")}"/>')
  html_.append(f'<div class="gr-per" style="left:{gx + 14:.0f}px;top:40px;width:{(a - de + 1) * pas - 36:.0f}px" data-champ="periode.etiquette">{maj(champ(per, "etiquette", ou + ".periode"))}</div>')
 for g in graduations(maxi):
  y = Y0 - g * px
  svg.append(trait([(50, y), (X1, y)], teintes.teinte("profond+89"), 1))
  html_.append(f'<div class="gr-ax" style="left:0;top:{y - 9:.0f}px;width:42px">{nombre(g, unite)}</div>')
 for i, v in enumerate(vals):
  dans = per and de <= i + 1 <= a
  a_acc = any(bb.get("accent") for bb in barres)
  est_acc = bool(barres[i].get("accent")) if a_acc else (i == n - 1)
  coul = MARQUE if est_acc else teintes.teinte("marque+30") if dans or not per else teintes.teinte("marque+62")
  svg.append(f'<rect x="{xs[i]:.1f}" y="{Y0 - v * px:.1f}" width="{lb:.1f}" height="{max(v * px, 1):.1f}" rx="4" fill="{coul}"/>')
  html_.append(f'<div class="gr-v{" fort" if i == n - 1 else ""}" style="left:{xs[i] - 20:.0f}px;top:{Y0 - v * px - (30 if i == n - 1 else 26):.0f}px;width:{lb + 40:.0f}px">{nombre(v, unite, dec)}</div>')
  html_.append(f'<div class="gr-x" style="left:{xs[i] - (pas - lb) / 2:.0f}px;top:{Y0 + 8:.0f}px;width:{pas:.0f}px" data-champ="barres[{i}]">{e(champ(barres[i], "libelle", f"{ou}.barres[{i}]"))}</div>')
 if cible:
  y = Y0 - valeur(cible, ou + ".cible") * px
  svg.append(trait([(50, y), (X1, y)], teintes.teinte("accent_sombre+1"), 2, True) + trait([(60, Y0 + 47), (104, Y0 + 47)], teintes.teinte("accent_sombre+1"), 2, True))
  html_.append(f'<div class="gr-cible" style="left:114px;top:{Y0 + 37:.0f}px" data-champ="cible.libelle">{e(champ(cible, "libelle", ou + ".cible"))}</div>')
 note = c.get("annotation")
 if note:
  b = note.get("barre")
  exiger(isinstance(b, int) and 1 <= b <= n, f"{ou}.annotation : `barre` attend un numéro de barre de 1 à {n}")
  a_gauche = b > n / 2
  nx = 70 if a_gauche else 520
  bx, by = xs[b - 1] + lb / 2, Y0 - vals[b - 1] * px - 32
  depart = (nx + 280, 127) if a_gauche else (nx, 127)
  svg.append(trait([depart, (bx, by)], PROFOND) + f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="5" fill="{PROFOND}"/>')
  html_.append(f'<div class="gr-note ombre" style="left:{nx}px;top:96px;width:280px" data-champ="annotation.texte">{riche(champ(note, "texte", ou + ".annotation"))}</div>')
 return cote_graphique(c, ou, natif(820, ZONE_H, "".join(svg)) + "".join(html_))


def cascade(c, ctx):
 """Cascade (waterfall, bridge) : un total de départ, des écarts positifs ou négatifs, un total d'arrivée vérifié."""
 ou = "cascade"
 etapes = liste(c, "etapes", 4, 8, ou)
 unite = c.get("unite") or ""
 exiger(etapes[0].get("type") == "total" and etapes[-1].get("type") == "total", f"{ou} : la première et la dernière étape portent `\"type\": \"total\"`")
 cumul, niveaux = valeur(etapes[0], ou + ".etapes[0]"), []
 for i, et in enumerate(etapes):
  if i == 0:
   niveaux.append((0.0, cumul, "t"))
  elif i == len(etapes) - 1:
   if et.get("valeur") is not None:
    exiger(abs(valeur(et, f"{ou}.etapes[{i}]") - cumul) < 0.051,
     f"{ou} : le total d'arrivée annoncé ({nombre(et['valeur'])}) ne correspond pas à la somme des étapes ({nombre(cumul)})")
   niveaux.append((0.0, cumul, "t"))
  else:
   v = valeur(et, f"{ou}.etapes[{i}]")
   niveaux.append((cumul, cumul + v, "+" if v >= 0 else "-"))
   cumul += v
 exiger(min(min(a, b) for a, b, _ in niveaux) >= 0, f"{ou} : le cumul ne peut pas passer sous zéro")
 n, X0, X1, Y0, HAUT = len(etapes), 36.0, 810.0, ZONE_H - 113.0, 52.0
 dec = decimales([b - a for a, b, _ in niveaux] + [niveaux[0][1], niveaux[-1][1]])
 maxi = max(max(a, b) for a, b, _ in niveaux)
 px, pas = (Y0 - HAUT) / maxi, (X1 - X0) / n
 lb = pas * 0.7
 marque = c.get("marque") or {}
 marquees = marque.get("etapes") or []
 exiger(all(isinstance(k, int) and 2 <= k <= n - 1 for k in marquees), f"{ou}.marque : `etapes` attend des numéros d'étape entre 2 et {n - 1}")
 svg, html_ = [], []
 for g in graduations(maxi):
  svg.append(trait([(X0, Y0 - g * px), (X1, Y0 - g * px)], teintes.teinte("profond+89"), 1))
 for i, (a, b, t) in enumerate(niveaux):
  x = X0 + i * pas + (pas - lb) / 2
  haut, bas = Y0 - max(a, b) * px, Y0 - min(a, b) * px
  sens = c.get("sens", "baisse_positive")
  exiger(sens in ("baisse_positive", "hausse_positive"), f"{ou} : `sens` vaut `baisse_positive` ou `hausse_positive`")
  if sens == "hausse_positive":
   coul = PROFOND if t == "t" else teintes.teinte("oppose-6") if t == "-" else teintes.teinte("accent_sombre+1") if i + 1 in marquees else teintes.teinte("marque+23")
  else:
   coul = PROFOND if t == "t" else teintes.teinte("accent_sombre+1") if t == "-" else MARQUE if i + 1 in marquees else teintes.teinte("marque+30")
  svg.append(f'<rect x="{x:.1f}" y="{haut:.1f}" width="{lb:.1f}" height="{max(bas - haut, 2):.1f}" rx="4" fill="{coul}"/>')
  if i < n - 1:
   svg.append(trait([(x + lb, Y0 - b * px), (x + pas, Y0 - b * px)], teintes.teinte("profond+46"), 1.5, True))
  texte = nombre(b, unite, dec) if t == "t" else ("+" if b >= a else "") + nombre(b - a, unite, dec)
  html_.append(f'<div class="gr-v{" fort" if t == "t" else ""}" style="left:{x - 16:.0f}px;top:{haut - (30 if t == "t" else 27):.0f}px;width:{lb + 32:.0f}px">{texte}</div>')
  lib = champ(etapes[i], "libelle", f"{ou}.etapes[{i}]")
  exiger(not any(re.match(r"\s*[+\u2212-]\s*\d", str(x)) for x in (lib if isinstance(lib, list) else [lib])),
   f"{ou}.etapes[{i}].libelle : le libellé nomme le poste, il ne répète pas la valeur (déjà écrite au-dessus de la barre)")
  lib = lib if isinstance(lib, list) else [lib, ""]
  html_.append(f'<div class="gr-x deux" style="left:{X0 + i * pas:.0f}px;top:{Y0 + 8:.0f}px;width:{pas:.0f}px" data-champ="etapes[{i}]"><b>{e(lib[0])}</b>'
     + (f'<span>{e(lib[1])}</span>' if len(lib) > 1 and lib[1] else "") + "</div>")
  if i + 1 in marquees:
   html_.append(f'<div class="gr-marque" style="left:{x - 10:.0f}px;top:{Y0 + 54:.0f}px;width:{lb + 20:.0f}px">{e(champ(marque, "etiquette", ou + ".marque"))}</div>')
 return cote_graphique(c, ou, natif(820, ZONE_H, "".join(svg)) + "".join(html_))


def pente(c, ctx):
 """Pente (slope chart) : 3 à 6 lignes entre un avant et un après, les exceptions en pointillés avec leur explication."""
 ou = "pente"
 lignes = liste(c, "lignes", 3, 6, ou)
 unite = c.get("unite") or ""
 XL, XR, Y0, HAUT = 300.0, 640.0, ZONE_H - 77.0, 52.0
 paires_ = [(valeur(l, f"{ou}.lignes[{i}]", "avant"), valeur(l, f"{ou}.lignes[{i}]", "apres")) for i, l in enumerate(lignes)]
 maxi = max(max(p) for p in paires_)
 exiger(min(min(p) for p in paires_) >= 0 and maxi > 0, f"{ou} : les valeurs attendues sont positives")
 px = (Y0 - HAUT) / (maxi * 1.04)
 dec = decimales([v for p in paires_ for v in p])
 Y = lambda v: Y0 - v * px

 def etager(ys):
  """Écarte les libellés trop proches (20 px au moins), sans déplacer les points."""
  ordre = sorted(range(len(ys)), key=lambda k: ys[k])
  pos = list(ys)
  for a, b in zip(ordre, ordre[1:]):
   if pos[b] - pos[a] < 20:
    pos[b] = pos[a] + 20
  return pos
 yg, yd = etager([Y(a) for a, _ in paires_]), etager([Y(b) for _, b in paires_])
 svg = [trait([(XL, HAUT - 6), (XL, Y0)], teintes.teinte("filet")), trait([(XR, HAUT - 6), (XR, Y0)], teintes.teinte("filet"))]
 html_ = [f'<div class="gr-per ctr" style="left:{XL - 110:.0f}px;top:14px;width:220px" data-champ="avant">{maj(champ(c, "avant", ou))}</div>',
   f'<div class="gr-per ctr" style="left:{XR - 110:.0f}px;top:14px;width:220px" data-champ="apres">{maj(champ(c, "apres", ou))}</div>']
 annotees = []
 for i, (l, (a, b)) in enumerate(zip(lignes, paires_)):
  exc = bool(l.get("exception"))
  coul = teintes.teinte("oppose-19") if exc else MARQUE
  svg.append(trait([(XL, Y(a)), (XR, Y(b))], coul, 2.5 if exc else 3, exc))
  svg.append(f'<circle cx="{XL}" cy="{Y(a):.1f}" r="7" fill="#FFFFFF" stroke="{coul}" stroke-width="3"/><circle cx="{XR}" cy="{Y(b):.1f}" r="7" fill="{coul}"/>')
  ecart = f"{MOINS if b < a else '+'}{abs(round(100 * (b - a) / a))}\u00a0%" if a else ""
  html_.append(f'<div class="gr-pl" style="left:0;top:{yg[i] - 10:.0f}px;width:{XL - 18:.0f}px" data-champ="lignes[{i}]">{e(champ(l, "nom", f"{ou}.lignes[{i}]"))} <b>{nombre(a, unite, dec)}</b></div>')
  html_.append(f'<div class="gr-pr{" exc" if exc else ""}" style="left:{XR + 18:.0f}px;top:{yd[i] - 10:.0f}px;width:160px"><b>{nombre(b, unite, dec)}</b> <i>{ecart}</i></div>')
  if l.get("annotation"):
   annotees.append((i, l, exc))
 exiger(len(annotees) <= 2, f"{ou} : deux lignes annotées au plus")
 LB, MARGE = 210, 8
 y_en = lambda k, x: Y(paires_[k][0]) + (Y(paires_[k][1]) - Y(paires_[k][0])) * (x - XL) / (XR - XL)

 def libre(x, haut, bas, occupees):
  """Vrai si la bulle [x, x + LB] × [haut, bas] ne touche aucune ligne ni aucune autre bulle."""
  for k in range(len(lignes)):
   y0, y1 = sorted((y_en(k, x), y_en(k, x + LB)))
   if y1 >= haut - MARGE and y0 <= bas + MARGE:
    return False
  return all(x + LB + MARGE < ox or ox + LB + MARGE < x or bas + MARGE < oh or ob + MARGE < haut for ox, oh, ob in occupees)

 occupees, legendes = [], []
 for i, l, exc in annotees:
  texte = l["annotation"]
  hb = 24 + 20 * max(1, math.ceil(len(re.sub(r"\*", "", texte)) * 7.4 / (LB - 32)))
  choix = []
  for x in range(int(XL) + 24, int(XR) - LB - 23, 12):
   milieu = y_en(i, x + LB / 2)
   for haut in (max(y_en(i, x), y_en(i, x + LB)) + MARGE + 4, min(y_en(i, x), y_en(i, x + LB)) - MARGE - 4 - hb):
    if haut >= HAUT - 4 and haut + hb <= Y0 - 4 and libre(x, haut, haut + hb, occupees):
     choix.append((abs(haut + hb / 2 - milieu) + abs(x + LB / 2 - (XL + XR) / 2) / 6, x, haut))
  if choix:
   _, x, haut = min(choix)
   occupees.append((x, haut, haut + hb))
   html_.append(f'<div class="gr-note ombre{" exc" if exc else ""}" style="left:{x:.0f}px;top:{haut:.0f}px;width:{LB}px" data-champ="lignes[{i}].annotation">{riche(texte)}</div>')
  else:
   sep_leg = " – " if ":" in texte else " : "
   legendes.append(f'<div class="gr-legn{" exc" if exc else ""}" data-champ="lignes[{i}].annotation"><b>{e(l["nom"])}</b>{sep_leg}{riche(texte)}</div>')
 if legendes:
  html_.append(f'<div class="gr-legs" style="left:36px;top:{Y0 + 14:.0f}px;width:760px">{"".join(legendes)}</div>')
 return cote_graphique(c, ou, natif(820, ZONE_H, "".join(svg)) + "".join(html_))



def matrice_2x2(c, ctx):
 """Matrice 2×2 (quadrant) : 3 à 10 éléments positionnés sur deux axes (x, y de 0 à 100), quadrant prioritaire et constat."""
 ou = "matrice-2x2"
 ax = champ(c, "axe_x", ou)
 ay = champ(c, "axe_y", ou)
 quads = champ(c, "quadrants", ou)
 exiger(isinstance(quads, dict) and all(k in quads for k in ("hg", "hd", "bg", "bd")),
  f"{ou}.quadrants : attend les quatre clés `hg`, `hd`, `bg`, `bd`")
 points = liste(c, "points", 3, 10, ou)
 tons = {"prioritaire": "m2-v1", "secondaire": "m2-v2", "hors": "m2-hors"}
 leg_def = {"prioritaire": traduire("Prioritaire"), "secondaire": traduire("À structurer"), "hors": traduire("Hors périmètre")}
 leg_lbl = {**leg_def, **(c.get("legende") or {})}
 vus = []
 pts_html = ""
 for i, pt in enumerate(points):
  o = f"{ou}.points[{i}]"
  x = float(valeur(pt, o, "x"))
  y = float(valeur(pt, o, "y"))
  exiger(0 <= x <= 100 and 0 <= y <= 100, f"{o} : `x` et `y` attendus entre 0 et 100")
  cat = pt.get("categorie", "prioritaire")
  exiger(cat in tons, f"{o} : `categorie` vaut `prioritaire`, `secondaire` ou `hors`")
  if cat not in vus:
   vus.append(cat)
  left_p = max(4.0, min(72.0, x * 0.72 + 4.0))
  top_p = max(12.0, min(86.0, (100.0 - y) * 0.78 + 10.0))
  cls = tons[cat]
  pts_html += (f'<div class="m2-pt" data-groupe="pt_{i}" data-champ="points[{i}]" style="left:{left_p:.1f}%;top:{top_p:.1f}%">'
     f'<div class="m2-dot {cls}"></div><div class="m2-lbl {cls}" data-nowrap="1">{e(champ(pt, "nom", o))}</div></div>')
 leg_html = "".join(f'<div class="m2-leg-i"><span class="m2-leg-d {tons[k]}"></span>{e(leg_lbl[k])}</div>' for k in ("prioritaire", "secondaire", "hors") if k in vus)
 ax_x = ax if isinstance(ax, dict) else {"libelle": str(ax), "bas": "Faible", "haut": "Élevé"}
 ax_y = ay if isinstance(ay, dict) else {"libelle": str(ay), "bas": "Faible", "haut": "Élevé"}
 prio = c.get("prioritaire", "hd")
 constat = colonne_constat(champ(c, "constat", ou), ou + ".constat") if c.get("constat") else ""
 return (f'<div class="m2-wrap{" sans-col" if not constat else ""}"><div class="m2-area">'
   f'<div class="m2-leg" data-groupe="m2_legende">{leg_html}</div>'
   f'<div class="m2-ax-y"><div class="ax-lbl">{e(ax_y.get("haut") or "Fort")}</div>'
   f'<div class="ax-mid">{maj(ax_y.get("libelle") or "Valeur")} ↑</div>'
   f'<div class="ax-lbl">{e(ax_y.get("bas") or "Faible")}</div></div>'
   f'<div class="m2-grid">'
   f'<div class="m2-q q-tl{" q-prio" if prio == "hg" else ""}"><div class="m2-qlbl">{maj(quads["hg"])}</div></div>'
   f'<div class="m2-q q-tr{" q-prio" if prio == "hd" else ""}"><div class="m2-qlbl">{maj(quads["hd"])}</div></div>'
   f'<div class="m2-q q-bl{" q-prio" if prio == "bg" else ""}"><div class="m2-qlbl">{maj(quads["bg"])}</div></div>'
   f'<div class="m2-q q-br{" q-prio" if prio == "bd" else ""}"><div class="m2-qlbl">{maj(quads["bd"])}</div></div>'
   f'{pts_html}</div>'
   f'<div class="m2-ax-x"><span>{e(ax_x.get("bas") or "Complexe")}</span>'
   f'<span class="ax-mid">{maj(ax_x.get("libelle") or "Faisabilité")} →</span>'
   f'<span>{e(ax_x.get("haut") or "Immédiate")}</span></div></div>{constat}</div>')


def radar(c, ctx):
 """Graphique Radar natif PowerPoint (3 à 8 axes, 1 à 4 séries éditables dans Excel) + constat."""
 ou = "radar"
 axes = liste(c, "axes", 3, 8, ou)
 series = liste(c, "series", 1, 4, ou)
 maxi = float(c.get("max") or 5)
 exiger(maxi > 0, f"{ou} : `max` doit être strictement positif")
 for i, axe in enumerate(axes):
  exiger(isinstance(axe, str) and 0 < len(axe) <= 36, f"{ou}.axes[{i}] : un libellé de 36 caractères au plus")
 for i, s_ in enumerate(series):
  o = f"{ou}.series[{i}]"
  exiger(len(str(champ(s_, "nom", o))) <= 30, f"{o}.nom : 30 caractères au plus")
  vals = champ(s_, "valeurs", o)
  exiger(isinstance(vals, list) and len(vals) == len(axes) and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= maxi for v in vals),
   f"{o}.valeurs : attend {len(axes)} nombres entre 0 et {maxi:g}")
 if c.get("constat"):
  colonne_constat(c["constat"], ou + ".constat")
 return "<div></div>"

def cartes_numerotees(c, ctx):
 """4 à 6 cartes numérotées de même poids : engagements, principes, conditions de réussite. Un titre et une phrase par carte."""
 ou = "cartes-numerotees"
 cartes = liste(c, "cartes", 4, 6, ou)
 exiger(sum(1 for x in cartes if isinstance(x, dict) and x.get("accent")) <= 1, f"{ou} : une seule carte peut porter `accent`")
 blocs = ""
 for i, x in enumerate(cartes):
  o = f"{ou}.cartes[{i}]"
  etiquette = f'<small class="cn-e">{maj(x["etiquette"])}</small>' if isinstance(x, dict) and x.get("etiquette") else ""
  blocs += (f'<div class="cn-c{" cn-acc" if x.get("accent") else ""}" data-groupe="carte_{i}" data-champ="cartes[{i}]">'
    f'<div class="cn-n" data-centrev="1">{i + 1}</div><div class="cn-t">{etiquette}'
    f'<p class="cn-h">{e(champ(x, "titre", o))}</p><p class="cn-p">{riche(champ(x, "texte", o))}</p></div></div>')
 return f'<div class="cn n{len(cartes)}"><div class="cn-g">{blocs}</div>{bande(c.get("a_retenir"))}</div>'


def cartes_references(c, ctx):
 """4 à 8 références en cartes, au format maison : logo du client ou secteur, intitulé de la mission, description."""
 ou = "cartes-references"
 refs = liste(c, "references", 4, 8, ou)
 accents = sum(1 for x in refs if isinstance(x, dict) and x.get("accent"))
 exiger(accents < len(refs), f"{ou} : `accent` sur toutes les cartes ne distingue plus rien")
 exiger(not accents or c.get("legende_accent"), f"{ou} : des cartes portent `accent` : dire ce qu'il signifie dans `legende_accent`")
 blocs = ""
 for i, x in enumerate(refs):
  o = f"{ou}.references[{i}]"
  exiger(isinstance(x, dict) and (x.get("logo") or x.get("secteur")),
   f"{o} : donner `logo` (client que l'on peut nommer) ou `secteur` (client anonymisé)")
  image = ctx.logo(x.get("logo"), x.get("client") or x.get("secteur") or "") if x.get("logo") else ""
  tete = (f'<div class="cr-lg">{image}</div>' if image else f'<p class="cr-s">{e(x.get("secteur") or x.get("client"))}</p>')
  periode = f'<p class="cr-d">{e(x["periode"])}</p>' if x.get("periode") else ""
  blocs += (f'<div class="cr-c{" cr-acc" if x.get("accent") else ""}" data-groupe="reference_{i}" data-champ="references[{i}]">'
    f'<div class="cr-t">{tete}</div><p class="cr-h">{e(champ(x, "mission", o))}</p>{periode}'
    f'<p class="cr-p">{riche(champ(x, "texte", o))}</p></div>')
 legende = (f'<div class="cr-l" data-champ="legende_accent"><span class="cr-lp"></span><span>{e(c["legende_accent"])}</span></div>'
   if accents else "")
 return f'<div class="cr n{len(refs)}"><div class="cr-g">{blocs}</div>{legende}{bande(c.get("a_retenir"))}</div>'


def matrice_references(c, ctx):
 """Références consolidées, au format maison : une ligne par référence, une colonne par thème, un point quand la mission le couvre."""
 ou = "matrice-references"
 colonnes = liste(c, "colonnes", 2, 5, ou)
 exiger(all(isinstance(x, str) and x.strip() for x in colonnes), f"{ou}.colonnes : des noms de thème")
 refs = liste(c, "references", 4, 10, ou)
 vedette = c.get("colonne_accent")
 exiger(vedette is None or vedette in colonnes, f"{ou} : `colonne_accent` reprend le nom exact d'une colonne")
 accents = sum(1 for x in refs if isinstance(x, dict) and x.get("accent"))
 exiger(accents <= len(refs) // 2, f"{ou} : `accent` sur {accents} lignes de {len(refs)} ne distingue plus rien ; la moitié au plus")
 exiger(not accents or c.get("legende_accent"), f"{ou} : des lignes portent `accent` : dire ce qu'il signifie dans `legende_accent`")
 avec_logo = any(isinstance(x, dict) and x.get("logo") for x in refs)
 tete = '<div class="mr-vide"></div><div class="mr-vide"></div>' + "".join(
  f'<div class="mr-col{" mr-ved" if col == vedette else ""}" data-centrev="1" data-champ="colonnes[{j}]">{e(col)}</div>'
  for j, col in enumerate(colonnes))
 corps = ""
 for i, x in enumerate(refs):
  o = f"{ou}.references[{i}]"
  couvre = champ(x, "themes", o)
  exiger(isinstance(couvre, list) and couvre and all(t in colonnes for t in couvre),
   f"{o}.themes : la liste des colonnes couvertes, par leur nom exact ({', '.join(colonnes)})")
  image = ctx.logo(x.get("logo"), x.get("client") or "") if x.get("logo") else ""
  qui = f'<div class="mr-lg">{image}</div>' if image else f'<p class="mr-qui">{e(champ(x, "client", o))}</p>'
  detail = f'<span class="mr-det">{e(x["detail"])}</span>' if x.get("detail") else ""
  classe = " mr-acc" if x.get("accent") else ""
  corps += (f'<div class="mr-q{classe}" data-champ="references[{i}]">{qui}</div>'
    f'<div class="mr-m{classe}" data-champ="references[{i}].mission"><p>{riche(champ(x, "mission", o))}</p>{detail}</div>')
  for col in colonnes:
   point = f'<div class="mr-pt{" mr-ved" if col == vedette else ""}"></div>' if col in couvre else ""
   corps += f'<div class="mr-c{classe}">{point}</div>'
 legende = (f'<div class="mr-l" data-champ="legende_accent"><span class="mr-lp"></span><span>{e(c["legende_accent"])}</span></div>'
   if accents else "")
 peu = len(refs) <= 5 and len(colonnes) <= 4
 taille = " peu" if peu else " moyen" if len(refs) <= 6 else ""
 if len(colonnes) <= 4:
  taille += " c4"
 return (f'<div class="mr{"" if avec_logo else " sanslogo"}{taille}"><div class="mr-g" style="--n:{len(colonnes)}">{tete}{corps}</div>'
   f'{legende}{bande(c.get("a_retenir"))}</div>')


ALIGNEMENTS = ("gauche", "centre", "droite")


def tableau_donnees(c, ctx):
 """Tableau de données soigné, en tableau PowerPoint natif : 2 à 6 colonnes, 3 à 8 lignes, lignes surlignées, constat facultatif."""
 ou = "tableau-donnees"
 colonnes = liste(c, "colonnes", 2, 6, ou)
 for j, col in enumerate(colonnes):
  o = f"{ou}.colonnes[{j}]"
  if isinstance(col, dict):
   champ(col, "nom", o)
   exiger(col.get("alignement", "gauche") in ALIGNEMENTS, f"{o} : `alignement` vaut `gauche`, `centre` ou `droite`")
   largeur = col.get("largeur", 1)
   exiger(isinstance(largeur, (int, float)) and not isinstance(largeur, bool) and 0.5 <= largeur <= 5,
    f"{o} : `largeur` est un poids relatif entre 0,5 et 5 (1 par défaut)")
  else:
   exiger(isinstance(col, str) and col.strip(), f"{o} : un nom de colonne, ou un objet avec `nom`")
 lignes = liste(c, "lignes", 3, 8, ou)
 accents = 0
 for i, lig in enumerate(lignes):
  o = f"{ou}.lignes[{i}]"
  cellules = lig.get("cellules") if isinstance(lig, dict) else lig
  exiger(isinstance(cellules, list) and len(cellules) == len(colonnes),
   f"{o} : {len(cellules) if isinstance(cellules, list) else 0} cellule(s) pour {len(colonnes)} colonne(s)")
  exiger(all(isinstance(x, (str, int, float)) and not isinstance(x, bool) and str(x).strip() for x in cellules),
   f"{o} : chaque cellule est un texte ou un nombre, non vide (écrire « – » pour une case sans objet)")
  accents += bool(isinstance(lig, dict) and lig.get("accent"))
 exiger(accents <= len(lignes) // 2, f"{ou} : `accent` sur {accents} lignes de {len(lignes)} ne distingue plus rien ; la moitié au plus")
 exiger(not accents or c.get("legende_accent"), f"{ou} : des lignes portent `accent` : dire ce qu'il signifie dans `legende_accent`")
 if c.get("constat"):
  colonne_constat(c["constat"], ou + ".constat")
  exiger(len(colonnes) <= 4, f"{ou} : avec `constat`, 4 colonnes au plus (le tableau perd un tiers de sa largeur)")
 return "<div></div>"


def vis_a_vis(c, ctx):
 """3 à 5 lignes en vis-à-vis : à gauche un enjeu, un risque ou une pratique courante, à droite la réponse qu'on lui apporte."""
 ou = "vis-a-vis"
 lignes = liste(c, "lignes", 3, 5, ou)
 criteres = c.get("criteres")
 exiger(not criteres or (isinstance(criteres, list) and len(criteres) <= 2), f"{ou} : `criteres` attend 1 ou 2 libellés (la colonne des jauges est étroite)")
 if criteres and any(x.get("jauges") for x in lignes):
  ctx.avis.append(f"{ou} : les notes des jauges sont une appréciation. Dire à l'utilisateur sur quoi elles reposent et les lui faire "
      "valider ; si la matière ne permet pas de noter, retirer les jauges")
 blocs = ""
 for i, x in enumerate(lignes):
  o = f"{ou}.lignes[{i}]"
  jg = jauges(criteres, x.get("jauges"), o) if criteres else ""
  exiger(len(str(x.get("renvoi") or "")) <= 12, f"{o}.renvoi : 12 caractères au plus (« Page 12 », « Annexe 3 »)")
  renvoi = f'<span class="vv-r" data-centrev="1">{e(x["renvoi"])}</span>' if x.get("renvoi") else ""
  blocs += (f'<div class="vv-g{" vv-j" if jg else ""}" data-groupe="gauche_{i}" data-champ="lignes[{i}]"><p class="vv-x"><b>{e(champ(x, "titre", o))}</b><br><span>{riche(champ(x, "texte", o))}</span></p>{jg}</div>'
    f'<div class="vv-f"><i class="fl"></i></div>'
    f'<div class="vv-d" data-groupe="droite_{i}" data-champ="lignes[{i}].reponse"><p class="vv-x"><b>{e(champ(x, "reponse", o))}</b>'
    + (f'<br><span>{riche(x["detail"])}</span>' if x.get("detail") else "") + f'</p>{renvoi}</div>')
 tete = (f'<p class="vv-tg" data-champ="gauche">{maj(champ(c, "gauche", ou))}</p><span></span>'
   f'<p class="vv-td" data-champ="droite">{maj(champ(c, "droite", ou))}</p>')
 court = all(len(str(x.get("titre", ""))) <= 42 and len(str(x.get("texte", ""))) <= 55
    and len(str(x.get("reponse", ""))) <= (38 if x.get("renvoi") else 46)
    and len(str(x.get("detail") or "")) <= (50 if x.get("renvoi") else 60) for x in lignes)
 grand = not criteres and (len(lignes) == 3 or (len(lignes) == 4 and court))
 return f'<div class="vv{" grand" if grand else ""}"><div class="vv-t">{tete}{blocs}</div>{bande(c.get("a_retenir"))}</div>'


def gouvernance(c, ctx):
 """La gouvernance d'une mission : 3 instances en pyramide, avec pour chacune son rôle et ses participants des deux côtés."""
 ou = "gouvernance"
 inst = liste(c, "instances", 3, 3, ou)
 nuances = (teintes.teinte("profond"), teintes.teinte("marque"), teintes.teinte("marque+23"))
 pyr, rangs = "", ""
 cle_equipe = "equipe"
 cote_equipe = c.get("cote_equipe") or (f"{charte.ORGANISATION} side" if anglais() else f"Côté {charte.ORGANISATION}")
 for i, x in enumerate(inst):
  o = f"{ou}.instances[{i}]"
  for cle in ("nom", "frequence"):
   exiger(len(str(champ(x, cle, o))) <= 34, f"{o}.{cle} : 34 caractères au plus (le niveau de la pyramide est étroit)")
  pyr += (f'<div class="gv-n gv-n{i}" style="background:{nuances[i]}" data-groupe="instance_{i}"><b>{e(champ(x, "nom", o))}</b>'
    f'<span>{e(champ(x, "frequence", o))}</span></div>')
  rangs += (f'<div class="gv-c gv-role" data-champ="instances[{i}].role">{riche(champ(x, "role", o))}</div>'
    f'<div class="gv-c" data-champ="instances[{i}].client">{riche(champ(x, "client", o))}</div>'
    f'<div class="gv-c" data-champ="instances[{i}].{cle_equipe}">{riche(champ(x, cle_equipe, o))}</div>')
 exiger(isinstance(c.get("rituels") or [], list) and len(c.get("rituels") or []) <= 3, f"{ou} : `rituels` attend 3 éléments au plus")
 rituels = "".join(f'<div class="gv-rt" data-groupe="rituel_{k}"><b>{e(champ(r, "nom", ou))}</b><span>{riche(champ(r, "texte", ou))}</span></div>'
     for k, r in enumerate(c.get("rituels") or []))
 tete = (f'<p class="gv-e">{traduire("CE QU’ELLE DÉCIDE")}</p>'
   f'<p class="gv-e">{maj(c.get("cote_client", traduire("Côté client")))}</p><p class="gv-e">{maj(cote_equipe)}</p>')
 return (f'<div class="gv"><div class="gv-h"><div class="gv-p">{pyr}</div><div class="gv-t">{tete}{rangs}</div></div>'
   + (f'<div class="gv-r"><p class="gv-e">{traduire("RITUELS")}</p><div class="gv-rg r{len(c.get("rituels") or [])}">{rituels}</div></div>' if rituels else "") + '</div>')


def perimetre(c, ctx):
 """Le périmètre d'une mission en trois colonnes : ce qui est inclus, ce qui est attendu du client, ce qui est hors périmètre."""
 ou = "perimetre"
 cols = ""
 plein = any(len((c.get(k) or {}).get("points") or []) > 5 for k in ("inclus", "prerequis", "hors"))
 exiger(not (plein and c.get("a_retenir")), f"{ou} : une colonne de 6 points ne laisse pas la place à `a_retenir` (5 points au plus avec la bande)")
 for cle, classe, defaut in (("inclus", "pm-in", traduire("Inclus et dimensionné")), ("prerequis", "pm-pr", traduire("Prérequis côté client")), ("hors", "pm-ho", traduire("Hors périmètre"))):
  x = c.get(cle) or {}
  o = f"{ou}.{cle}"
  note = f'<small>{e(x["note"])}</small>' if x.get("note") else ""
  cols += (f'<div class="pm-c {classe}" data-groupe="{cle}" data-champ="{cle}"><div class="pm-h"><b>{e(x.get("titre", defaut))}</b>{note}</div>'
    f'<div class="pm-b">{puces(x.get("points"), o, 2, 6)}</div></div>')
 tous = [str(p_) for k in ("inclus", "prerequis", "hors") for p_ in ((c.get(k) or {}).get("points") or [])]
 maxi = max(len((c.get(k) or {}).get("points") or []) for k in ("inclus", "prerequis", "hors"))
 court = all(len(p_) <= 50 for p_ in tous) and (maxi <= 4 or (maxi == 5 and not c.get("a_retenir")))
 return f'<div class="pm{" court" if court else ""}"><div class="pm-g">{cols}</div>{bande(c.get("a_retenir"))}</div>'


def sprints(c, ctx):
 """Plan de sprints : 3 à 6 sprints en colonnes, ce qui est livré, la démonstration de fin de sprint et la charge demandée au client."""
 ou = "sprints"
 lot = liste(c, "sprints", 3, 6, ou)
 tetes, cartes, charges, total = "", "", "", 0
 for i, sp in enumerate(lot):
  o = f"{ou}.sprints[{i}]"
  exiger(len(str(sp.get("nom", ""))) <= 14 and len(str(sp.get("periode") or "")) <= 12, f"{o} : `nom` tient en 14 caractères (« Sprint 3 ») et `periode` en 12 (« S5-S6 », « Mars »)")
  periode = f" · {maj(sp['periode'])}" if sp.get("periode") else ""
  tetes += (f'<div class="sp-h" data-champ="sprints[{i}]"><small>{maj(champ(sp, "nom", o))}{periode}</small>'
    f'<b>{e(champ(sp, "objectif", o))}</b></div>')
  demo = (f'<p class="sp-d" data-champ="sprints[{i}].demo"><b>{traduire("Démo")}</b> {riche(sp["demo"])}</p>' if sp.get("demo") else "")
  cartes += f'<div class="sp-c" data-groupe="sprint_{i}">{puces(champ(sp, "livrons", o), f"{o}.livrons", 1, 3 if len(lot) == 6 else 4)}{demo}</div>'
  pastilles = ""
  contribution = sp.get("contribution") or []
  exiger(isinstance(contribution, list) and len(contribution) <= 3, f"{o}.contribution : 3 équipes au plus par sprint")
  for k, part in enumerate(contribution):
   jours = part.get("jours") if isinstance(part, dict) else None
   exiger(isinstance(jours, (int, float)) and jours > 0, f"{o}.contribution[{k}].jours : un nombre de jours (2, 0.5)")
   exiger(len(str(part.get("equipe", ""))) <= 14, f"{o}.contribution[{k}].equipe : 14 caractères au plus (« Métier », « DSI », « Conseillers »)")
   total += jours
   pastilles += (f'<span data-centrev="1" data-nowrap="1" data-champ="sprints[{i}].contribution[{k}]">'
      f'{e(champ(part, "equipe", f"{o}.contribution[{k}]"))} <b>{nombre_fr(jours)} {traduire("j")}</b></span>')
  charges += f'<div class="sp-p">{pastilles}</div>'
 bas = ""
 if total:
  bas = (f'<div class="sp-b"><div class="sp-bt"><span>{maj(c.get("contribution_titre") or traduire("Votre contribution"))}</span>'
   f'<span data-champ="total">{maj(traduire("Total"))}{":" if anglais() else " :"} {nombre_fr(total)} {maj(traduire("jours"))}</span></div>'
   f'<div class="sp-cg">{charges}</div></div>')
 def depasse(points, texte, demo, contributions):
  return any(len(sp.get("livrons") or []) > points or any(len(str(x)) > texte for x in sp.get("livrons") or [])
    or len(str(sp.get("objectif", ""))) > texte or len(str(sp.get("demo") or "")) > demo
    or len(sp.get("contribution") or []) > contributions for sp in lot)
 k = len(lot)
 if not depasse(2, {3: 34, 4: 26, 5: 20, 6: 16}[k], {3: 70, 4: 55, 5: 45, 6: 36}[k], 2):
  densite = ""
 elif not depasse(3, {3: 60, 4: 45, 5: 34, 6: 28}[k], {3: 70, 4: 55, 5: 45, 6: 36}[k], 3):
  densite = " moyen"
 else:
  densite = " dense"
 if total and c.get("a_retenir") and re.search(r"contribu|charge|person-days|jours-homme", str(c["a_retenir"]), re.I):
  for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(?:person-days|man-days|days|jours-homme|jours)\b", str(c["a_retenir"])):
   exiger(abs(float(m.group(1).replace(",", ".")) - total) < 0.01,
    f"{ou}.a_retenir annonce {m.group(1)} jours de contribution, le total calculé à partir de `contribution` est {nombre_fr(total)}. Corriger la phrase ou les jours")
 return (f'<div class="mil"><div class="sp k{len(lot)}{densite}"><div class="sp-g">{tetes}{cartes}</div>{bas}{bande(c.get("a_retenir"))}</div></div>')


def nombre_fr(valeur):
 """2 → « 2 », 0.5 → « 0,5 » (« 0.5 » en anglais)."""
 texte = f"{valeur:g}"
 return texte if anglais() else texte.replace(".", ",")


GABARITS = {
 "these-et-lignes": these_et_lignes,
 "matrice-statuts": matrice_statuts,
 "entonnoir-et-recommandation": entonnoir_et_recommandation,
 "chiffres-cles": chiffres_cles,
 "avant-apres": avant_apres,
 "phrase-forte": phrase_forte,
 "barres-classees": barres_classees,
 "repartition": repartition,
 "planning": planning,
 "constat-et-echelle": constat_et_echelle,
 "options-cartes": options_cartes,
 "etape-active": etape_active,
 "exemple-file": exemple_file,
 "bento-synthese": bento_synthese,
 "tableau-harvey": tableau_harvey,
 "couches": couches,
 "barres-annotees": barres_annotees,
 "cascade": cascade,
 "pente": pente,
 "matrice-2x2": matrice_2x2,
 "radar": radar,
 "cartes-numerotees": cartes_numerotees,
 "cartes-references": cartes_references,
 "matrice-references": matrice_references,
 "tableau-donnees": tableau_donnees,
 "vis-a-vis": vis_a_vis,
 "gouvernance": gouvernance,
 "perimetre": perimetre,
 "sprints": sprints,
}

with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "gabarits-css.txt"), encoding="utf-8") as _flux:
 CSS = teintes.remplir_css(_flux.read())

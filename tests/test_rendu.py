"""Audit de la page rendue : calculs purs (sans navigateur) et, si Playwright et un navigateur sont là, mesures réelles."""
import subprocess
import sys
from pathlib import Path

import audit
import pytest
import rendu
from couleurs import contraste
from jetons import charger

J = charger()
RACINE = Path(__file__).resolve().parent.parent
OUTILS = RACINE / "skills" / "charte" / "outils"


def mesure(**kw):
    """Mesure fabriquée : un `<p>` de texte courant, noir sur fond opaque, au repos."""
    base = {"etat": "repos", "tag": "p", "id": "", "classes": [], "texte": "Bonjour", "aria": "", "role": "", "type": "",
            "est_texte": True, "interactif": False, "desactive": False, "couleur": [0, 0, 0, 1], "opacite": 1.0,
            "taille": 16, "graisse": 400, "chaine": [{"couleur": [255, 255, 255, 1], "degrade": None, "image": False}],
            "chaine_parent": [], "fond_propre": [0, 0, 0, 0], "bordure": None, "anneau": None}
    base.update(kw)
    return base


def rgba(h, a=1.0):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [a]


# --- Composition et seuils ----------------------------------------------------

def test_composer_alpha():
    assert rendu.composer([255, 0, 0, 0.5], "#000000") == "#800000"
    assert rendu.composer([255, 255, 255, 0], "#123456") == "#123456"
    assert rendu.composer([10, 20, 30, 1], "#FFFFFF") == "#0A141E"
    assert rendu.composer([255, 255, 255, 1], "#000000", opacite=0.5) == "#808080"


def test_fonds_composes_de_l_ancetre_vers_l_element():
    chaine = [{"couleur": [255, 255, 255, 0.5], "degrade": None, "image": False},
              {"couleur": [0, 0, 0, 1], "degrade": None, "image": False}]
    assert rendu.fonds_possibles(chaine, "#FF0000") == (["#808080"], False)


def test_degrade_pire_arret_et_image():
    chaine = [{"couleur": [0, 0, 0, 0], "degrade": [[255, 255, 255, 1], [0, 0, 0, 1]], "image": True}]
    fonds, image = rendu.fonds_possibles(chaine, "#FFFFFF")
    assert {"#000000", "#FFFFFF"} <= set(fonds) and len(fonds) == rendu.PAS_DEGRADE + 1 and image
    ratio, _, fond = rendu.pire_contraste([128, 128, 128, 1], chaine, "#FFFFFF")
    assert ratio < min(contraste("#808080", "#FFFFFF"), contraste("#808080", "#000000"))  # le pire est un mélange
    assert fond not in ("#000000", "#FFFFFF")


def test_degrade_pire_au_milieu_entre_deux_arrets():
    # Bleu #0080FF et rouge #FF0000 passent à 4,5:1 sous du noir ; leur mélange #804080 tombe à ~3:1.
    assert contraste("#000000", "#0080FF") > 4.5 and contraste("#000000", "#FF0000") > 4.5
    m = mesure(chaine=[{"couleur": [0, 0, 0, 0], "degrade": [rgba("#0080FF"), rgba("#FF0000")], "image": False}])
    c = rendu.analyser([m], "clair", J)["constats"]
    assert [x["type"] for x in c] == ["contraste"] and c[0]["ratio"] < 3.1


def test_opacite_d_un_ancetre_fond_aussi_son_fond():
    # Fond noir à opacité 0,5 sur page blanche, texte blanc : fond peint #808080, texte blanc, ~3,9:1.
    chaine = [{"couleur": [0, 0, 0, 0], "degrade": None, "image": False, "opacite": 1.0},
              {"couleur": [0, 0, 0, 1], "degrade": None, "image": False, "opacite": 0.5}]
    c = rendu.analyser([mesure(couleur=[255, 255, 255, 1], chaine=chaine)], "clair", J)["constats"]
    page = J["clair"]["fond"]  # le groupe fondu laisse voir la page derrière lui, texte compris
    attendu = ("contraste", rendu.composer([255, 255, 255, 0.5], page), rendu.composer([0, 0, 0, 0.5], page))
    assert [(x["type"], x["avant"], x["fond"]) for x in c] == [attendu]


def test_seuils_grand_texte():
    assert rendu.seuil_texte(16, 400) == 4.5
    assert rendu.seuil_texte(24, 400) == 3.0
    assert rendu.seuil_texte(23.9, 400) == 4.5
    assert rendu.seuil_texte(18.66, 700) == 3.0
    assert rendu.seuil_texte(18.66, 400) == 4.5
    assert rendu.seuil_texte(18, 700) == 4.5


def test_texte_translucide_utilise_le_ratio_compose():
    gris = mesure(couleur=[0, 0, 0, 0.3])  # noir à 30 % sur blanc : #B2B2B2
    res = rendu.analyser([gris], "clair", J)
    c = res["constats"][0]
    assert (c["classe"], c["type"], c["avant"], c["fond"]) == ("échec", "contraste", "#B2B2B2", "#FFFFFF")
    assert c["ratio"] == round(contraste("#B2B2B2", "#FFFFFF"), 2)
    assert rendu.analyser([mesure(couleur=[0, 0, 0, 1])], "clair", J)["constats"] == []
    opaque = mesure(couleur=[0, 0, 0, 1], chaine=[{"couleur": [255, 255, 255, 1], "degrade": None, "image": False, "opacite": 0.3}])
    c = rendu.analyser([opaque], "clair", J)["constats"][0]  # élément fondu à 30 % : texte et fond laissent voir la page
    assert (c["avant"], c["fond"]) == (rendu.composer([0, 0, 0, 0.3], J["clair"]["fond"]), rendu.composer([255, 255, 255, 0.3], J["clair"]["fond"]))


def test_grand_texte_passe_a_3_pour_1():
    gris = rgba("#777777")  # ~4,48:1 sur blanc
    assert rendu.analyser([mesure(couleur=gris)], "clair", J)["constats"][0]["type"] == "contraste"
    assert rendu.analyser([mesure(couleur=gris, taille=24)], "clair", J)["constats"] == []


def test_image_de_fond_a_revoir():
    m = mesure(chaine=[{"couleur": [255, 255, 255, 1], "degrade": None, "image": True}])
    c = rendu.analyser([m], "clair", J)["constats"]
    assert [(x["classe"], x["type"]) for x in c] == [("revoir", "image")]


def test_desactive_est_une_info_jamais_un_echec():
    m = mesure(tag="button", interactif=True, desactive=True, couleur=rgba("#AAAAAA"))
    res = rendu.analyser([m], "clair", J)
    assert [(x["classe"], x["type"]) for x in res["constats"]] == [("info", "désactivé")]
    assert res["constats"][0]["message"] == f"{rendu._nombre(contraste('#AAAAAA', '#FFFFFF'))}:1"
    assert rendu.nb_echecs({"themes": {"clair": res}}) == 0


# --- Focus -------------------------------------------------------------------

def anneau(**kw):
    return {"outline_style": "solid", "outline_largeur": 2, "outline_couleur": rgba(J["clair"]["focus"]), "ombre": None, "decalage": 2, **kw}


def test_focus_anneau_visible_ou_non():
    parent = [{"couleur": rgba(J["clair"]["fond"]), "degrade": None, "image": False}]
    ok = mesure(tag="button", etat="focus", interactif=True, est_texte=False, chaine_parent=parent, anneau=anneau())
    assert rendu.analyser([ok], "clair", J)["constats"] == []
    faible = mesure(tag="button", etat="focus", interactif=True, est_texte=False, chaine_parent=parent,
                    anneau=anneau(outline_couleur=rgba(J["clair"]["trait"])))
    c = rendu.analyser([faible], "clair", J)["constats"][0]
    assert (c["classe"], c["type"], c["seuil"]) == ("échec", "focus", 3.0) and c["ratio"] < 3.0
    sans = mesure(tag="button", etat="focus", interactif=True, est_texte=False, chaine_parent=parent, anneau=anneau(outline_style="none"))
    assert rendu.analyser([sans], "clair", J)["constats"][0]["message"] == "focus  aucun anneau de focus visible"
    ombre = mesure(tag="button", etat="focus", interactif=True, est_texte=False, chaine_parent=parent,
                   anneau=anneau(outline_style="none", ombre=rgba(J["clair"]["focus"])))
    assert rendu.analyser([ombre], "clair", J)["constats"] == []
    deja = mesure(tag="button", etat="focus", interactif=True, est_texte=False, chaine_parent=parent, ombre_changee=False,
                  anneau=anneau(outline_style="none", ombre=rgba(J["clair"]["focus"])))
    assert rendu.analyser([deja], "clair", J)["constats"][0]["message"] == "focus  aucun anneau de focus visible"
    auto = mesure(tag="button", etat="focus", interactif=True, est_texte=False, chaine_parent=parent,
                  anneau=anneau(outline_style="auto", outline_couleur=rgba("#101010")))
    assert rendu.analyser([auto], "clair", J)["constats"] == []  # anneau par défaut du navigateur, en deux tons


def test_focus_ne_juge_pas_les_descendants():
    span = mesure(tag="span", etat="focus", interactif=False, anneau=anneau(outline_style="none"))
    assert rendu.analyser([span], "clair", J)["constats"] == []


# --- Intention ---------------------------------------------------------------

@pytest.mark.parametrize("libelle", ["Supprimer", "supprimer le rapport", "Effacer", "Retirer", "Delete", "Remove item", "Destroy danger"])
def test_libelles_destructifs(libelle):
    assert rendu.est_destructif(libelle)


def test_aria_et_classes_destructifs():
    assert rendu.est_destructif("", "Delete account", "")
    assert rendu.est_destructif("OK", "", "bouton bouton-danger")
    assert rendu.est_destructif("OK", "", "btn destructive")
    assert not rendu.est_destructif("Enregistrer", "Valider", "bouton bouton-principal")


def bouton(libelle, fond, classes=()):
    return mesure(tag="button", texte=libelle, classes=list(classes), interactif=True, fond_propre=rgba(fond),
                  couleur=rgba(J["clair"]["texte"]), chaine=[{"couleur": rgba(fond), "degrade": None, "image": False}])


def test_intention_dore_echoue_erreur_passe():
    mauvais = bouton("Supprimer", J["clair"]["accent-aplat"])
    c = rendu.analyser([mauvais], "clair", J)["constats"]
    assert [(x["classe"], x["type"]) for x in c] == [("échec", "intention")]
    assert c[0]["attendu"] == J["clair"]["erreur"] and "accent-aplat" in c[0]["message"]
    bon = bouton("Supprimer", J["clair"]["erreur"])
    assert [x for x in rendu.analyser([bon], "clair", J)["constats"] if x["type"] == "intention"] == []
    # texte coloré `erreur` sur fond neutre : accepté aussi
    texte = bouton("Supprimer", J["clair"]["surface"])
    texte["couleur"] = rgba(J["clair"]["erreur"])
    assert [x for x in rendu.analyser([texte], "clair", J)["constats"] if x["type"] == "intention"] == []
    neutre = bouton("Enregistrer", J["clair"]["accent-aplat"])
    assert [x for x in rendu.analyser([neutre], "clair", J)["constats"] if x["type"] == "intention"] == []


def test_intention_suit_le_theme():
    bouton_clair = bouton("Supprimer", J["clair"]["erreur"])
    assert [x["type"] for x in rendu.analyser([bouton_clair], "sombre", J)["constats"] if x["type"] == "intention"] == ["intention"]


# --- Rapport -----------------------------------------------------------------

def rapport():
    c = [{"theme": "clair", "classe": "échec", "type": "contraste", "selecteur": "button.bouton", "texte": "Supprimer", "etat": "survol",
          "message": "survol  2,9:1 < 4,5  (#111111 sur #222222)"},
         {"theme": "clair", "classe": "info", "type": "désactivé", "selecteur": "button", "texte": "Désactivé", "etat": "repos", "message": "3,1:1"}]
    return {"cible": "dossier/specimen.html", "themes": {"clair": {"mesures": 214, "constats": c}}}


def test_texte_rendu():
    assert rendu.texte_rendu(rapport()).splitlines() == [
        "Rendu : specimen.html, thème clair",
        "échec      contraste  button.bouton « Supprimer » survol  2,9:1 < 4,5  (#111111 sur #222222)",
        "info       désactivé  button « Désactivé » 3,1:1",
        "Rendu : 214 éléments mesurés, 1 échecs, 1 info."]


def test_markdown_rendu():
    lignes = rendu.texte_rendu(rapport(), markdown=True).splitlines()
    assert lignes[0] == "**Rendu : specimen.html, thème clair**"
    assert lignes[2:4] == ["| Classe | Type | Élément | Détail |", "|---|---|---|---|"]
    assert lignes[4] == "| échec | contraste | `button.bouton` « Supprimer » | survol  2,9:1 < 4,5  (#111111 sur #222222) |"
    assert lignes[-1] == "**Rendu : 214 éléments mesurés, 1 échecs, 1 info.**"


def test_selecteur_et_texte_court():
    m = mesure(tag="button", id="x", classes=["a", "b"], texte="x" * 40)
    assert rendu.selecteur(m) == "button#x.a.b"
    assert rendu._court(m["texte"]) == "x" * 29 + "…"
    assert rendu._nombre(4.4999) == "4,4" and rendu._nombre(2.95) == "2,9"
    assert rendu.nb_echecs(rapport()) == 1


# --- Cible, dépendance --------------------------------------------------------

@pytest.mark.parametrize("url", ["https://example.org/", "http://exemple.fr:8000/x", "http://localhost.evil.com/", "ftp://localhost/",
                                 "http://evil.com\\@localhost/", "http://user@localhost/", "file://hote/partage/x.html", "file:////hote/partage/x.html",
                                 "http://evil.com\\.localhost/", "http://local host/"])
def test_urls_distantes_refusees(url):
    with pytest.raises(ValueError):
        rendu.resoudre_cible(url)


@pytest.mark.parametrize("url", ["http://localhost:8000/a", "http://127.0.0.1/", "http://[::1]:3000/"])
def test_urls_locales_admises(url):
    assert rendu.resoudre_cible(url) == url


def test_fichier_local_et_introuvable(tmp_path):
    page = tmp_path / "p.html"
    page.write_text("<p>x</p>", encoding="utf-8")
    assert rendu.resoudre_cible(str(page)) == page.resolve().as_uri()
    with pytest.raises(ValueError, match="introuvable"):
        rendu.resoudre_cible(str(tmp_path / "absent.html"))


def test_playwright_absent_message_et_code_2(monkeypatch, tmp_path, capsys):
    monkeypatch.setitem(sys.modules, "playwright", None)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    page = tmp_path / "p.html"
    page.write_text("<p>x</p>", encoding="utf-8")
    with pytest.raises(rendu.RenduIndisponible, match="uv run --group navigateur"):
        rendu.auditer_rendu(str(page))
    assert audit.main(["--rendu", str(page)]) == 2
    assert "uv run --group navigateur" in capsys.readouterr().err


def test_url_distante_code_2(capsys):
    assert audit.main(["--rendu", "https://example.org/"]) == 2
    assert "URL distante refusée" in capsys.readouterr().err


def test_depot_obligatoire_sans_rendu(capsys):
    with pytest.raises(SystemExit) as e:
        audit.main([])
    assert e.value.code == 2


def test_import_audit_sans_playwright():
    code = f"import sys; sys.path.insert(0, {str(OUTILS)!r}); import audit, rendu; print('playwright' in sys.modules)"
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True)
    assert r.stdout.strip() == "False"


# --- Navigateur (sautés sans Playwright ni navigateur) --------------------------

@pytest.fixture(scope="module")
def navigateur(tmp_path_factory):
    pytest.importorskip("playwright")
    page = tmp_path_factory.mktemp("sonde") / "sonde.html"
    page.write_text("<p>sonde</p>", encoding="utf-8")
    try:
        rendu.auditer_rendu(str(page), ("clair",))
    except rendu.RenduIndisponible as e:
        pytest.skip(str(e))


def auditer_page(tmp_path, corps, css="", theme="clair"):
    t = J[theme]
    variables = ";".join(f"--{k}:{v}" for k, v in t.items() if isinstance(v, str) and k[0].isalpha() and "(" not in v)
    page = tmp_path / "page.html"
    page.write_text(f"<!doctype html><meta charset=utf-8><style>:root{{{variables}}} body{{margin:0;background:var(--fond);color:var(--texte);"
                    f"font:16px sans-serif}} {css}</style><body>{corps}", encoding="utf-8")
    return rendu.auditer_rendu(str(page), (theme,))["themes"][theme]["constats"]


def types(constats, classe=None):
    return [(c["classe"], c["type"], c["etat"]) for c in constats if classe in (None, c["classe"])]


def test_navigateur_supprimer_dore(navigateur, tmp_path):
    css = ".d{background:var(--accent-aplat);color:var(--texte-sur-vif);border:0;padding:8px}"
    c = auditer_page(tmp_path, '<button class="d">Supprimer</button>', css)
    assert ("échec", "intention", "repos") in types(c)
    ok = auditer_page(tmp_path, '<button class="d">Supprimer</button>', ".d{background:var(--erreur);color:var(--sur-statut);border:0;padding:8px}")
    assert [x for x in ok if x["type"] == "intention"] == []


def test_navigateur_fond_rgba_et_texte_translucide(navigateur, tmp_path):
    css = ".t{color:var(--texte);opacity:.3}"
    c = auditer_page(tmp_path, '<p class="t">Pâle</p>', css)
    assert [x["type"] for x in c] == ["contraste"]
    assert c[0]["avant"] != J["clair"]["texte"]
    css2 = ".v{background:rgba(0,0,0,.9);padding:8px} .v p{margin:0;color:var(--texte)}"  # texte sombre sur voile sombre
    c2 = auditer_page(tmp_path, '<div class="v"><p>Voile</p></div>', css2)
    assert [x["type"] for x in c2] == ["contraste"]
    assert c2[0]["fond"] != "#000000"  # le fond est composé avec la page, pas pris tel quel


def test_navigateur_degrade_pire_arret(navigateur, tmp_path):
    css = f".g{{background:linear-gradient(90deg,{J['clair']['surface']},{J['clair']['texte']});color:var(--texte)}}"
    c = auditer_page(tmp_path, '<p class="g">Dégradé</p>', css)
    assert [x["type"] for x in c] == ["contraste"] and c[0]["fond"] == J["clair"]["texte"]


def test_navigateur_survol_baisse_le_contraste(navigateur, tmp_path):
    css = ".b{background:var(--surface);color:var(--texte);border:0;padding:8px} .b:hover{color:var(--surface-alt)}"
    c = auditer_page(tmp_path, "<button class=b>Valider</button>", css)
    assert ("échec", "contraste", "survol") in types(c)
    assert ("échec", "contraste", "repos") not in types(c)


def test_navigateur_desactive_info(navigateur, tmp_path):
    css = ".b:disabled{background:var(--surface);color:var(--trait)}"
    c = auditer_page(tmp_path, "<button class=b disabled>Inactif</button>", css)
    assert types(c) == [("info", "désactivé", "repos")]


def test_navigateur_focus_invisible(navigateur, tmp_path):
    c = auditer_page(tmp_path, "<button>Valider</button>", "button{background:var(--surface);color:var(--texte)} button:focus-visible{outline:none}")
    assert ("échec", "focus", "focus") in types(c)


def test_navigateur_bouton_avec_span_et_opacite(navigateur, tmp_path):
    css = "button{background:#fff;color:#000;border:0} button:focus-visible{outline:3px solid #000}"
    assert auditer_page(tmp_path, "<button><span>Valider</span></button>", css) == []
    corps = '<div style="background:#000;opacity:.5;padding:8px"><p style="color:#fff;margin:0">Fondu</p></div>'
    c = auditer_page(tmp_path, corps, "body{background:#fff}")
    assert [(x["type"], x["fond"]) for x in c] == [("contraste", "#808080")]


def test_navigateur_redirection_distante_et_serveur_ferme(navigateur, capsys):
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Redirige(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(302)
            self.send_header("Location", "http://example.invalid/x")
            self.end_headers()

        def log_message(self, *a):
            pass

    serveur = ThreadingHTTPServer(("127.0.0.1", 0), Redirige)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{serveur.server_port}/"
    try:
        with pytest.raises(ValueError, match="page inaccessible.*BLOCKED_BY_CLIENT"):  # bloquée avant la requête distante
            rendu.auditer_rendu(url, ("clair",))
    finally:
        serveur.shutdown()
        serveur.server_close()
    assert audit.main(["--rendu", url]) == 2  # serveur fermé : message et code 2, pas de trace
    assert "page inaccessible" in capsys.readouterr().err


def test_navigateur_theme_pose_par_data_theme(navigateur, tmp_path):
    css = ':root[data-theme="sombre"]{--texte:#FFFFFF;--fond:#000000} .x{color:var(--texte)}'
    c = auditer_page(tmp_path, '<p class="x">Thème</p>', css, theme="sombre")
    assert c == []

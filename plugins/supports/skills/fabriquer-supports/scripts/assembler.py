#!/usr/bin/env python3
"""Assemble le skill de supports d'une organisation à partir de son contrat de charte.

Usage :
  python assembler.py <dossier_charte> <modele.pptx> -o <dossier_sortie> [--hote claude|copilot] [--sans-temoin]

`<dossier_charte>` est le dossier écrit par `analyser.py` (il contient `contrat.json`).
La commande :
  1. copie le moteur de ce paquet dans `<sortie>/<nom>/`, avec le contrat et le modèle ;
  2. écrit le SKILL.md et les références du skill produit ;
  3. construit le support témoin avec le skill produit lui-même (`<sortie>/temoin.pptx`) ;
  4. contrôle les limites d'import et écrit `<sortie>/<nom>.zip`.
Rien ne sort du poste : aucun accès réseau.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

os.environ.setdefault("PYTHONIOENCODING", "utf-8")  # sorties des scripts enfants en UTF-8, y compris sous Windows
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
PAQUET = os.path.dirname(ICI)
# Ce qui ne sert qu'à fabriquer un skill, et ne voyage pas dans le skill produit.
PROPRES_AU_GENERATEUR = ("SKILL.md", "modeles", "scripts/analyser.py", "scripts/assembler.py", "assets/polices.json")
LIMITE_SKILL, LIMITE_DESCRIPTION, PROFONDEUR_MAX, VOLUME_SCRIPTS_KO = 30000, 1000, 2, 660
REFERENCE_HAUTEUR = 5.39          # hauteur, en pouces, de la zone pour laquelle les capacités des gabarits sont écrites


def lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def ecrire(chemin, texte):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write(texte)


def fichiers(dossier):
    for racine, dossiers, noms in os.walk(dossier):
        dossiers[:] = sorted(d for d in dossiers if d != "__pycache__")
        for nom in sorted(noms):
            chemin = os.path.join(racine, nom)
            yield chemin, os.path.relpath(chemin, dossier).replace(os.sep, "/")


def fr(nombre):
    """Nombre écrit à la française."""
    return str(nombre).replace(".", ",")


def bloc_charte(c):
    """Ce que le modèle prévoit, en clair, pour le SKILL.md du skill produit."""
    o, k, p, t = c["ossature"], c["contenu"], c["palette_moteur"], c["typographie"]
    structure = ["couverture"] + (["sommaire (dès 3 chapitres)"] if "agenda" in o else []) \
        + (["séparateur par chapitre"] if "chapitre" in o else []) + ["contenu"] \
        + (["contacts"] if "contacts" in o else []) + (["page de fin"] if "fin" in o else [])
    lignes = [f"- **Structure** : {', '.join(structure)}. `\"structure\": \"plate\"` retire sommaire et séparateurs pour un support court."]
    couv = o["couverture"]
    lignes.append("- **Couverture** : titre" + (", sous-titre" if "sous_titre" in couv else "")
                  + (". Une image se donne par le chemin d'un fichier fourni par l'utilisateur ; sans fichier, écrire `\"couverture\": {\"image\": false}`."
                     if "image" in couv else ". Le modèle n'a pas de zone d'image : écrire `\"couverture\": {\"image\": false}`."))
    if "contacts" in o:
        lignes.append("- **Contacts** : prénom, nom, fonction, téléphone, e-mail. S'ils manquent, les demander : ne jamais inventer de coordonnées.")
    else:
        lignes.append("- **Contacts** : le modèle n'a pas de page de contacts. Ne pas en demander, ne pas écrire la clé `contacts`.")
    if k.get("sur_titre") is not None:
        lignes.append("- **Sur-titre** : il occupe la ligne que le modèle réserve près du titre ; le garder court.")
    elif "zone_sur_titre" in k:
        lignes.append("- **Sur-titre** : posé en petit au-dessus du titre ; le garder court.")
    else:
        lignes.append("- **Sur-titre** : le modèle n'a pas de place pour lui, ne pas écrire `sur_titre`.")
    fin = o.get("fin", {})
    if fin.get("zones"):
        lignes.append(f"- **Page de fin** : titrée « {fin.get('texte_defaut', '')} ». Ses textes s'écrivent à la racine du plan : "
                      "`\"fin\": {" + ", ".join(f'"{n}": "…"' for n in fin["zones"]) + "}`.")
    elif fin:
        lignes.append(f"- **Page de fin** : « {fin.get('texte_defaut', '')} », posée par la commande.")
    if k.get("titre_ajuste"):
        lignes.append(f"- **Titres** : le modèle les prévoit courts. La commande réduit un titre long jusqu'à {k['titre_ajuste']['taille_min_pt']} pt, "
                      "puis demande de le raccourcir.")
    z = k["zone"]
    part = round(100 * z["hauteur"] / REFERENCE_HAUTEUR)
    lignes.append(f"- **Zone de contenu** : {fr(z['largeur'])} × {fr(z['hauteur'])} pouces" + (f", soit {part} % de la hauteur pour laquelle les capacités "
                  "de `reference/gabarits.md` sont écrites : viser plus court que ces maximums." if part < 97 else "."))
    lignes.append(f"- **Couleurs et polices** : principale #{p['marque']}, accent #{p['accent']} ; {t['titres']} pour les titres, {t['corps']} pour le texte. "
                  "Les gabarits les appliquent seuls : ne pas écrire de couleur dans le plan.")
    if k.get("pied_du_modele"):
        lignes.append("- **Pied de page** : date, texte de pied et numéro de slide sont repris du modèle.")
    return "\n".join(lignes)


def charte_md(c):
    o, k, p, t = c["ossature"], c["contenu"], c["palette_moteur"], c["typographie"]
    z = k["zone"]
    lignes = [f"# Charte {c['organisation']} : ce que le moteur en sait", "",
              "Ce fichier est écrit à l'assemblage du skill, d'après `contrat.json`. Le contrat fait foi : pour corriger une valeur,",
              "refaire le skill avec le générateur plutôt que d'éditer ce fichier.", "",
              "## Couleurs", "", "| Rôle | Couleur |", "|---|---|"]
    lignes += [f"| {role} | `#{valeur}` |" for role, valeur in p.items() if isinstance(valeur, str)]
    lignes += ["", "Les rôles absents sont déduits de `marque` et `accent`. Les gabarits appliquent ces couleurs seuls.", "",
               "## Polices", "", f"- Titres : {t['titres']}. Texte : {t['corps']}.",
               f"- Corps minimal : {t.get('plancher_pt', 12)} pt.",
               "- La mise en page est mesurée sur une police de substitution, élargie de "
               f"{t['mesure']['ajustement']['normal'] - 100} % (texte) et {t['mesure']['ajustement']['gras'] - 100} % (gras).", "",
               "## Dispositions employées", "", "| Usage | Disposition n° | Zones remplies |", "|---|---|---|"]
    for role, e in o.items():
        numero = e.get("layout", (e.get("variantes") or [{}])[0].get("layout"))
        remplies = ", ".join(f"{cle} = {e[cle]}" for cle in ("titre", "titre_ligne_2", "sous_titre", "numero", "zone", "texte", "image") if e.get(cle) is not None)
        lignes.append(f"| {role} | {numero}" + (f" (sans image : {e['sans_image']})" if e.get("sans_image") is not None else "") + f" | {remplies} |")
    lignes.append(f"| contenu | {k['layout_titre_seul']} | titre" + (f", sur-titre = {k['sur_titre']}" if k.get("sur_titre") is not None else "") + " |")
    lignes += ["", "## Zone de contenu", "",
               f"- Gabarits, tableaux et schémas : à {fr(z['x'])} pouce du bord gauche et {fr(z['y'])} du haut, {fr(z['largeur'])} × {fr(z['hauteur'])} pouces.",
               f"- Ligne de sources : à {fr(k['zone_sources']['y'])} pouces du haut."]
    if k.get("purger_layouts"):
        lignes.append(f"- Dispositions {k['purger_layouts'][0]} à {k['purger_layouts'][1] - 1} : retirées des fichiers produits (inutilisées, source de fichiers à réparer).")
    lignes += ["", "## Ce que ce skill ne produit pas", "",
               "Proposition commerciale, chiffrage, CV, référence de mission : la commande refuse le plan et dit quoi retirer."]
    return "\n".join(lignes) + "\n"


def remplir(texte, valeurs):
    for cle, valeur in valeurs.items():
        texte = texte.replace("{{" + cle + "}}", valeur)
    return texte


def controler(dossier):
    """Limites d'import connues de Copilot Chat. Rend la liste des dépassements."""
    ecarts = []
    skill = lire(os.path.join(dossier, "SKILL.md"))
    if len(skill) > LIMITE_SKILL:
        ecarts.append(f"SKILL.md de {len(skill)} caractères pour {LIMITE_SKILL} au plus")
    description = re.search(r"^description: >-\n((?:  .*\n)+)", skill, re.M)
    octets = len(" ".join(description.group(1).split()).encode("utf-8")) if description else 0
    if not description or octets > LIMITE_DESCRIPTION:
        ecarts.append(f"description de {octets} octets pour {LIMITE_DESCRIPTION} au plus")
    scripts = 0
    for chemin, relatif in fichiers(dossier):
        if relatif.count("/") > PROFONDEUR_MAX:
            ecarts.append(f"{relatif} : plus de {PROFONDEUR_MAX} niveaux de dossiers")
        if relatif.lower().endswith((".svg", ".css")):
            ecarts.append(f"{relatif} : type de fichier refusé à l'import")
        if relatif.endswith((".py", ".js", ".sh")):
            scripts += os.path.getsize(chemin)
    if scripts / 1000 > VOLUME_SCRIPTS_KO:
        ecarts.append(f"{scripts / 1000:.0f} ko de scripts pour {VOLUME_SCRIPTS_KO} au plus")
    restes = sorted({relatif for chemin, relatif in fichiers(dossier)
                     if relatif.endswith((".md", ".json", ".txt")) and "{{" in lire(chemin)})
    if restes:
        ecarts.append("repères non remplis dans : " + ", ".join(restes))
    return ecarts, len(skill), octets, scripts / 1000


def zipper(dossier, destination, racine_dans_zip=""):
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as z:
        for chemin, relatif in fichiers(dossier):
            info = zipfile.ZipInfo((racine_dans_zip + "/" if racine_dans_zip else "") + relatif, datetime.datetime.now().timetuple()[:6])
            info.external_attr, info.compress_type = 0o644 << 16, zipfile.ZIP_DEFLATED
            with open(chemin, "rb") as f:
                z.writestr(info, f.read())


def assembler(dossier_charte, modele, sortie, hote="claude", temoin=True):
    contrat = json.loads(lire(os.path.join(dossier_charte, "contrat.json")))
    nom = contrat["nom"]
    cible = os.path.join(sortie, nom)
    shutil.rmtree(cible, ignore_errors=True)
    exclus = {e for e in PROPRES_AU_GENERATEUR}
    for chemin, relatif in fichiers(PAQUET):
        if relatif in exclus or relatif.split("/")[0] in exclus:
            continue
        os.makedirs(os.path.dirname(os.path.join(cible, relatif)), exist_ok=True)
        shutil.copyfile(chemin, os.path.join(cible, relatif))

    # Contrat du skill produit : chemins relatifs au paquet, modèle rangé dans assets/.
    fichier_modele = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.basename(modele))
    shutil.copyfile(modele, os.path.join(cible, "assets", fichier_modele))
    contrat["template"] = "assets/" + fichier_modele
    typo = contrat["typographie"]
    typo["mesure"]["normal"], typo["mesure"]["gras"] = "assets/polices/Carlito-Regular.ttf", "assets/polices/Carlito-Bold.ttf"
    typo["dossier_polices"] = "assets/polices"
    aujourd_hui = datetime.date.today()
    contrat["version"] = contrat.get("version") if re.match(r"\d{4}-", str(contrat.get("version"))) else f"{aujourd_hui:%Y-%m-%d}.1"
    ecrire(os.path.join(cible, "contrat.json"), json.dumps(contrat, ensure_ascii=False, indent=1) + "\n")

    valeurs = {"NOM": nom, "ORGANISATION": contrat["organisation"], "VERSION": contrat["version"], "DATE": f"{aujourd_hui:%d/%m/%Y}",
               "BLOC_CHARTE": bloc_charte(contrat)}
    ecrire(os.path.join(cible, "SKILL.md"), remplir(lire(os.path.join(PAQUET, "modeles", "skill-client.md")), valeurs))
    ecrire(os.path.join(cible, "reference", "format-du-plan.md"), remplir(lire(os.path.join(PAQUET, "modeles", "format-du-plan.md")), valeurs))
    ecrire(os.path.join(cible, "reference", "charte.md"), charte_md(contrat))
    for chemin, relatif in list(fichiers(cible)):
        if relatif.endswith(".md") and "{{" in lire(chemin):
            ecrire(chemin, remplir(lire(chemin), valeurs))

    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("CONTRAT_CHARTE", None)
    # Aide-mémoire des schémas : réécrit avec les couleurs de cette charte.
    aide = os.path.join(cible, "scripts", "aide_memoire.py")
    if os.path.exists(aide):
        r = subprocess.run([sys.executable, aide], capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(env, CONTRAT_CHARTE=os.path.join(cible, "contrat.json")))
        if r.returncode:
            print("AVIS - aide-mémoire des schémas non régénéré :", (r.stderr or r.stdout).strip().splitlines()[-1:])
        os.remove(aide)

    ecarts, car, octets, ko = controler(cible)
    print(f"skill produit : {nom} | SKILL.md {car} caractères | description {octets} octets | scripts {ko:.0f} ko | "
          f"{sum(1 for _ in fichiers(cible))} fichiers")
    for e in ecarts:
        print("ÉCART -", e)

    code = 0
    if temoin:
        os.makedirs(sortie, exist_ok=True)
        fichier_temoin = os.path.join(sortie, "temoin.pptx")
        r = subprocess.run([sys.executable, os.path.join(cible, "scripts", "atelier.py"), "construire",
                            os.path.join(cible, "exemples", "plan-temoin.json"), "-o", fichier_temoin], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        journal = (r.stdout + r.stderr).strip()
        ecrire(os.path.join(sortie, "temoin-journal.txt"), journal + "\n")
        verdict = [l.strip() for l in journal.splitlines() if re.search(r"contrôles? passent|LIVRAISON BLOQUÉE|PLAN REFUSÉ|CAPACITÉ DÉPASSÉE|ERREUR DU MOTEUR|NAVIGATEUR INDISPONIBLE|AVIS|non executee|FAIL|ÉCHEC", l)]
        print("\n== support témoin ==")
        print("\n".join(verdict[:12]) or journal[-600:])
        print(f"fichier : {fichier_temoin}\nplanche : {os.path.splitext(fichier_temoin)[0]}_planche.png\njournal : {os.path.join(sortie, 'temoin-journal.txt')}")
        code = r.returncode
    for racine, dossiers, _ in os.walk(cible):
        for d in [d for d in dossiers if d == "__pycache__"]:
            shutil.rmtree(os.path.join(racine, d))
    archive = os.path.join(sortie, nom + ".zip")
    zipper(cible, archive, nom if hote == "claude" else "")
    print(f"\npaquet ({'Claude' if hote == 'claude' else 'Copilot Chat'}) : {archive} ({os.path.getsize(archive) / 1e6:.1f} Mo)")
    if ecarts:
        print("ATTENTION : le paquet dépasse une limite d'import connue de Copilot Chat (lignes ÉCART).")
    return code or (1 if ecarts else 0)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("dossier_charte")
    a.add_argument("modele")
    a.add_argument("-o", "--sortie", required=True)
    a.add_argument("--hote", choices=("claude", "copilot"), default="claude")
    a.add_argument("--sans-temoin", action="store_true")
    o = a.parse_args()
    sys.exit(assembler(o.dossier_charte, o.modele, o.sortie, o.hote, not o.sans_temoin))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
import subprocess
import sys
import time

os.environ.setdefault("PYTHONIOENCODING", "utf-8")  # sorties des scripts enfants en UTF-8, y compris sous Windows

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from positions import annoter

NON_EXECUTE = re.compile(r"\s*AVIS\s*[-:–]\s*non\s+ex[ée]cut[ée]", re.I)
CONTROLES = [
 ("integrite du paquet", "validate_ooxml.py"),
 ("cardinalite des parts", "validate_cardinalite.py"),
 ("semantique des rId", "validate_rids.py"),
 ("textes d'amorce residuels", "validate_amorces.py"),
 ("contraste des textes", "validate_contraste.py"),
 ("accents du francais", "validate_accents.py"),
 ("proprietes du document", "validate_proprietes.py"),
 ("hyperliens", "validate_liens.py"),
]


def main(fichier, paquet_seul=False, rendu=False, planche=False):
 ici = os.path.dirname(os.path.abspath(__file__))
 echecs = []
 avertissements = 0
 non_executes = []
 controles = CONTROLES[:3] if paquet_seul else list(CONTROLES)
 if rendu and not paquet_seul:
  controles.append(("rendu et mise en page", "validate_rendu.py"))
 for libelle, script in controles:
  debut = time.time()
  commande = [sys.executable, os.path.join(ici, script), fichier]
  if script == "validate_rendu.py" and planche:
   commande.append("--planche")
  resultat = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", errors="replace")
  duree = time.time() - debut
  etat = "OK  " if resultat.returncode == 0 else "ECHEC"
  print(f"[{etat}] {libelle}" + (f" ({duree:.0f} s)" if duree >= 2 else ""))
  if resultat.returncode != 0:
   echecs.append(libelle)
  for ligne in resultat.stdout.splitlines():
   if ligne.startswith("WARN"):
    avertissements += 1
   if NON_EXECUTE.match(ligne):
    non_executes.append(f"{libelle} : {ligne.split(':', 1)[-1].strip()}")
   if ligne.startswith(("WARN", "AVIS", "INFO", "PASS -", "planche :") + ((("FAIL", "  -", "Dupliquer", "Recopier"))
                   if resultat.returncode != 0 else ())):
    if ligne.startswith("PASS -") and "rendue" not in ligne and "slide(s)" not in ligne \
      and "a verifier" not in ligne:
     continue
    print(f"        {annoter(ligne, fichier)}")
   elif ligne.endswith("les regarder avant livraison."):
    print(f"        {ligne}")
  if resultat.returncode not in (0, 1) or "Traceback (most recent call last)" in resultat.stderr:
   print(f"        {resultat.stderr.strip().splitlines()[-1] if resultat.stderr.strip() else 'erreur'}")
 if echecs:
  print(f"\n{len(echecs)} controle(s) en echec : ne pas livrer le fichier.")
  return 1
 if paquet_seul:
  print("\nLes 3 controles de paquet passent (amorces non verifiees).")
 elif non_executes:
  # Un contrôle non exécuté n'est jamais compté comme réussi.
  print(f"\n{len(controles)} controles lances, aucun en echec ; {len(non_executes)} partie(s) non executee(s) (lignes AVIS) : "
   "le dire a l'utilisateur, ne pas les revendiquer.")
 else:
  print(f"\nLes {len(controles)} controles passent"
   + (f" avec {avertissements} avertissement(s) a lire" if avertissements else "")
   + " : le fichier peut etre livre.")
 return 0


if __name__ == "__main__":
 arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
 if not arguments:
  print("usage : verifier.py <fichier.pptx> [--paquet-seul] [--rendu] [--planche]")
  sys.exit(2)
 if not os.path.exists(arguments[0]):
  print(f"fichier introuvable : {arguments[0]}")
  sys.exit(2)
 sys.exit(main(arguments[0], "--paquet-seul" in sys.argv, "--rendu" in sys.argv, "--planche" in sys.argv))

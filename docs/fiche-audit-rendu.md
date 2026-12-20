# Fiche : audit de la page rendue (`audit --rendu`)

Piste 5 de `docs/veille-concurrence-2026-12-20.md` (source : XIAS). Statut : validée, implémentée.

## Objectif
L'audit statique lit le code. Il ne voit ni la couleur réellement peinte (dégradés, transparences, `color-mix`, héritage), ni les états. Le nouveau mode ouvre une page dans un navigateur sans fenêtre et mesure ce que l'œil voit.

## Périmètre
- Cible : un fichier HTML local ou une URL locale (`http://localhost…`, `127.0.0.1`). Pas d'URL distante.
- Thèmes : `sombre` et `clair` (les deux par défaut, `--theme` pour n'en garder qu'un). Le thème est posé des deux façons que la charte comprend : préférence système émulée et `data-theme` sur `<html>`.
- Contraste réel de chaque élément porteur de texte visible : couleur du texte (opacité comprise) contre le fond calculé, en remontant les ancêtres et en composant les fonds semi-transparents. Sur un dégradé ou une image, on mesure le pire cas sur les arrêts du dégradé ; image de fond : constat `revoir` (non mesurable).
- Seuils WCAG 2.2 : 4,5:1, ou 3:1 pour le grand texte (≥ 24 px, ou ≥ 18,66 px en gras).
- États des éléments interactifs (liens, boutons, champs, `[tabindex]`) : repos, survol, focus clavier (aussi la visibilité de l'anneau de focus, contraste ≥ 3:1 contre le fond), désactivé.
- Désactivé : mesuré et rapporté pour information, jamais en échec (WCAG l'exempte).
- Jeton par intention : un bouton ou lien dont le libellé, `aria-label` ou classe dit une action destructive (supprimer, effacer, retirer, delete, remove, `danger`, `destructi…`) doit porter la couleur `erreur` du thème (fond, texte ou bordure, ΔE00 < 3). Sinon : échec `intention`.
- Hors périmètre : rôles ARIA, navigation clavier complète, taille des cibles, polices (déjà dans l'audit statique).

## Dépendance
- Groupe facultatif `navigateur = ["playwright>=1.49"]` dans `pyproject.toml`. `skills/charte/` reste en bibliothèque standard : `rendu.py` importe Playwright dans la fonction, et sans lui affiche « Le mode --rendu demande Playwright : uv run --group navigateur … » puis rend le code 2.
- Navigateur : on essaie d'abord Edge puis Chrome déjà installés (canal `msedge`, puis `chrome`) : **rien à télécharger** sur un poste qui en a un. Sinon, le message indique `playwright install chromium` (~150 Mo, choix de l'utilisateur, jamais automatique).
- Paquet Playwright lui-même : ~40 Mo dans l'environnement `uv`, seulement pour qui lance `--rendu`.

## Intégration
- Nouveau `skills/charte/outils/rendu.py` : `auditer_rendu(cible, themes) -> dict`, script JS embarqué qui renvoie les mesures, calcul des contrastes en Python avec `couleurs.py` (pas de formule dupliquée). Couleurs de référence par `jetons.charger()`.
- `audit.py` : option `--rendu CIBLE` (répétable) et `--theme`. Le dépôt devient facultatif quand `--rendu` est donné. Le rapport ajoute une section « Rendu » ; `--json` ajoute une clé `rendu` ; `--strict` échoue aussi sur un échec `contraste`, `focus` ou `intention`.

## Format du rapport (texte)
```
Rendu : specimen.html, thème clair
échec      contraste  button.bouton-principal « Supprimer » survol   2,9:1 < 4,5  (#… sur #…)
échec      intention  button « Supprimer »  fond #… = bouton, attendu erreur #…
info       désactivé  button « Désactivé »  3,1:1
Rendu : 214 éléments mesurés, 2 échecs, 1 info.
```
Markdown : même tableau. Sélecteur court (balise, id ou classes, texte tronqué à 30 caractères).

## Spécimen
Le spécimen a un bouton « Supprimer » doré (`bouton-principal`) dans sa modale : le nouveau contrôle le signalera. Proposition : ajouter `.bouton-danger` (fond `erreur`, texte `sur-statut`) à `composants.css` et l'utiliser, pour que le spécimen passe sans échec dans les deux thèmes (contraste vérifié par `contrastes.py`), puis régénérer ses rendus.

## Tests
- `tests/test_rendu.py` : composition des couleurs, seuils, détection d'intention, sortie texte (sans navigateur, sur des mesures fabriquées).
- Tests navigateur marqués, sautés proprement par `pytest.importorskip("playwright")` et absence de navigateur. La CI n'installe pas le groupe : ils y sont sautés.
- Un test vérifie que `skills/charte/` n'importe pas Playwright au chargement d'`audit.py`.

## Fini quand
Mode qui tourne sur `specimens/html/specimen.html` dans les deux thèmes (0 échec après le bouton danger), CI verte sans navigateur, `docs/SKILL-CHARTE.md` et `skills/charte/SKILL.md` à jour, PR ouverte.

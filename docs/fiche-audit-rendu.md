# Fiche : audit de la page rendue (`audit --rendu`)

Piste 5 de `docs/veille-concurrence-2026-12-20.md` (source : XIAS). Statut : validée, implémentée.

## Objectif
L'audit statique lit le code. Il ne voit ni la couleur réellement peinte (dégradés, transparences, `color-mix`, héritage), ni les états. Le nouveau mode ouvre une page dans un navigateur sans fenêtre et mesure ce que l'œil voit.

## Périmètre
- Cible : un fichier HTML local ou une URL locale (`http://localhost…`, `127.0.0.1`). Pas d'URL distante.
- Thèmes : `sombre` et `clair` (les deux par défaut, `--theme` pour n'en garder qu'un). Le thème est posé des deux façons que la charte comprend : préférence système émulée et `data-theme` sur `<html>`.
- Contraste réel de chaque élément porteur de texte visible : couleur du texte (opacité comprise) contre le fond calculé, en remontant les ancêtres et en composant les fonds semi-transparents. Sur un dégradé ou une image, on mesure le pire cas sur les arrêts du dégradé et leurs mélanges ; image de fond : constat `revoir` (non mesurable).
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

## Revue

### Passe 1 (2026-12-20, SHA revu d23faa9, CI absente)
CI absente : branche non poussée, la CI du dépôt ne tourne que sur PR et sur `main` ; tests ciblés et lint lancés en local.
- Important · high · second avis · corrigé : au focus, les descendants textuels d'un interactif (`<button><span>…</span></button>`) étaient jugés sans anneau, faux échec `focus` (reproduit). L'anneau ne se juge plus que sur l'élément focalisable.
- Important · medium · second avis · corrigé : l'opacité d'un ancêtre ne fondait que le texte, pas les fonds (noir à 0,5 sous texte blanc : 0 échec au lieu de ~3,9:1, reproduit). Composition par groupes d'opacité (prémultiplié) ; la chaîne des fonds continue au-delà d'un fond opaque fondu.
- Important · medium · second avis · corrigé : dégradé jugé sur ses seuls arrêts ; le mélange peut être pire (#0080FF → #FF0000 sous du noir : arrêts > 5:1, milieu ~3:1). 8 échantillons entre deux arrêts.
- Important · medium · second avis · corrigé : `http://evil.com\@localhost/` et `file://hote/partage/…` admis, redirection locale → distante suivie (reproduit). `url_locale` refuse `\`, identifiants, blancs, UNC ; une route bloque la navigation distante et la redirection distante du premier saut ; l'URL finale est vérifiée.
- Nit · low · second avis · corrigé : `goto` non protégé (serveur fermé : trace, code 1) → `ValueError`, code 2.
- Nit · low · second avis · corrigé : toute ombre comptait pour anneau ; seule une ombre apparue au focus (et non `inset`) compte.
- Important · medium · reviewer · corrigé : l'anneau par défaut de Chromium (`outline-style: auto`, couleur calculée #101010) était jugé en un ton : faux échec sur fond sombre (reproduit). Il est admis (tracé en deux tons).
- Nit · low · reviewer · corrigé : arrêts de dégradé en `oklch`/`hsl`/`lab` non lus, dégradé ignoré en silence ; ils sont lus, et un dégradé illisible donne `revoir`.
- Nit · low · reviewer · reporté (limite documentée dans `docs/SKILL-CHARTE.md`) : une chaîne local → local → distant n'est arrêtée qu'à l'URL finale, la requête distante étant déjà partie ; vérification à faire si un serveur local réel redirige en cascade.
- Complexité : 0 constat (couples réduits à 32 par couche, parcours O(éléments × profondeur)).

### Passe 2 (2026-12-20, SHA revu 936ecf1, CI absente)
Relecture de `d23faa9..936ecf1` ; vérifié dans Chromium : opacité imbriquée (noir 0,5 contenant blanc 0,5 : #808080 sur #BFBFBF, conforme au calcul), `outline: auto` sur fond sombre, ombre au repos (échec) ou apparue au focus (passe), dégradé `oklch` lu, page servie en http avec police, image et iframe locales, redirection local → local suivie : aucun faux positif ni blocage.
- Important · low · reviewer · corrigé : `file:////hote/partage/…` (UNC à quatre barres) passait `url_locale`. Refusé, test ajouté.
- Nit · low · reviewer · rejeté : les sous-ressources distantes (police, image) d'une page locale ne sont pas bloquées ; choix assumé (seule la navigation est gardée), le rendu doit rester fidèle.
- Nit · low · reviewer · non corrigé : au-delà de 32 couples par couche (dégradés imbriqués), le tri par contraste sur le fond de page peut écarter le pire cas final ; sans effet sur les pages courantes (9 échantillons par dégradé).
- Complexité : 0 constat.

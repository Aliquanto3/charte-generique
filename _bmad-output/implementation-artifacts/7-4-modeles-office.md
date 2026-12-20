# Story 7.4 : modèles Office `.potx` et `.dotx`

Source : piste 6 de `docs/veille-concurrence-2026-12-20.md` (idée de TokenMoulds). Effort M.

## Besoin
Aujourd'hui la charte livre `dist/charte.thmx` (thème seul : couleurs et polices). Il faut ouvrir un modèle et produire tout de suite une présentation ou un rapport à la charte, sans copier un spécimen.

## Décisions (orchestrateur, consignées)
- **Construction** : par un script du groupe `specimens` (python-pptx, python-docx), `specimens/office/modeles.py`, qui réutilise les fonctions de `construire.py` (thème, polices incorporées, `incorporer.py`) au lieu de les recopier. Pas de nouvelle dépendance.
- **Emplacement** : `skills/charte/modeles/charte.potx` et `charte.dotx`, commités. `dist/` reste la sortie de `generer.py` (son `--verifier` n'est pas touché).
- **Pose** : `installer.py --supports office` les copie en plus de `charte.thmx` (sans écraser sans `--forcer`).
- **Thème clair** (comme le spécimen Office) ; couverture et fin sur aplat `encre-pleine` avec pictogramme et filet en valeurs sombres (règle A4).
- **Polices incorporées** : EOT pour le `.potx`, odttf pour le `.dotx` (recettes validées en 2026-11, voir `specimens/office/LISEZMOI.md`).

## Contenu
- `.potx` (16:9) : type de contenu `application/vnd.openxmlformats-officedocument.presentationml.template.main+xml`, aucune diapositive, un masque et des dispositions nommées en français : Titre (couverture sur encre), Titre et contenu, Deux contenus, Section, Titre seul, Vide, Fin (encre). Titres en police de titre du thème (`+mj-lt`, Sora SemiBold) d'au moins 28 pt (A12), texte en `+mn-lt`, couleurs de thème (pas de RVB en dur hors aplats), filet or sous le titre, pictogramme sur la couverture.
- `.dotx` (A4) : type de contenu `application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml`, styles Titre, Titre 1 à 3, Normal, Citation, Légende, Code (JetBrains Mono), Tableau de la charte (en-tête ombré, bandes) ; marges et interligne repris du rapport ; un document vide (un paragraphe) ; thème remplacé par `dist/theme-office.xml`.

## Critères d'acceptation
- Given `uv run --group specimens python specimens/office/modeles.py`, When il tourne, Then il écrit les deux modèles de façon reproductible (deux exécutions → mêmes parties XML, hors horodatages de `docProps/core.xml` qu'il faut fixer ou retirer).
- Given les modèles commités, When un test en bibliothèque standard (`tests/test_office_modeles.py`, zipfile + ElementTree, tourne en CI) les lit, Then : le type de contenu principal est celui d'un modèle ; `theme1.xml` de chaque paquet est identique octet pour octet à `dist/theme-office.xml` (sinon le modèle est périmé : message « relancer modeles.py ») ; les polices de la charte sont incorporées ; le `.potx` n'a aucune diapositive et a les dispositions attendues ; toute couleur RVB en dur figure dans les jetons ; le `.dotx` définit les styles listés.
- Given `installer.py --cible X --supports office`, Then `X/<dossier>/charte.potx` et `charte.dotx` existent.
- Docs : `skills/charte/SKILL.md`, `docs/SKILL-CHARTE.md`, `docs/CHARTE.md` (si la section Office liste les fichiers : `tests/test_doc.py` doit rester vert), `specimens/office/LISEZMOI.md`, une puce dans le README.
- Ouverture réelle : si PowerPoint et Word sont présents (COM, comme `rendre.py`), ouvrir chaque modèle une fois, créer un document dessus et vérifier qu'aucune réparation n'est demandée ; sinon le dire dans le rapport.
- ruff, pytest, `contrastes.py` (Échecs : 0), `generer.py --verifier` passent.

## Revue

Passe 1 (2026-12-20, SHA revu 0f60990) : 1 medium corrigé (empreinte `modeles/empreinte.txt` contrôlée en CI), 3 low corrigés (regex `w:color`, `.gitattributes`, groupe `--seulement modeles`). SHA final 9f1d9be.

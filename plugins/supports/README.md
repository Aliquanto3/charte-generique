# Plugin `supports` (0.1.0, en test)

Fabrique, à partir du modèle PowerPoint d'une organisation, un skill qui génère des présentations à sa charte.
Le skill `fabriquer-supports` lit le modèle, pose les questions utiles, puis livre un skill autonome
`<nom>-supports` : il compose 27 gabarits de slides, des tableaux et des schémas en formes PowerPoint natives,
sur le modèle de l'organisation, avec ses couleurs et ses polices, et contrôle chaque fichier avant livraison.

## Fonctionnement

1. `scripts/analyser.py <modele.pptx> -o <dossier>` lit un modèle réduit à cinq slides (couverture, sommaire,
   chapitre, contenu, fin) et écrit un contrat déclaratif (`contrat.json` : ossature, typographie, palette en
   rôles, tableaux) avec la liste des questions à poser.
2. Les réponses vont dans `reponses.json`, puis l'analyse est relancée avec `--reponses`.
3. `scripts/assembler.py <dossier> <modele.pptx> -o <sortie>` écrit le skill `<nom>-supports`, construit un
   support témoin de 15 slides aux données fictives et applique les contrôles (intégrité OOXML, contrastes,
   accents, débordements, rendu). Le paquet vise Claude par défaut ; `--hote copilot` pour Copilot Chat.

Les gabarits tirent leurs couleurs des rôles du contrat (`palette_moteur`) : `scripts/teintes.py` calcule chaque
teinte (`marque+30` : la couleur de marque mêlée de 30 % de blanc). Aucune couleur d'une autre charte n'est figée.

## Installation

```sh
claude plugin marketplace add Aliquanto3/charte-generique
claude plugin install supports@charte-generique
```

## Dépendances

Python 3.11 ou plus, avec python-pptx, lxml, Pillow, cairosvg, pdfplumber, pyspellchecker et playwright
(groupe `supports` du `pyproject.toml` : `uv run --group supports python …`). Hors du dépôt, le `SKILL.md`
donne la commande `uv run --with …` équivalente.

- **Navigateur** : celui du poste (Chromium de Playwright s'il est déjà là, sinon Edge ou Chrome). Rien n'est
  téléchargé. Sans navigateur, la commande s'arrête sur `NAVIGATEUR INDISPONIBLE`.
- **cairosvg** demande la bibliothèque native Cairo. Sans elle, les aperçus PNG des schémas manquent ; la
  commande le signale par une ligne `AVIS`.
- **Rendu** : LibreOffice (cherché aussi dans son dossier d'installation habituel) et pdftoppm, ou à défaut
  pypdfium2 (installé avec pdfplumber), servent au contrôle de rendu. Absents, ce contrôle sort en
  `AVIS - non exécuté`, jamais compté comme réussi ; de même pour pdfplumber et le dictionnaire.
- `fc-list` absent (Windows) : repli sans erreur sur la police de mesure Carlito.

## Limites

- Version d'essai : le premier essai de bout en bout sur la charte générique est l'objet de la story suivante.
- Le skill produit ne fait ni proposition commerciale, ni chiffrage, ni CV, ni référence de mission, et
  n'embarque ni logos ni banque d'images : ils se fournissent fichier par fichier (dossier `LOGOS_CHARTE`).
- La largeur de certaines polices est estimée : vérifier dans PowerPoint les retours à la ligne du premier support.
- Le moteur garde son style de code d'origine (indentation d'une espace) ; ruff n'y applique que les règles `F`.

## Licences

Code sous licence MIT (Anaël Yahi). Police de mesure Carlito sous SIL Open Font License 1.1
(`assets/polices/`). Dictionnaire français tiré de pyspellchecker, sous licence MIT
(`assets/LICENCE-pyspellchecker.txt`, qui en donne la source).

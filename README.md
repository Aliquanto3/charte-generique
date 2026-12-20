<picture>
  <source media="(prefers-color-scheme: dark)" srcset="specimens/readme/banniere-charte-sombre.svg">
  <source media="(prefers-color-scheme: light)" srcset="specimens/readme/banniere-charte-clair.svg">
  <img alt="Charte générique : sombre d'abord, jetons DTCG, thèmes web, Python et Office" src="specimens/readme/banniere-charte-clair.svg">
</picture>

# charte-generique

*A generic, dark-first design system: DTCG design tokens, ready-to-use theme files and accessibility checks, packaged as a Claude Code plugin.*

Charte graphique générique, sombre d'abord, pour des applications web, des rapports, des présentations et des dépôts de code.

- **Jetons** : [`skills/charte/jetons/charte.tokens.json`](skills/charte/jetons/charte.tokens.json), au format DTCG 2025.10, source unique de toutes les valeurs.
- **Charte lisible** : [`docs/CHARTE.md`](docs/CHARTE.md), v2.1 (rôles, palettes séquentielle et divergente, règles d'usage et par support, typographie et polices incorporées dans Office, formes, pictogramme).
- **Fichiers prêts à l'emploi** : [`skills/charte/dist/`](skills/charte/dist/) (CSS, Python, matplotlib, plotly, Streamlit, mermaid, Office, SVG), généré par `uv run --no-project python -I skills/charte/generer.py` (`--verifier` en CI).
- **Modèles Office** : [`skills/charte/modeles/`](skills/charte/modeles/) : `charte.potx` (présentation 16:9 : couverture et fin sur encre, sections, un ou deux contenus) et `charte.dotx` (rapport A4 : titres, citation, légende, code, tableau), aux couleurs et aux polices de la charte, polices incorporées ; construits par `specimens/office/modeles.py`, posés par `init` avec le support `office`.
- **DESIGN.md** : [`skills/charte/dist/DESIGN.md`](skills/charte/dist/DESIGN.md), la charte au format ouvert [design.md](https://github.com/google-labs-code/design.md) pour tout agent de code ; posé à la racine d'un dépôt par `init`.
- **Contrôles** : contrastes WCAG 2.1 (pictogramme et étiquette de badge compris), écart entre les pas des palettes et distinction des séries de graphique, en vision normale et en dyschromatopsie.

  ```sh
  uv run --no-project python -I skills/charte/outils/contrastes.py
  uv run --no-project python -I skills/charte/outils/daltonisme.py
  ```

  Pour vérifier en plus que la charte reste loin d'une liste locale de couleurs (au format `{"nom": "#RRGGBB"}`), passer `--eviter chemin.json`.

- **Skill `charte`** : met un dépôt à la charte (`init`), l'audite (`audit`) et le migre de la v1 vers la v2 (`migrer`). Installation, modes et formats : [`docs/SKILL-CHARTE.md`](docs/SKILL-CHARTE.md).

  ```sh
  claude plugin marketplace add Aliquanto3/charte-generique
  claude plugin install charte@charte-generique
  ```

## Plugin `supports` (en test)

Second plugin de la même place de marché : à partir du modèle PowerPoint d'une organisation, le skill `fabriquer-supports` écrit un skill qui génère des présentations à sa charte (27 gabarits, schémas en formes natives, contrôles avant livraison). Version 0.1.0, dépendances dans le groupe `supports` du `pyproject.toml` (python-pptx, lxml, Pillow, cairosvg, pdfplumber, pyspellchecker, playwright) et un navigateur déjà installé. Détail et limites : [`plugins/supports/README.md`](plugins/supports/README.md).

```sh
claude plugin install supports@charte-generique
```

## Aperçu

<table>
  <tr>
    <td align="center"><img src="specimens/html/rendus/specimen-sombre.png" width="400" alt="Spécimen HTML en thème sombre : typographie, boutons, champs, pastilles, tableau et palette de rôles"><br><sub>Spécimen HTML, thème sombre : typographie, composants, palette.</sub></td>
    <td align="center"><img src="specimens/html/rendus/specimen-clair.png" width="400" alt="Spécimen HTML en thème clair : typographie, boutons, champs, pastilles, tableau et palette de rôles"><br><sub>Le même spécimen, thème clair.</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="specimens/graphiques/rendus/mpl-lignes-sombre.png" width="400" alt="Graphique en lignes de huit séries distinguées par la couleur, le tiret et le marqueur, sur fond sombre"><br><sub>Graphique de huit séries : couleur, tiret, marqueur et étiquette directe.</sub></td>
    <td align="center"><img src="specimens/graphiques/rendus/mpl-lignes-sombre-simulation.png" width="400" alt="Le même graphique simulé en vision normale, protanopie, deutéranopie et tritanopie"><br><sub>Le même graphique en dyschromatopsie : les séries restent distinguables.</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="specimens/office/rendus/deck-1.png" width="400" alt="Diapositive de titre sur fond sombre : pictogramme, titre en Sora et filet or"><br><sub>Diapositive de titre : pictogramme à point or, titre en Sora, filet or.</sub></td>
    <td align="center"><img src="specimens/office/rendus/rapport-1.png" width="400" alt="Première page du rapport Office aux couleurs de la charte"><br><sub>Page de rapport Office.</sub></td>
  </tr>
</table>

## Développement

```sh
uv run --group dev ruff check .
uv run --group dev pytest
```

Les outils de `skills/charte/` n'utilisent que la bibliothèque standard de Python (3.11 ou plus récent).

## Licences

- **Code et jetons** : MIT.
- **Polices recommandées** : Sora, Atkinson Hyperlegible et JetBrains Mono, sous SIL Open Font License 1.1.

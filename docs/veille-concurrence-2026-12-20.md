<!-- Veille concurrentielle du 2026-12-20, faite depuis la recherche par topic GitHub et le web. Synthèse des dix projets : https://claude.ai/artifact/V3WtjaFGqRpjUdtVXCkREA -->

# charte-generique

**Objectif initial** : donner une seule charte graphique, sombre d'abord, à tous les livrables d'Anaël (applications web, rapports, présentations, dépôts de code). Elle tient en une source de jetons DTCG, des fichiers de thème prêts à l'emploi (CSS, Python, matplotlib, plotly, Streamlit, mermaid, Office, SVG) et des contrôles d'accessibilité, le tout livré comme plugin Claude Code qui applique, audite et migre la charte dans un dépôt. Public : Anaël et ses agents de code, sur ses propres projets. **Topics étudiés** : `design-tokens`, `claude-code-plugin`.

Veille du 2026-12-20. Jeton DTCG : valeur de design (couleur, police, espacement) écrite dans le format JSON standard du W3C Design Tokens Community Group.

## Concurrents principaux

| Concurrent (lien) | Type / maturité (étoiles, dernière activité) | Features | Fond technique | Interface |
|---|---|---|---|---|
| [Style Dictionary](https://styledictionary.com/) | Outil de génération de référence, Apache-2.0, 4 948 ★, v5.8.1 du 2026-12-16 | Génère depuis des jetons du CSS, du JS, des fichiers iOS et Android, de la documentation. Presque tout format peut s'ajouter | Node.js ; chaîne de transformations et de formats ; compatible avec le format DTCG | Démo en ligne qui convertit un JSON déposé ; documentation fournie. Ne fait ni Python, ni Office, ni contrôle d'accessibilité |
| [Terrazzo](https://terrazzo.app/docs) (ex-Cobalt UI) | CLI DTCG, MIT, 514 ★, push 2026-12-05 | Génère CSS, Sass, JS/TS, Swift et Tailwind depuis des jetons DTCG ; sélecteur de couleurs à gamut étendu | Pensé pour DTCG dès le départ ; greffons par cible | CLI et site de documentation. Pas de cible Python ni Office |
| [Tokens Studio](https://tokens.studio/) | Greffon Figma (1 640 ★, 2.13.5 du 2026-11-30) et plateforme en ligne, offre gratuite limitée à un projet | Jetons, thèmes et modes de couleur gérés dans Figma ; export vers un dépôt ; relecture par branches | Synchronisation avec un dépôt ; CLI pour l'intégration continue | Interface graphique dans Figma. Hors sujet sans Figma |
| [Open Props](https://open-props.style/) | Bibliothèque CSS, MIT, 5 632 ★, push 2026-10-11 (dernière release v1.6.0 en 2023) | Plus de 500 variables CSS prêtes (couleurs, ombres, typographie, mouvement). Variables d'alias (`--surface-1`, `--text-1`) qui suivent le thème clair ou sombre | Paquets à importer séparément ; fichiers JSON aux formats DTCG, Style Dictionary et Figma | Site d'une page avec démos interactives et tailles des fichiers ; chargement par CDN ou npm |
| [Radix Colors](https://www.radix-ui.com/colors) | Palette, MIT, 1 780 ★, push 2025-12-17 (**plus de 6 mois sans commit** : stable, peu active) | Échelles de 12 pas, chacune avec un usage défini (fond, composant, bordure, couleur pleine, texte). Variantes transparentes, couleurs sombres assorties, générateur de palette sur mesure | Contrastes calculés avec **APCA**, méthode prévue pour WCAG 3 ; prise en compte de l'espace de couleur P3 | Documentation qui dit quel pas sert à quoi |
| [google-labs-code/design.md](https://github.com/google-labs-code/design.md) | Format et CLI, Apache-2.0, 30 129 ★, push 2026-12-10 ; repris par [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) (143 k ★) | Un fichier `DESIGN.md` : jetons en YAML et explications en prose, lu par tout agent de code. `lint` vérifie les références et les contrastes, `diff` compare deux versions, `export` produit Tailwind v3/v4 et DTCG | Format ouvert, indépendant de l'agent ; sorties JSON exploitables par une machine | `npx @google/design.md lint DESIGN.md` ; une bibliothèque de DESIGN.md de marques connues |
| [plugin87/ux-ui-agent-skills (XIAS)](https://github.com/plugin87/ux-ui-agent-skills) | Skills pour agents, MIT, 3 339 ★, v3.1.1 du 2026-11-18 | 26 skills et 52 contrôles, dont 34 dans un vrai navigateur : contraste dans chaque état (survol, focus, désactivé), rôles et repères d'accessibilité, clavier, taille des cibles, « jeton par intention » (un bouton de suppression doit porter la couleur de danger) | Jetons DTCG, aucune dépendance de construction ; contrôles qui jugent la page rendue et non les déclarations | 56 pages de démonstration en ligne, en clair et en sombre ; comparaison avant / après chiffrée |
| [TokenMoulds](https://pypi.org/project/tokenmoulds/) | Paquet Python, MIT, v3.9.1 du 2026-05-03 ; **dépôt GitHub introuvable, plus de 6 mois sans release** | Depuis un fichier DTCG : modèles Word, PowerPoint, Excel, LibreOffice et Google Workspace, polices incorporées, contrastes AAA, grille de ligne de base | Plus de 1 300 jetons dérivés d'une trentaine d'entrées ; validation OOXML et ODF | CLI `tokenmoulds --tokens-file …` ; serveur MCP annoncé |

Recoupements avec l'existant côté Claude : les skills `frontend-design` et `theme-factory` d'Anthropic (dernier commit de `theme-factory` le 2026-04-20) donnent une direction esthétique ou dix thèmes génériques. Elles n'imposent pas une identité fixe et ne vérifient rien. Elles ne rendent donc pas la charte redondante, mais un agent peut les appeler à sa place. Le `CLAUDE.md` posé par `init` doit continuer à pointer vers la charte.

## Ce qui distingue déjà le projet

- **Les cibles Python et Office.** Aucun outil trouvé ne produit d'une même source DTCG des thèmes matplotlib, plotly, Streamlit, mermaid et Office (`.thmx`). Style Dictionary et Terrazzo s'arrêtent au web et au mobile, TokenMoulds à Office.
- **La lisibilité des graphiques contrôlée** : écart entre les pas des palettes et distinction des séries, y compris en dyschromatopsie (vision des couleurs altérée), avec des rendus simulés. Seul XIAS fait un travail comparable, et uniquement pour le web.
- **Le cycle complet dans un dépôt** : `init`, puis `audit` (couleurs « charte », « proche » à ΔE00 < 3, « hors-charte ») et `migrer`. Les outils de génération ne vérifient pas qu'un dépôt existant respecte ses jetons.
- **Une installation légère** : bibliothèque standard de Python seulement, `dist/` commité, documentation `CHARTE.md` testée contre les jetons, polices OFL incorporées sans CDN, liste locale de couleurs à éviter.

## Pistes d'inspiration

Classées par rapport gain / effort.

1. **Générer un `DESIGN.md` depuis les jetons** — source : google-labs-code/design.md et awesome-design-md. Ajouter une sortie `DESIGN.md` à `generer.py` (jetons en YAML et règles d'usage tirées de `CHARTE.md`), posée par `init` à côté du `CLAUDE.md`. Ajouter `npx @google/design.md lint` comme contrôle facultatif. Gain : tout agent (Claude, Codex, Cursor), et pas seulement Claude avec le plugin, applique la charte sans installation. Le skill renvoie déjà vers un éventuel `DESIGN.md`. Effort **S**.
2. **Montrer la charte en images** — sources : XIAS (pages de démonstration), Open Props (site d'une page), claude-skins (aperçus générés par le code). Les 49 rendus de `specimens/*/rendus` sont commités, mais le README n'en montre aucun. Ajouter une planche dans le README (palette clair et sombre, un graphique et sa simulation de dyschromatopsie, une diapositive, la bannière), voire une page GitHub Pages générée depuis `specimens/html`. Gain : on juge la charte en dix secondes, et la signature (point or, filet, Sora) devient visible. Effort **S**.
3. **Ajouter un contraste APCA en complément de WCAG 2.1** — source : Radix Colors. Garder le calcul WCAG 2.1 comme seuil, et ajouter dans `contrastes.py` un indicateur APCA, réputé plus juste pour le texte clair sur fond sombre. Gain : direct pour une charte sombre d'abord, où le calcul WCAG 2 peut surévaluer certains contrastes. Effort **S**, sans dépendance (formule publique).
   *Mise à jour du 2026-12-20 : piste mise en réserve. La licence d'APCA (Myndex) n'est pas libre : usage commercial interdit sans contrat, usage non commercial limité au contenu web, nom réservé aux mises en œuvre jugées conformes. À rouvrir si la méthode passe sous licence libre ou entre dans WCAG 3.*
4. **Exporter un thème Tailwind v4** — sources : design.md (`export --format css-tailwind`), Terrazzo. Ajouter à `dist/` un bloc `@theme { … }` assorti à `charte.css`. Gain : les applications web faites avec Tailwind ou shadcn/ui, choix fréquent des agents, se mettent à la charte sans conversion à la main. Effort **S**, si l'un des projets d'Anaël utilise Tailwind. Sinon, à garder en réserve.
   *Mise à jour du 2026-12-20 : aucun projet d'Anaël n'utilise Tailwind (seulement du code tiers recopié dans des dépôts de cours ou de llama.cpp) ; piste mise en réserve.*
5. **Auditer la page rendue, pas seulement le code** — source : XIAS (contraste dans chaque état, jeton par intention). Ajouter à `audit` un mode facultatif qui ouvre une page HTML dans un navigateur sans fenêtre et mesure les contrastes réels, y compris au survol, au focus et en état désactivé, ainsi que la couleur des actions destructives. Gain : détecte les écarts que l'audit statique laisse passer (dégradés, transparences, états). Effort **M à L** : il faut une dépendance de navigateur, donc un groupe facultatif hors du plugin.
   *Mise à jour du 2026-12-20 : proposée à part, après la v1.1.0.*
6. **Des modèles Office complets** — source : TokenMoulds (inactif, mais l'idée est bonne). Produire, en plus du `.thmx`, un `.potx` et un `.dotx` prêts à l'emploi (masques de diapositives, styles de titre, polices incorporées) à partir de `specimens/office/construire.py`. Gain : rapports et présentations à la charte dès l'ouverture du modèle. Effort **M**.

À ne pas copier : refaire Style Dictionary ou Terrazzo en entier (le choix de n'utiliser que la bibliothèque standard est volontaire), ou ajouter des centaines de jetons génériques à la Open Props. La charte vaut par son identité fixe et ses contrôles, pas par l'ampleur de son catalogue.

## Sources

- https://styledictionary.com/ et https://github.com/style-dictionary/style-dictionary (release v5.8.1)
- https://github.com/terrazzoapp/terrazzo
- https://tokens.studio/ et https://github.com/tokens-studio/figma-plugin
- https://open-props.style/ et https://github.com/argyleink/open-props
- https://www.radix-ui.com/colors et https://github.com/radix-ui/colors
- https://github.com/google-labs-code/design.md
- https://github.com/VoltAgent/awesome-design-md
- https://github.com/plugin87/ux-ui-agent-skills
- https://pypi.org/project/tokenmoulds/ (API JSON de PyPI ; https://github.com/BramAlkema/TokenMoulds renvoie une erreur 404)
- https://github.com/anthropics/skills (`skills/theme-factory`, `skills/brand-guidelines`)
- https://docs.streamlit.io/develop/tutorials/configuration-and-theming/shared-org-theme
- `gh search repos --topic design-tokens` et `--topic claude-code-plugin` (2026-12-20)

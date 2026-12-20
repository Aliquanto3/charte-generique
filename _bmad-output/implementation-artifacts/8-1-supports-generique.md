# Story 8.1 : plugin `supports`, moteur générique de skills PowerPoint

Source : `charte-supports` 2026-12-15.1 (paquet « en test » du dépôt privé d'Anaël, extrait dans
`C:\Users\Utilisateur\AppData\Local\Temp\claude\s\941614566997\scratchpad\ws\x\charte-supports-claude\charte-supports`).
Décisions d'Anaël du 2026-12-20 : publication autorisée sous MIT une fois le code nettoyé de toute référence à l'ancienne marque ;
plugin séparé dans la même place de marché ; périmètre minimal.

## Ce que fait le moteur (à garder)
À partir du modèle PowerPoint d'une organisation, réduit à cinq diapositives (couverture, sommaire, chapitre, contenu, fin) :
`analyser.py` en tire un contrat déclaratif (`contrat.json` : ossature, typographie, palette en rôles, tableaux) et la liste des
questions ; `reponses.json` complète ; `assembler.py` écrit le skill `<nom>-supports` (moteur, contrat, modèle), construit un
témoin de 15 diapositives et applique les contrôles (intégrité OOXML, contrastes, accents, débordements, rendu).
Le skill livré compose 27 gabarits et des schémas en formes natives.

## Décisions de l'orchestrateur (consignées)
- **Emplacement** : dans ce dépôt, `plugins/supports/` (`.claude-plugin/plugin.json`, `skills/fabriquer-supports/`).
  Entrée `supports` ajoutée à `.claude-plugin/marketplace.json` (source `./plugins/supports`). Pas de nouveau dépôt.
- **Nom** : plugin `supports`, skill `fabriquer-supports` (il fabrique le skill d'une organisation ; « charte » est déjà pris).
  Les skills produits gardent le nom `<nom>-supports`.
- **Dépendances** : python-pptx, lxml, Pillow, plus un navigateur sans fenêtre déjà installé (Edge ou Chrome) pour le témoin.
  Groupe `supports` du `pyproject.toml`. Le `SKILL.md` lance les commandes par `uv run --with python-pptx --with lxml --with pillow python …`
  si les modules manquent. Le plugin `charte` reste en bibliothèque standard, et rien de `skills/charte/` n'importe ce plugin.
- **Licence** : MIT (celle du dépôt), en-tête de copyright Anaël Yahi ; Carlito (OFL) et le dictionnaire de pyspellchecker (MIT)
  gardent leurs licences jointes.
- **Version** : `plugins/supports/.claude-plugin/plugin.json` en `0.1.0` (premier essai public, moteur encore « en test »).

## Nettoyage (obligatoire, bloquant)
1. **Aucun nom de l'ancienne marque**, ni de ses produits, gabarits ou fichiers (y compris noms de skill, variables d'environnement,
   chemins de cache, noms de modèle, libellés de traduction, docstrings, exemples). Remplacer par des termes neutres
   (`organisation`, `IMAGES_CHARTE`, `modele.pptx`…).
2. **Aucune couleur de l'ancienne marque** : deux valeurs de `~/.claude/charte/eviter.json` (lu en `utf-8-sig`, jamais copié ni cité)
   apparaissent dans `assets/gabarits-css.txt`, `assets/teintes.json`, `reference/aide-memoire-composition.md`,
   `reference/moteur-composition-libre.md`, `scripts/gabarits.py`, `scripts/natifs.py`, `scripts/recettes/propale.py`.
   Les gabarits doivent tirer leurs couleurs des rôles du contrat (`palette_moteur`) ; les valeurs par défaut et les exemples
   prennent les couleurs des jetons de la charte générique (lus par `jetons.charger()` au moment de l'écriture, puis figées si besoin).
3. **Hors périmètre, retirés** : recettes de proposition commerciale (`scripts/recettes/propale.py` et ce qui ne sert qu'à elle),
   logo et banque de visuels de la marque (`recettes/visuels.py` si elle ne sert qu'à cela), résolution d'un skill de marque dans
   `_moteur.py`, `extract_assets.py` s'il ne sert qu'au modèle officiel, entrées de `descriptions_images.py` propres au modèle officiel,
   mentions Copilot Studio / SharePoint propres au contexte d'origine dans `reference/`.
4. **Pas de données réelles** : ni client, ni personne, ni adresse électronique, ni URL interne. Le plan témoin reste fictif et marqué
   `donnees_fictives`.
5. **Garde-fou versionné sans nom** : test `tests/test_supports_neutre.py` qui compare chaque mot (minuscules, sans accents) des
   fichiers de `plugins/supports/` à une liste d'**empreintes SHA-256** de termes interdits (le nom de la marque et ses variantes),
   pour que le nom n'apparaisse jamais en clair dans le dépôt ; et, si `~/.claude/charte/eviter.json` existe, aucune de ses
   couleurs dans ces fichiers (test sauté sinon).

## Critères d'acceptation
- Given le dépôt, When on lance `uv run --group dev pytest`, Then le garde-fou passe et aucun test existant ne casse.
- Given un modèle à cinq diapositives fabriqué à partir de `skills/charte/modeles/charte.potx` (story 8.2), When on lance `analyser.py`
  puis `assembler.py`, Then le skill `charte-generique-supports` est produit et son témoin passe les contrôles (story 8.2).
- Given `plugins/supports/`, When on liste les fichiers, Then aucun ne vient du modèle officiel de l'ancienne marque (aucun `.pptx`
  hors témoin généré, aucune image de marque).
- `uv run --group dev ruff check .` passe (le code importé peut être exclu des règles de style par `per-file-ignores`, pas des
  règles d'erreur `F`).
- Docs : `plugins/supports/README.md` (ce que fait le plugin, installation, dépendances, limites), une section dans le README racine,
  entrée de place de marché.

## Story 8.2 (ensuite) : témoin sur la charte générique
Script `specimens/supports/` qui produit le modèle à cinq diapositives depuis `charte.potx`, lance l'analyse avec des réponses
commitées, assemble `charte-generique-supports`, construit le témoin et commite sa planche PNG. Test CI léger (bibliothèque standard)
sur le contrat produit ; la construction complète reste locale (groupe `supports`).

## Amendements après relecture de la fiche (second avis du 2026-12-20, 14 constats)
- **Nettoyage sur tout le paquet**, pas seulement les fichiers cités : chaque fichier (scripts, reference, modeles, assets, exemples,
  SKILL.md) et chaque **nom de fichier** est passé au crible. Cas connus en plus de la liste ci-dessus : `scripts/atelier.py`,
  `build_deck.py` (variable d'images de la marque, `BANQUE_VISUELS`), `composer.py`, `generer.py`, `charte.py` (`NOM` servant de cache),
  `dom2pptx.py:213`, `recettes/commun.py` (chemin `/mnt/skills/user/<marque>-pptx`), `composition/commun.py:36` (banque de logos),
  `validate_proprietes.py:11` (noms de modèles d'origine dans `TITRES_GENERIQUES`), `extract_assets.py` (à retirer ou rendre générique :
  il ne doit plus citer de modèle nommé), `langue.py`.
- **Hôtes** : garder la prise en charge de Claude (Claude Code, claude.ai) et de Copilot Chat, qui ne sont pas des marques de
  l'organisation d'origine ; chemins d'hôte (`/mnt/data`, `/mnt/user-data`, `/app/workspace`, `appCatalog`) gardés seulement là où ils
  servent à détecter l'hôte ; hôte par défaut : Claude.
- **`reference/moteur-bibliotheque-externe.md`** : retiré en entier (contexte d'origine). Le plan témoin garde ses sources publiques
  (documentation officielle des fournisseurs), qui ne sont pas des données internes.
- **Dépendances complètes** : python-pptx, lxml, Pillow, cairosvg, pdfplumber, pyspellchecker, playwright (navigateur déjà installé,
  canal `msedge` ou `chrome`, jamais de téléchargement implicite). `fc-list` absent (Windows) : repli sans erreur. Toutes dans le groupe
  `supports` et dans la commande `uv run --with …` du SKILL.md. cairosvg demande la bibliothèque native Cairo : si elle manque, message
  clair et limite documentée.
- **Pas de contrôle qui passe en silence** : si pdfplumber, pyspellchecker ou le navigateur manquent, le contrôle concerné est déclaré
  « non exécuté » dans la sortie (ligne `AVIS`), jamais compté comme réussi.
- **Garde-fou, version corrigée** (des empreintes d'un nom court se retrouvent par essais : on n'en versionne pas) :
  - **en CI** : toute couleur écrite en dur dans `plugins/supports/` (hors témoin généré) doit appartenir aux jetons de la charte
    (`jetons.charger()`) ou à `FFFFFF` / `000000` ; aucun chemin `/mnt/skills/user/`, aucun fichier `*_Template.pptx` ;
  - **en local** (sauté en CI, comme `--eviter`) : `~/.claude/charte/termes-interdits.json` (liste de termes, jamais versionnée) et les
    couleurs de `~/.claude/charte/eviter.json` ; découpage des mots sur tout ce qui n'est pas lettre ou chiffre (`_`, `-`, `.`, casse
    mixte), accents retirés, appliqué aussi aux noms de fichiers.
- **Dictionnaire** : vérifier et noter sa source et sa licence dans `assets/` avant de le garder ; sinon le retirer et désactiver le
  contrôle d'orthographe (déclaré non exécuté).

## Revue

Passe 1 (2026-12-20, SHA revu a4ff4ad) : 6 Important corrigés (import du module commercial retiré, constructeur absent, replis de couleurs figés, encodage des sous-processus sous Windows, garde-fou des couleurs en minuscules, fontconfig absent sous Windows et cairo sans bibliothèque native), 3 nits. Témoin de bout en bout : 9 contrôles, aucun échec, rendu PNG non exécuté (LibreOffice absent). SHA 5dc05fd.

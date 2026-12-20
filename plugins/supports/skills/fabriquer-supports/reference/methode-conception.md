> **Dans `{{NOM}}`.** Ce fichier porte la méthode de conception embarquée dans ce paquet.
> « Le skill de template » désigne ce paquet (`scripts/...`, `reference/`). Aucun autre skill n'est
> requis. Ce paquet n'embarque pas de logos : un logo se fournit par le chemin d'un fichier.

# Concevoir un support de présentation

Ce skill décide **quoi dire, dans quel ordre, sous quelle forme et avec quelles preuves**,
puis relit le résultat pour en retirer ce qui trahit un support généré. Le skill de
template décide **à quoi ça ressemble**. Les deux sont nécessaires, aucun ne remplace
l'autre.

Un support en français s'écrit en **français accentué**. Certains fichiers des skills de
template sont rédigés sans accents par contrainte d'outillage : ne pas les imiter.
`{{NOM}}` refuse la livraison d'un support français sans accents.

## Skills à charger avec celui-ci

| Skill | Rôle | Quand |
|---|---|---|
| Un skill de template (`{{NOM}}` pour tout support {{ORGANISATION}}) | Charte, layouts, générateur, porte de livraison | Mode charté |
| `pptx` | Fabrication du fichier. En charté, son rôle se limite au clonage de patterns (`add_slide.py`) : génération et contrôle passent par le skill de template | Toujours |
| `frontend-design` | Poser un système visuel de zéro | Mode libre |

Les charger explicitement, sans attendre un déclenchement automatique, puis **annoncer en
une ligne lesquels sont chargés et lesquels manquent**. Sans cette ligne, un skill absent
passe inaperçu jusqu'à la relecture.

## Deux modes, à trancher en premier

**Mode charté** (profil `branded` du linter). Une charte est en jeu : un skill de
template, un fichier imposé, ou la mention « à la charte ». La charte l'emporte sur tout
choix visuel : fond, palette, typographie, décoration, layouts et slides imposés. Restent
à travailler la rédaction, la narration, la composition, les chiffres et les sources.

**Mode libre** (profil `blank`). Aucune charte disponible, ou l'utilisateur demande
explicitement de s'en passer. Tout s'applique, palette et typographie comprises. Ce mode
n'est pas une absence de règles : lire `references/mode-libre.md`.

Dire le mode retenu en une ligne avant de produire. Si une charte devrait s'appliquer
mais qu'aucun skill de template n'est chargé, **demander avant de produire** plutôt que
d'improviser une identité approchante.

## Workflow

Sept phases. Les phases 1 et 4 se terminent par une validation de l'utilisateur ; les
autres s'enchaînent. Lire la référence indiquée en entrant dans la phase, pas avant.

### 1. Cadrer, écrire la storyline, la noter

Avant toute slide, établir : à qui, pour quelle décision, en combien de temps, et ce qui
part en exec summary contre ce qui part en annexe.

Puis **une phrase par slide, dans l'ordre**. Relues bout à bout, elles doivent former un
argument continu. Toute phrase qui ne le fait pas avancer désigne une slide à couper ou à
déplacer. Noter cette storyline sur les cinq critères de la grille, tant que le coût de
refonte est nul, puis la soumettre avant de générer quoi que ce soit.

Sur un sujet de veille ou réglementaire, commencer par une passe de sourçage : un lien
vérifié par affirmation, ou l'affirmation sort du support.

→ `reference/methode-narration.md`, `reference/methode-grille-notation.md`

### 2. Déclarer le système visuel

**Obligatoire, dans les deux modes, avant de générer.** La créativité ne s'obtient pas en
se demandant d'être créatif : elle vient de décisions explicites, écrites, prises avant la
première slide.

En mode charté, déclarer le **code couleur fonctionnel** : quelle couleur encode quoi, et
quels écarts à la charte sont justifiés par une information. En mode libre, déclarer en
plus la **palette complète** (une couleur dominante, une ou deux de support, une
d'accent) et **un seul système typographique**. Dans les deux cas, annoncer les **formes
visuelles** que le support emploiera et comment elles varient. Trois lignes suffisent, et
elles se soumettent à l'utilisateur.

→ `reference/methode-visuels.md`, et `references/mode-libre.md` en mode libre

### 3. Générer le squelette

Rédiger le plan au format attendu par le skill de template, puis générer. La structure
imposée par la charte n'est jamais court-circuitée.

### 4. Vérifier le rendu contre la storyline

Repasser la grille sur chaque slide de contenu générée : le rendu tient-il la promesse de
la storyline ? Livrer le tableau de notation (une note et une action décisive par slide),
pas un jugement esthétique. Les slides sous 4 sur 5 sont refondues avant d'aller plus
loin. Soumettre le tableau.

→ `reference/methode-grille-notation.md`

### 5. Produire les visuels

Schémas, frises, arbres de décision : **en formes natives éditables**, jamais en image
par défaut. Images et pictogrammes quand ils portent du sens ; à défaut, un placeholder
qui décrit l'objet attendu.

→ `reference/methode-visuels.md`

### 6. Sourcer et documenter

Une ligne de sources cliquables par slide de contenu. Les slides masquées portent le fond
détaillé. Une slide datée liste ce qui reste à vérifier.

→ `reference/methode-production.md`

### 7. Contrôler avant de livrer

Dans cet ordre : intégrité du paquet (validateur du skill de template), passe anti-slop,
contraste mesuré et textes alternatifs, rendu image slide par slide, hygiène du fichier.
Si un contrôle n'a pas été passé, le dire : un support livré sans QA visuelle est un
brouillon présentable, pas un support fini.

→ `reference/methode-production.md`

### Cas particuliers

- **Production commandée** (« génère », « produis-moi ») : le cadrage tient en une ligne
  et la storyline est présentée **avec** le premier squelette, pas avant.
- **Format court** (1-slider, slide isolée à insérer ailleurs) : la structure imposée ne
  s'applique pas. Pas de couverture, pas d'agenda, pas de page de fin.
- **Audit ou refonte d'un support existant** : entrer par la phase 4 (grille sur les
  slides telles qu'elles sont), puis la passe anti-slop.

## Passe anti-slop

Les générateurs convergent vers les mêmes réflexes d'écriture et de composition, et une
audience qui a vu quelques supports générés les reconnaît. La méthode ci-dessus en évite
la plupart en amont ; cette passe attrape le reste.

1. **Linter.** Il lit le `.pptx` et liste les défauts détectables :
   ```bash
   python scripts/lint_slides.py support.pptx --profile branded   # ou blank
   ```
   Il ne bloque jamais : ses remontées invitent à regarder, ce ne sont pas des verdicts.
   Corriger dans le générateur, pas à la main.
2. **Relecture au catalogue.** `reference/anti-slop-writing-tells.md` (rédaction) et
   `reference/anti-slop-visual-tells-common.md` (composition, images, logos) dans les deux modes.
   `references/visual-tells-blank.md` en mode libre **seulement** : appliqué contre une
   charte, il ne retire rien de généré, il casse la marque.

Ce que le linter signale ou laisse passer volontairement : `reference/methode-production.md`,
section « Passe anti-slop ».

## Découper en plusieurs passes

Un support complet dépasse le budget d'outils d'un seul échange, et le symptôme est le
pire possible : un fichier à moitié écrit qui a l'air terminé, avec les contrôles sautés.

- **Seuil.** Au-delà d'une quinzaine de slides ou de trois schémas, découper d'office, et
  annoncer dès le départ le contenu de chaque passe. L'utilisateur doit savoir qu'il
  devra relancer, et sur quoi.
- **Chaque passe se termine sur un fichier valide et ouvrable.** Mieux vaut douze slides
  propres en annonçant la suite que trente slides dont la moitié est vide.
- **Livrer le plan, les scripts et les sources dès la première passe**, avec le fichier.
  C'est ce que l'utilisateur récupère si la session s'interrompt, et ce dont la passe
  suivante repart au lieu de tout régénérer.
- **La QA occupe sa propre passe.** C'est elle qui saute en premier quand le budget se
  tend : contraste, rendu image, linter et validation d'intégrité ne se bricolent pas dans
  les dernières lignes d'une génération.

## Les préférences, en un écran

**Narration.** Le titre porte la conclusion, pas le thème. Une idée par slide. La densité
varie d'une slide à l'autre. Pas de section « Contexte, Analyse, Recommandations » posée
par défaut : c'est l'argument qui fixe la structure.

**Forme.** Blocs jusqu'à trois colonnes et cinq lignes ; tableau au-delà. Un tableau sans
ligne mise en évidence ne démontre rien. Les schémas sont éditables.

**Couleur.** La palette du template domine. Un écart n'est légitime que s'il porte une
information : couleur d'éditeur, juridiction, opposition sémantique. **Jamais rouge et
vert purs** pour opposer avantages et inconvénients : ambre foncé et vert sombre, et
toujours derrière un pictogramme.

**Fond.** Le détail va dans des slides masquées, mises en forme comme du contenu et non
comme des notes. Jamais dans les notes du présentateur, sauf demande contraire.

**Preuve.** Aucun chiffre sans source traçable. Aucune coordonnée inventée. Les contacts
se demandent. Ce qui n'est pas vérifié est nommé comme tel, avec sa date.

**Logos.** Jamais recolorés, jamais déformés. Ce sont des marques : l'autorisation vient
du partenariat éditeur, pas du fait qu'un fichier soit en ligne. Ils viennent de
l'utilisateur, fichier par fichier.

## Ce que ce skill ne fait pas

La charte, les layouts et le générateur appartiennent au skill de template. Les logos
d'éditeurs et leurs règles de diffusion relèvent de l'utilisateur. Le style
rédactionnel d'un auteur appartient à son skill de style s'il en a un, à mobiliser quand le
support doit sonner comme lui.

## Références

| Fichier | Contenu | À lire |
|---|---|---|
| `reference/methode-narration.md` | Storyline, titres, variété, densité, exec summary, slides masquées, ton | Phase 1 |
| `reference/methode-grille-notation.md` | Cinq critères, lecture des notes, quand changer de forme, blocs ou tableau | Phases 1 et 4 |
| `reference/methode-visuels.md` | Direction artistique, schémas natifs, code couleur, images, pictogrammes, logos | Phases 2 et 5 |
| `references/mode-libre.md` | Palette, typographie, test de décoration, placeholders, format court | Mode libre |
| `reference/methode-production.md` | Sources, ce qui ne s'invente pas, contrôles, pièges, accessibilité, réglages du linter | Phases 6 et 7 |
| `reference/anti-slop-writing-tells.md` | Douze défauts d'écriture et leur correction | Passe anti-slop |
| `reference/anti-slop-visual-tells-common.md` | Sept défauts de composition, d'image et de logo | Passe anti-slop |
| `references/visual-tells-blank.md` | Huit défauts de style, hors charte | Passe anti-slop, mode libre seulement |
| `scripts/lint_slides.py` | Linter de `.pptx`, profils `branded` et `blank` | Passe anti-slop |
| `CHANGELOG.md` | Décisions datées et verdicts | Sur demande |

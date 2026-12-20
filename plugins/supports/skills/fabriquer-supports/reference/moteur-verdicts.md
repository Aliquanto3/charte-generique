# Verdicts sur les regles metier

Chaque regle porte la date et le verdict de l'utilisateur. **A relire avant toute
generation** : un verdict prime sur une regle plus ancienne du SKILL.md ou d'un autre
skill. Format : numero, regle, verdict, application.

## Campagne du 18/09/2026 (36 regles, tests et arbitrage)


> `reference/methode-conception.md` n'existe que dans le paquet Copilot. Dans Claude,
> il correspond au skill `designing-slide-decks`.

| # | Regle | Verdict | Application |
|---|---|---|---|
| 1 | Plancher typographique | Plancher par destination : `lecture` 9 pt (defaut), `projection` 12 pt | `commun.regler_destination`, cle `destination` du plan |
| 2 | Plancher relatif a l'echelle | Echelle plafonnee a 1:1, polices sous plancher journalisees | `svg2pptx.dessiner` |
| 3 | Densite | Cible mesuree sur les favoris ; alterner dense / impact ; part de denses selon destination | `reference/methode-conception.md` |
| 4 | Contacts | 3 emplacements, avertir au-dela | `build_deck`, SKILL.md |
| 5 | Couverture | Proposer deux images et demander avant generation ; `"image": false` pour l'assumer | SKILL.md, journal |
| 6 | Agenda | A partir de 3 chapitres | `build_deck` |
| 7 | Contacts absents | Mention « Contacts a completer », bloquante a la porte | `build_deck`, `validate_amorces` |
| 8 | Chapitre vide | Avertir, sauf `contenu_externe: true` | `build_deck` |
| 9 | Pictogrammes | Retires sur les clones ; fentes a pictogramme = norme des recettes (`grille_cartes` par defaut). A verifier au rendu | `reference/methode-conception.md`, `recettes.CATALOGUE` |
| 10 | Zone de contenu | `zone` peut sortir de la zone standard (fond perdu, colonne laterale) | `composer`, `reference/methode-conception.md` |
| 11 | Recettes manquantes | Ecrites : `matrice_cases`, `matrice_en_tetes_degrade`, `panneau_fond_perdu`, `capture_encadree`, `citation` | `recettes.py`, `reference/recettes.md` |
| 12 | Catalogue | 12 recettes au `CATALOGUE`, SKILL.md aligne | `recettes.py` |
| 13 | Ligne de source | Marquee par `data-source`, plus par la taille. A verifier au rendu | `commun.source`, `svg2pptx` |
| 14 | Courbes | Bezier rejouees en freeform natif ; arcs signales. A verifier au rendu | `svg2pptx._freeform_bezier` |
| 15 | Vert en texte | Autorise sur fond sombre seulement, mesure par le contraste | `charte.md` |
| 16 | Jetons hors template | Palette etendue documentee avec usages | `charte.md` |
| 17 | Rouge et vert sombres derriere pictogramme | Conserve | — |
| 18 | Logos | `logo()` lit un fichier fourni, largeur bornee a 3 x hauteur, fond opaque refuse. A verifier au rendu | `commun.logo` |
| 20 | Illustrations du credential | Cartouches par defaut, `images_libres` accepte | `build_credential` |
| 21 | Blocs vs tableau | Blocs jusqu'a 4 x 8 si peu de texte par case | `charte.md` |
| 22 | Accentuation | Au plus un tiers, dans les deux skills | `build_deck`, `reference/methode-conception.md` |
| 23 | Variante de tableau | `lignes` par defaut. A verifier au rendu | `build_deck.VARIANTE_DEFAUT` |
| 24 | Emoji | Toleres dans le corps en BRANDED, signales dans les titres | `lint_slides` |
| 25 | Tirets cadratins | Toujours signales et retires | `lint_slides` (inchange) |
| 26 | Filigrane | Formule d'attribution seulement. A verifier au rendu | `lint_slides` |
| 27 | Titres-etiquettes | « Contexte », « Enjeux », « Recommandations »… signales sur le titre | `lint_slides.TITRES_ETIQUETTES` |
| 28 | Grille de notation | Avant generation, sur la storyline | `reference/methode-conception.md` |
| 29 | Decoupage | Plan et schemas persistes dans outputs des la premiere passe | `reference/methode-conception.md` |
| 30 | Faux positif credential | Liste blanche des libelles du layout Identity. A verifier au rendu | `validate_amorces` |
| 31 | Messages des validateurs | Position dans le deck affichee. A verifier au rendu | `positions.py`, `verifier.py` |
| 33 | Contraste | Sondage 5 x 3 au coeur du cadre, pire fond retenu | `validate_contraste` |
| 34 | Rendu dans la porte | `validate_rendu.py` : hors-slide, chevauchement, debordement, surface vide, PNG | `verifier.py --rendu` |
| 35 | Retroaction des arbitrages | Ce fichier | — |
| 36 | Favoris comme reference | `reference/favoris/` avec rendus et mesures | — |
| 37 | Accents du francais | Regle absolue : tout texte de support en francais accentue ; controle bloquant `validate_accents.py`, avertissement de `build_deck` sur le plan (releve du 18/09/2026) | `verifier.py`, `build_deck.py`, SKILL.md |
| 38 | Message de bas de slide | Clé `message` du plan, bande réservée sous le schéma ; les cartes calculent leurs hauteurs sur le texte replié et avertissent quand il déborde (relevé PowerPoint du 18/09/2026) | `composer.py`, `recettes.carte` |

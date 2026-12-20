# Schéma du contrat de charte (`contrat.json`)

Un skill de charte n'a de code que `scripts/generer.py`. Tout le reste est déclaratif, ici.
Une entrée absente ou `null` signifie « la charte n'a pas cet élément » : le moteur saute la
slide correspondante et le journal le dit.

| Clé | Contenu |
|---|---|
| `nom`, `organisation`, `version`, `moteur_min` | Identité ; `nom` = nom du dossier du skill |
| `template` | Chemin du .pptx, relatif au skill |
| `ossature.couverture` | `layout`, `sans_image`, idx `titre`, `sous_titre`, `mention`, `image`, `sous_titre_max` |
| `ossature.agenda` | `seuil_chapitres`, `variantes` [{max, layout}], `remplissage` (`cases` ou `liste`), `zone`, `numerotation` (ex. `arabicPeriod`), `titre_defaut`, `format_numero` |
| `ossature.chapitre` | `layout`, idx `titre` et `numero`, `format_numero` (`{n}.`, `{n:02d}`), `titre_ligne_2`, `titre_largeur_pt`, `titre_taille_pt` |
| `ossature.sous_chapitre` | Idem chapitre, `format_numero` avec `{m}` ; `null` si absent |
| `ossature.contacts` | `layout`, `emplacements` [[nom, niveau, tel, mail]], `vide` ; `null` si absent |
| `ossature.fin` | `layout`, `texte`, `texte_defaut` |
| `contenu` | `layout_titre_seul`, idx `sur_titre` / `mention` (ou `null`), `zone`, `zone_sources`, `zone_tableau` (pouces), `layouts_autorises`, `purger_layouts` |
| `typographie` | `titres`, `corps`, `pile_svg`, `mesure` {normal, gras, marge, exacte}, `mesure_titres`, `dossier_polices`, `alias_rendu` |
| `palette` | Charte documentée : couleurs, `interdits`, `exceptions_charte` |
| `palette_moteur` | Rôles : `marque`, `marque_mid`, `marque_clair`, `profond`, `profond_mid`, `accent`, `accent_sombre`, `oppose`, `alerte`, `encre`, `gris_texte`, `gris_sec`, `panneau`, `filet`, `fond_doux`, `ligne_tableau` |
| `tableau` | `entete`, `alternance`, `filet`, `accentuee`, `texte_entete_plein` (nom de couleur du thème ou RRGGBB) |
| `patterns_retenus` | {numéro de slide de démo : {elements}} ; `{}` si aucun |
| `liste_noire` | {numéro : raison} |
| `amorces` | Textes d'amorce du template à bloquer |
| `accents_exceptions` | Mots à ne pas corriger (sigles, marques en minuscule) |
| `assets` | `images`, `extraction_images`, `pictogrammes`, `logos` |
| `rendu.bas_natif` | Bandes du bas occupées par le masque, en fractions de largeur |

## Rôles de la palette moteur

Les recettes n'utilisent que des rôles. Contraintes à vérifier en posant les valeurs :
`marque`, `profond`, `profond_mid`, `oppose` et `alerte` portent du texte blanc (contraste ≥ 4,5:1) ;
`accent` porte du texte noir ou sert d'aplat ; `accent_sombre` sert de couleur de chiffre
sur fond clair (≥ 4,5:1).

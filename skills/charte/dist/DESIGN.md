---
version: alpha
name: "Charte générique"
description: "Charte graphique sobre, sombre d'abord, version 2.1.0, contrastes WCAG 2.1 AA vérifiés."
colors:
  primary: "#8DB0F7"
  dark:
    fond: "#0F1318"
    surface: "#161B22"
    surface-alt: "#1E242C"
    texte: "#E8ECF2"
    texte-attenue: "#A3ADBA"
    primaire: "#8DB0F7"
    sur-primaire: "#0A1733"
    bouton: "#E8ECF2"
    bouton-survol: "#FFFFFF"
    sur-bouton: "#0F1318"
    accent-texte: "#E3C26B"
    accent-doux: "#3A3112"
    succes: "#8CC7A0"
    succes-doux: "#15291D"
    alerte-texte: "#F0A35E"
    alerte-doux: "#3A2614"
    erreur: "#EE8C84"
    erreur-doux: "#3B1C1A"
  light:
    fond: "#F6F8FB"
    surface: "#FFFFFF"
    surface-alt: "#ECF0F5"
    texte: "#121821"
    texte-attenue: "#4F5A68"
    primaire: "#1D5BC2"
    sur-primaire: "#FFFFFF"
    bouton: "#121821"
    bouton-survol: "#2A3442"
    sur-bouton: "#FFFFFF"
    accent-texte: "#8A5F00"
    accent-doux: "#FBF1D6"
    succes: "#1B7043"
    succes-doux: "#E2F1E8"
    alerte-texte: "#9A4A00"
    alerte-doux: "#FDEBDA"
    erreur: "#B3261E"
    erreur-doux: "#FCE4E1"
typography:
  headline-xl:
    fontFamily: "Sora"
    fontSize: 48px
    fontWeight: 600
    lineHeight: 1.2
  headline-lg:
    fontFamily: "Sora"
    fontSize: 36px
    fontWeight: 600
    lineHeight: 1.2
  headline-md:
    fontFamily: "Sora"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 1.2
  headline-sm:
    fontFamily: "Sora"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 1.2
  body-lg:
    fontFamily: "Atkinson Hyperlegible"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 1.5
  body-md:
    fontFamily: "Atkinson Hyperlegible"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: "Atkinson Hyperlegible"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "Atkinson Hyperlegible"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.5
  code:
    fontFamily: "JetBrains Mono"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: 6px
  md: 10px
  lg: 14px
  full: 999px
spacing:
  s1: 4px
  s2: 8px
  s3: 12px
  s4: 16px
  s5: 24px
  s6: 32px
  s7: 48px
  s8: 64px
components:
  dark-page:
    backgroundColor: "{colors.dark.fond}"
    textColor: "{colors.dark.texte}"
    typography: "{typography.body-sm}"
  dark-surface:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.texte}"
    typography: "{typography.body-sm}"
  dark-surface-attenuee:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.texte-attenue}"
    typography: "{typography.body-sm}"
  dark-panneau:
    backgroundColor: "{colors.dark.surface-alt}"
    textColor: "{colors.dark.texte}"
    typography: "{typography.body-sm}"
  dark-lien:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.primary}"
    typography: "{typography.body-sm}"
  dark-bouton-principal:
    backgroundColor: "{colors.dark.bouton}"
    textColor: "{colors.dark.sur-bouton}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.s3}"
  dark-bouton-principal-survol:
    backgroundColor: "{colors.dark.bouton-survol}"
    textColor: "{colors.dark.sur-bouton}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.s3}"
  dark-pastille-primaire:
    backgroundColor: "{colors.dark.primaire}"
    textColor: "{colors.dark.sur-primaire}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
  dark-bandeau-accent:
    backgroundColor: "{colors.dark.accent-doux}"
    textColor: "{colors.dark.accent-texte}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  dark-bandeau-alerte:
    backgroundColor: "{colors.dark.alerte-doux}"
    textColor: "{colors.dark.alerte-texte}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  dark-bandeau-erreur:
    backgroundColor: "{colors.dark.erreur-doux}"
    textColor: "{colors.dark.erreur}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  dark-bandeau-succes:
    backgroundColor: "{colors.dark.succes-doux}"
    textColor: "{colors.dark.succes}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  light-page:
    backgroundColor: "{colors.light.fond}"
    textColor: "{colors.light.texte}"
    typography: "{typography.body-sm}"
  light-surface:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.light.texte}"
    typography: "{typography.body-sm}"
  light-surface-attenuee:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.light.texte-attenue}"
    typography: "{typography.body-sm}"
  light-panneau:
    backgroundColor: "{colors.light.surface-alt}"
    textColor: "{colors.light.texte}"
    typography: "{typography.body-sm}"
  light-lien:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.light.primaire}"
    typography: "{typography.body-sm}"
  light-bouton-principal:
    backgroundColor: "{colors.light.bouton}"
    textColor: "{colors.light.sur-bouton}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.s3}"
  light-bouton-principal-survol:
    backgroundColor: "{colors.light.bouton-survol}"
    textColor: "{colors.light.sur-bouton}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.s3}"
  light-pastille-primaire:
    backgroundColor: "{colors.light.primaire}"
    textColor: "{colors.light.sur-primaire}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
  light-bandeau-accent:
    backgroundColor: "{colors.light.accent-doux}"
    textColor: "{colors.light.accent-texte}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  light-bandeau-alerte:
    backgroundColor: "{colors.light.alerte-doux}"
    textColor: "{colors.light.alerte-texte}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  light-bandeau-erreur:
    backgroundColor: "{colors.light.erreur-doux}"
    textColor: "{colors.light.erreur}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
  light-bandeau-succes:
    backgroundColor: "{colors.light.succes-doux}"
    textColor: "{colors.light.succes}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
    padding: "{spacing.s3}"
---

# Charte générique

Généré par generer.py depuis charte.tokens.json — ne pas modifier.

## Overview

Charte sobre et lisible, sombre d'abord. Tout texte atteint 4,5:1 sur son fond et toute marque non textuelle 3:1.
Le sens ne passe jamais par la seule couleur : un statut porte une icône ou un libellé.
Un seul geste fort par écran : le bouton principal, neutre et très contrasté. Le bleu sert à naviguer et à sélectionner, l'or à signaler.

## Colors

- Les couleurs vivent dans `colors.dark` (thème par défaut) et `colors.light` ; `primary` est le bleu du thème sombre.
- Bouton principal : `bouton` sur `sur-bouton`, jamais un aplat bleu. Boutons secondaires : contour `trait-fort` sur `surface`.
- Liens : `primaire`, toujours soulignés dans le texte courant, `primaire-vif` au survol.
- Statuts : texte coloré sur un fond doux (`*-doux`), toujours avec une icône ou un libellé. L'or : `accent` pour les filets, `accent-texte` pour le texte.
- Aucune couleur en dur : on prend les valeurs dans les jetons ou dans les fichiers de `dist/`.

## Typography

- Titres : Sora 600.
- Texte et interface : Atkinson Hyperlegible 400 et 700. Code : JetBrains Mono.
- Polices sous licence OFL, servies localement, sans CDN. Repli : la pile sans sa première police.
- Échelle (px) : legende 12, petit 14, base 16, grand 18, titre-4 22, titre-3 28, titre-2 36, titre-1 48.

## Layout

Espacements de 4 à 64 px (`s1` à `s8`). Fond uni, sans motif ni grille. Traits de 1 px.

## Shapes

Rayons : `sm` pour les champs et pastilles, `md` pour les boutons et cartes, `lg` pour les panneaux et modales, `full` pour les badges.

## Components

Chaque paire fond/texte ci-dessus respecte 4,5:1 ou plus.
Anneau de focus de 2 px, décalé de 2 px, visible sur tout élément interactif.

## Do's and Don'ts

- À faire : prendre les couleurs dans les jetons, doubler la couleur d'un statut par une icône ou un libellé, souligner les liens du texte courant.
- À ne pas faire : coder une couleur en dur, faire un aplat de bouton en bleu, coder une information par la seule couleur, charger une police depuis un CDN.

Charte complète : `docs/CHARTE.md` du dépôt https://github.com/Aliquanto3/charte-generique ; fichiers prêts à l'emploi dans `dist/`.

# Visuels : direction artistique, schémas, images, logos

Sommaire : Poser une direction artistique avant de générer · Les schémas se font en formes natives · Le code couleur porte l'information · Opposition avantages et inconvénients · Images, pictogrammes, logos

## Poser une direction artistique avant de générer

Trois lignes écrites, avant la première slide : quelles formes visuelles le support
emploiera, quel code couleur fonctionnel, et comment la forme varie d'un visuel à l'autre.

Sans cette décision, la génération converge vers une série de rectangles arrondis à
pictogrammes, tous identiques. Cette uniformité est elle-même le tell : sur six visuels,
il en faut au moins deux dont la **forme** diffère réellement — un axe temporel, un arbre,
une frise, une carte.

## Les schémas se font en formes natives

La zone standard sous le titre (12,41 x 5,55 pouces) n'est pas une frontière : un
panneau à fond perdu, une colonne latérale, un bandeau pleine largeur se posent avec la
clé `zone` du plan hors de cette zone, Le titre et la ligne de source restent à leur place.

Une image n'est pas modifiable dans PowerPoint. Un support de consultant se reprend, se
corrige et se démembre : le schéma doit être un ensemble de rectangles, de connecteurs et
de zones de texte.

Méthode qui fonctionne : composer le schéma en SVG avec un module de primitives communes,
contrôler le rendu à l'écran, puis convertir en formes natives par un convertisseur maison.
Le SVG sert de source régénérable, le PowerPoint sert de livrable éditable. **Conserver
les scripts** : ils permettent de régénérer après correction.

Trois écueils vérifiés lors de la conversion :

- Une zone de texte sans retour à la ligne grandit autour de son centre, pas de son coin.
  Dimensionner la boîte au texte et laisser le retour à la ligne actif.
- Les définitions de pointes de flèche d'un SVG contiennent des tracés : les parcourir
  crée des chevrons parasites sur la slide.
- Le titre gravé dans le schéma double celui de la slide. Le schéma ne porte ni titre, ni
  sous-titre, ni ligne de source : la slide les porte, avec ses propres placeholders.

## Le code couleur porte l'information

La palette du template domine. Un écart n'est légitime que s'il encode quelque chose :
la juridiction où vivent les données, l'éditeur concerné, une opposition sémantique.
Décoratif, l'écart est une faute.

Le trait encode aussi : plein pour ce qui transporte la donnée métier, tirets pour la
politique et la télémétrie, pointillés pour les journaux. Un lecteur technique cherche
d'abord ce qui traverse une frontière.

Chaque schéma porte une légende. Tous les schémas d'un même support partagent le même
code, sinon il faut le réapprendre à chaque slide.

## Opposition avantages et inconvénients

**Ni rouge ni vert purs.** Environ 8 % des hommes ont une déficience de vision des rouges
et des verts : une opposition portée par ces seules teintes leur est invisible. Beaucoup
de chartes interdisent par ailleurs le texte clair sur leur vert d'accentuation.

La règle : le pictogramme, croix contre coche, porte le signal principal. La couleur le
double. Ambre foncé et vert sombre, tous deux au contraste suffisant avec du blanc.
Recolorer aussi les puces et les bordures, sans quoi la moitié de la slide reste neutre.

L'ordre des colonnes suit le titre : si le titre annonce un coût, les pertes viennent en
premier, même si la convention veut le positif d'abord.

## Images, pictogrammes, logos

Une image qui n'apporte rien est un défaut, pas un remplissage. Préférer une capture
réelle, un vrai schéma, une photo du contexte. Les pictogrammes du template sont
décoratifs par défaut : ils ne se justifient que s'ils portent du sens. Nuance : les slides de référence du cabinet portent en médiane douze
images par slide, logos et pictogrammes de repérage compris. Un pictogramme qui
identifie une case (un acteur, une étape, un livrable) porte du sens ; c'est le
pictogramme posé « pour faire joli » qui n'en porte pas. Dans les recettes
`{{NOM}}`, `grille_cartes` (fente à pictogramme) est le défaut, `grille_blocs`
la variante dense sans icône.

Dans un support interne, une capture d'écran de l'outil, de la documentation ou de la
page officielle vaut mieux qu'une description : elle prouve et elle guide. Chaque bloc de
contenu gagne un pictogramme quand il sert au repérage — un par bloc, pris dans le
template, jamais pour meubler.

**Placeholders : seulement ce qui est réellement inconnu.** Une personne identifiée se
nomme, avec son rôle et son crédential (« certifié CCAR-P », « a passé les trois
examens ») : c'est ce qui donne envie de venir la voir. Et toute ressource interne citée
— tracker, page de portail, procédure — est un lien cliquable dans le corps de la slide,
pas seulement une mention en ligne de sources.

**Quand l'objet visuel n'existe pas** — introuvable en ligne, non générable — poser un
placeholder nommé qui décrit précisément ce qui est attendu, plutôt qu'une image
approchante. L'éditeur humain corrige ensuite.

**Logos d'éditeurs.** Jamais recolorés, jamais déformés, jamais dans une composition qui
suggère un endossement. Wikipédia n'est pas une preuve de libre utilisation : le droit des
marques survit à la mise en ligne. L'autorisation vient du partenariat éditeur.

**Ce paquet n'embarque aucun logo.** Demander à l'utilisateur les fichiers des logos
nécessaires, en une seule fois, de préférence détourés sur fond transparent, et
**poursuivre sans si les fichiers ne viennent pas** : la demande ne bloque pas la
génération. Un logo fourni se passe par le chemin de son fichier (ou par le dossier
`LOGOS_CHARTE`), jamais ajouté au paquet du skill.

Deux vérifications avant usage. La **diffusion** : une entrée marquée `restreinte` a été
fournie par un partenaire sous condition, elle ne sort pas en clientèle sans contrôle.
La **provenance** : une entrée `a_completer` n'a pas de source tracée — acceptable en
interne, à régler avant un support client.

Vérifier enfin la résolution et la transparence : un fond opaque se verra sur les slides
colorées, et un logo de 300 pixels ne dépasse pas la vignette.

---
name: fabriquer-supports
description: >-
  Fabrique, à partir du modèle PowerPoint d'une organisation, un skill qui génère des
  présentations à sa charte. Utiliser ce skill dès que l'utilisateur fournit un modèle
  PowerPoint (.pptx) et veut « un skill de slides à notre charte », « adapter le
  générateur de présentations à ce modèle », « créer le skill PowerPoint de telle
  organisation », ou refaire un tel skill après un changement de modèle. Lit le modèle, pose
  les questions utiles, construit un support témoin, puis livre le skill prêt à importer.
  Ne pas utiliser pour produire directement une présentation : c'est le rôle du skill livré.
version: 0.1.0
---

# Fabriquer le skill de supports d'une organisation

Version 0.1.0 (en test). Ce paquet contient un moteur de génération de présentations, sans charte.
Il en fait un skill autonome pour une organisation, à partir de son modèle PowerPoint.

## Règles

1. **Le modèle ne quitte pas cet environnement.** Aucune commande de ce skill n'emploie le réseau.
   N'envoie le modèle ni son contenu nulle part, et ne le décris pas au-delà de ce que l'analyse écrit.
2. **Tout passe par les deux commandes de ce skill** (`analyser.py`, `assembler.py`). N'écris pas
   le contrat à la main, ne modifie pas les scripts du moteur, n'écris aucun autre script.
3. **Rien n'est deviné en silence.** Pose à l'utilisateur toutes les questions que l'analyse
   liste, en une fois, et attends ses réponses avant d'assembler.
4. **Le verdict des commandes se recopie tel quel.** Ne revendique aucun contrôle non exécuté.
5. Note le chemin absolu de ce skill dans `SKILL`. Dans Copilot Chat (le chemin contient
   `appCatalog` et `/mnt/data` existe), commence ta réponse par `SKILL : fabriquer-supports`, travaille
   dans `~/travail`, ouvre le fichier de l'utilisateur avec ton outil de fichiers pour le faire
   arriver sous `/mnt/data`, et rends les fichiers produits en pièces jointes, pas en liens `sandbox:`.

## Lancer les commandes

Python 3.11 ou plus, avec python-pptx, lxml, Pillow, cairosvg, pdfplumber, pyspellchecker et playwright,
plus un navigateur déjà installé (Edge ou Chrome ; rien n'est téléchargé) pour le support témoin.
Si `python -c "import pptx, lxml, PIL"` échoue, préfixer chaque commande `python …` de ce skill par :
`uv run --with python-pptx --with lxml --with pillow --with cairosvg --with pdfplumber --with pyspellchecker --with playwright`.
cairosvg demande la bibliothèque native Cairo : sans elle, les aperçus PNG des schémas manquent et la
commande le dit. Un contrôle qui n'a pas pu tourner sort en ligne `AVIS - non exécuté` : le dire, ne pas le
compter comme réussi.

## Ce qu'il faut à l'utilisateur

Un fichier PowerPoint au modèle de l'organisation, réduit à **cinq slides, dans cet ordre** :

1. couverture ;
2. sommaire ;
3. séparateur de chapitre ;
4. slide de contenu vide (titre seul, ou titre et zone de texte) ;
5. page de fin ou de conclusion.

Si le fichier fourni n'a pas ces cinq slides, l'analyse le dit : demander à l'utilisateur de le
réduire dans PowerPoint, sans rien reconstruire soi-même.

## Procédure

1. **Analyser le modèle.**
   `python $SKILL/scripts/analyser.py <modele.pptx> -o ~/travail/charte`
   La commande affiche ce qu'elle a lu (`analyse.md`) et la liste « À confirmer ».
2. **Montrer l'analyse et poser les questions.** Recopie le compte rendu, puis pose les questions
   de la liste en une fois. Pour une couleur, donne les choix proposés avec leur code. Ajoute
   toujours : « Le nom du skill sera `<nom>-supports` : cela vous convient-il ? »
3. **Reporter les réponses** dans `~/travail/charte/reponses.json`, puis relancer l'analyse avec elles :
   ```json
   {"organisation": "Nom exact", "nom": "nom-court-supports", "palette_moteur.marque": "1D5BC2",
    "palette_moteur.accent": "E0B54A", "ossature.chapitre.format_numero": "Partie {n}"}
   ```
   `python $SKILL/scripts/analyser.py <modele.pptx> -o ~/travail/charte --reponses ~/travail/charte/reponses.json`
   Une clé de `reponses.json` est le chemin d'une valeur du contrat, tel que la question le donne
   (`cle`) ; `nom` est le nom du skill, en minuscules et tirets. Une couleur s'écrit en six caractères
   hexadécimaux, sans `#`. N'y écris que ce que l'utilisateur a dit.
4. **Assembler et construire le support témoin.**
   `python $SKILL/scripts/assembler.py ~/travail/charte <modele.pptx> -o ~/travail/sortie`
   La commande écrit le skill, construit un support témoin de 15 slides avec lui, et contrôle les
   limites d'import. Le paquet vise Claude par défaut ; ajouter `--hote copilot` pour Copilot Chat.
5. **Montrer la planche du témoin** (`~/travail/sortie/temoin_planche.png`) et demander à
   l'utilisateur ce qui ne va pas : couleurs, titres, sommaire, séparateurs, pied de page. Les
   données du témoin sont fictives et marquées comme telles.
6. **Corriger si besoin** : compléter `reponses.json`, puis reprendre aux étapes 3 et 4. Deux
   réglages fréquents : `palette_moteur.profond` (couleur sombre des aplats, quand celle qui est
   déduite ne convient pas) et `ossature.fin.texte_defaut` (texte de la page de fin).
7. **Livrer** `~/travail/sortie/<nom>-supports.zip` et le support témoin, avec ce mode d'emploi :
   « Importez le fichier .zip comme skill, puis demandez une présentation en nommant
   l'organisation. » Recopie les lignes `ÉCART` et `AVIS` de la commande, s'il y en a.

## Lire la sortie des commandes

| Message | Que faire |
|---|---|
| `Les 9 contrôles passent : le fichier peut être livré.` | Le témoin est bon : passer à l'étape 5 |
| `CAPACITÉ DÉPASSÉE` sur le témoin | La zone de contenu du modèle est très basse. Le dire à l'utilisateur, livrer le skill quand même : il demandera des textes plus courts |
| `LIVRAISON BLOQUÉE`, `FAIL` | Recopier les lignes à l'utilisateur. Si elles citent un titre ou un pied de page, le modèle a une particularité que l'analyse n'a pas lue : le dire, ne pas contourner |
| `ÉCART - …` | Le paquet dépasse une limite d'import : le signaler à la livraison |
| `Modèle illisible` ou question sur le nombre de slides | Demander un modèle réduit aux cinq slides attendues |
| `AVIS - non exécuté : …` | Un contrôle n'a pas pu tourner ici (module ou outil absent). Le recopier à la livraison, ne jamais le présenter comme réussi |
| `NAVIGATEUR INDISPONIBLE` | Le dire : le témoin ne peut pas être mis en page ici. Relancer avec `--sans-temoin` et prévenir que le skill n'a pas été essayé |

## Ce que fait le skill livré, et ce qu'il ne fait pas

- Il compose 27 gabarits de slides, des tableaux et des schémas en formes PowerPoint natives, sur
  le modèle de l'organisation, avec ses couleurs et ses polices, et contrôle chaque fichier avant
  livraison.
- Il ne produit ni proposition commerciale, ni chiffrage, ni CV, ni référence de mission.
- Il n'embarque ni logos ni banque d'images : ils se fournissent à la demande, fichier par fichier.
- La largeur de certaines polices est estimée : après le premier support, vérifier dans PowerPoint
  qu'aucun texte ne passe à la ligne là où l'aperçu le montrait sur une seule.

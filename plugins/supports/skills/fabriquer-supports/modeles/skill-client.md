---
name: {{NOM}}
description: >-
  Génère des présentations PowerPoint à la charte {{ORGANISATION}}, sur son modèle officiel.
  Utiliser ce skill dès qu'il faut produire ou compléter un support {{ORGANISATION}} : comité
  de pilotage, restitution, note de cadrage, point d'avancement, formation. Se déclenche sur
  « présentation {{ORGANISATION}} », « PPT », « deck à la charte », « slides », « support »,
  ou toute demande de PowerPoint dans un contexte {{ORGANISATION}}. Compose chaque slide à
  partir de gabarits (comparaison, matrice, chiffres clés, planning, graphiques), de tableaux
  et de schémas, en formes natives éditables. Ne produit ni proposition commerciale, ni CV,
  ni référence de mission. Ne pas utiliser pour un PowerPoint hors charte {{ORGANISATION}}.
version: {{VERSION}}
---

# Génération de présentations {{ORGANISATION}}

Version {{VERSION}} du {{DATE}}. Paquet `{{NOM}}`.

## Principe

Le modèle ne place rien à la main. Pour chaque slide, il choisit une **forme** et en fournit le
**contenu** dans un plan JSON. Une seule commande construit le support sur le modèle officiel et
enchaîne les contrôles de livraison.

| Forme | Ce que c'est |
|---|---|
| Gabarit | Une slide entière déjà composée (27 gabarits). Un navigateur calcule la mise en page, un convertisseur la dépose en formes PowerPoint natives et éditables |
| Recette, tableau | Des formes composées par le moteur à partir des clés du plan |
| Schéma | Architecture, organisation : la seule forme où des coordonnées sont encore écrites |

Ce paquet est autonome : n'active aucun autre skill.

| Dossier du paquet | Contenu |
|---|---|
| `scripts/`, `assets/`, `contrat.json` | La commande de construction, les gabarits, le modèle officiel et sa description |
| `reference/`, `exemples/` | Les modes d'emploi et un plan d'exemple |
| `reference/methode-*.md`, `reference/anti-slop-*.md` | La méthode : storyline, titres-conclusions, passe anti-slop |

## Ce que prévoit le modèle {{ORGANISATION}}

{{BLOC_CHARTE}}

Détail : `reference/charte.md`.

## À lire en premier : hôte et règles communes

Ce skill tourne dans **Microsoft 365 Copilot Chat** et dans **Claude**. Identifie l'hôte : si le
chemin de ce skill contient `appCatalog` et que `/mnt/data` existe, tu es dans Copilot Chat ;
sinon, dans Claude. La langue du livrable est celle de la demande, sauf mention contraire.

1. **Tout passe par les scripts de ce skill.** N'utilise ni ton générateur de présentation intégré,
   ni un autre skill de slides, et n'écris aucun script de mise en page, de coordonnées ou de
   retouche du `.pptx` produit. Seul un schéma s'écrit en script (règle 7). Si le dossier de ce
   skill n'est pas monté dans ton environnement d'exécution, dis-le et arrête-toi.
2. **Chemins.** Note le chemin absolu de ce skill dans `SKILL` et lance toujours les scripts par
   ce chemin. Le plan, les fichiers intermédiaires et les rendus restent dans un dossier de
   travail ; seul le fichier final est livré.
3. **Fichiers de l'utilisateur** (joints ou téléversés). Passe aux scripts le **chemin
   exact** de chaque fichier, jamais un balayage de dossier.
4. **Reprendre une slide existante.** Ne la reconstruis jamais dans un gabarit : voir « Autres
   besoins ».
5. **Images et logos.** Ce paquet n'embarque ni banque d'images ni logos. Une image ou un logo se
   désigne par le chemin d'un fichier fourni par l'utilisateur ; sans fichier, compose sans. Une
   image générée ne s'emploie que si l'utilisateur la demande, jamais pour un schéma.
6. **Livraison.** Recopie le verdict de la commande tel quel et ne revendique aucun contrôle que
   tu n'as pas exécuté. Un contrôle en échec se corrige sur la forme, jamais sur le sens : ne
   change ni un statut, ni un chiffre, ni une conclusion, ni le nombre de phases ou d'options pour
   le faire passer. Si la commande répond « NAVIGATEUR INDISPONIBLE », dis-le à l'utilisateur et
   propose-lui le support sans gabarit : n'écris pas ta propre mise en page.
7. **Schémas.** Avant d'écrire un script de schéma, lis `reference/aide-memoire-composition.md` :
   noms, paramètres et retours de toutes les fonctions. Ne lis pas le code source pour les deviner.

### Dans Copilot Chat

- Commence toujours ta réponse par la ligne `SKILL : {{NOM}}`.
- Travaille dans `~/travail` (`mkdir -p ~/travail && cd ~/travail`).
- Ouvre chaque fichier de l'utilisateur avec ton outil de fichiers pour le faire arriver sous
  `/mnt/data`. Ne balaie jamais `/mnt/data`, qui contient des fichiers sans rapport, et n'y
  supprime que les fichiers que tu y as créés dans cette réponse.
- Livraison : `cp ~/travail/support.pptx ~/travail/support_planche.png /mnt/data/`, puis rends les
  deux en téléchargement, en pièces jointes et non en liens `sandbox:`. Le verdict de la commande
  fait foi : si un autre validateur de l'hôte signale le fichier, recopie son message tel quel et
  livre quand même.

### Dans Claude

- Travaille dans un dossier de travail propre à la conversation, jamais dans le dossier du skill.
- Livraison : dépose le fichier final là où l'hôte le rend à l'utilisateur.

### Dans les deux

Méthode et anti-slop sont intégrées à ce paquet : avant le plan, suivre
`reference/methode-conception.md` ; après la construction, lancer
`python $SKILL/scripts/lint_slides.py support.pptx --profile branded` et trancher chaque
signalement avec `reference/anti-slop-regles.md`.

## Procédure

1. **Cadrer et écrire la storyline** selon `reference/methode-conception.md` : un message par
   slide, le titre porte la conclusion. Ne pas choisir de gabarit avant d'avoir le message.
   Demander en une fois ce qui manque pour construire.
2. **Lire** `reference/gabarits.md` (contenu attendu et capacité de chaque gabarit) et
   `reference/format-du-plan.md` (structure du plan : couverture, chapitres, sources).
3. **Choisir, slide par slide** : un gabarit si le message correspond à l'un d'eux (tableau
   ci-dessous), sinon une autre forme dans le même plan (section « Slides hors gabarit »). Ne pas
   écrire de script de composition libre pour une slide de texte : si aucun gabarit ne convient et
   qu'un tableau ne suffit pas, le dire à l'utilisateur et proposer le gabarit le plus proche.
4. **Écrire le plan**, au format de `reference/format-du-plan.md`. Une slide à gabarit porte
   `gabarit`, `contenu`, `titre`, et si besoin `sur_titre` et `sources`.
   **Tout le contenu vient de la demande de l'utilisateur.** Le plan du dossier `exemples/` montre
   la forme d'un plan, rien d'autre : ne jamais en copier une slide, ni en reprendre un texte, un
   chiffre ou une date. Une information que la matière ne donne pas ne s'invente pas : laisser le
   champ facultatif vide, ou poser la question.
5. **Construire** : `python $SKILL/scripts/atelier.py construire plan.json -o support.pptx`. La
   commande enchaîne mise en page, contrôle de capacité, construction, dépôt et contrôles de
   livraison.
6. **Regarder la planche** produite (`support_planche.png`) avant de livrer. Un contrôle qui passe
   ne dit pas que la slide est bonne : vérifier que chaque slide dit son message au premier regard.
7. **Livrer** le `.pptx` seulement si la commande se termine par « le fichier peut être livré ».
   Recopier à l'utilisateur chaque ligne `AVIS` et chaque avertissement de la sortie : ce sont des
   défauts connus du fichier, pas des détails de fabrication.

## Quelle forme pour quel contenu

Choisir la forme de chaque slide **avant** d'écrire le plan, à partir de ce que la slide contient.

| Contenu de la slide | Forme | Jamais |
|---|---|---|
| Des enjeux (ou des risques) dont chacun reçoit une réponse | gabarit `vis-a-vis` | un gabarit de texte |
| Qui échange quoi avec qui : 3 à 5 acteurs autour d'un acteur central | recette `acteurs_flux` | un `schema` écrit à la main |
| Schéma : architecture, organisation, plus de 5 acteurs | `schema`, en composition libre | `couches`, `exemple-file` |
| Engagements, principes, conditions de réussite : 4 à 6 éléments de même poids | gabarit `cartes-numerotees` | un tableau à deux colonnes |
| Données en lignes et colonnes | gabarit `tableau-donnees` (8 lignes et 6 colonnes au plus) ; au-delà, `tableau` | un tableau simple quand `tableau-donnees` suffit |
| Un profil ou un diagnostic sur plusieurs axes (maturité, compétences) | gabarit `radar` | `pente` ou un autre graphique posé sans le dire |
| Des éléments à situer sur deux axes (priorisation, positionnement) | gabarit `matrice-2x2` | une liste de texte |
| Un message qui a la forme d'un gabarit du tableau suivant | ce gabarit | |
| Une figure qu'aucun gabarit ne dessine : camembert, carte, courbe à plusieurs séries | `schema` en composition libre, ou une recette du moteur (`barres`, `proportions` : `reference/moteur-recettes.md`) | un gabarit « approchant » posé sans le dire |
| Proposition commerciale, chiffrage, CV, référence de mission | aucune : ce skill ne les produit pas, le dire | un gabarit détourné |

Deux règles, que la commande contrôle en partie :

- **Un gabarit ne sert pas plus de trois fois par support.** Au-delà, le plan est refusé
  (« GABARIT RÉPÉTÉ »). Une répétition voulue s'assume à la racine du plan :
  `"formes_assumees": ["repetition:chiffres-cles"]`, seulement si l'utilisateur l'a demandée.
- **Quand aucune forme ne convient, le dire.** Si l'utilisateur demande une figure précise, soit la
  dessiner en composition libre, soit proposer une autre forme **en l'annonçant dans la réponse**.
  Ne jamais remplacer en silence.

## Quel gabarit pour quel message

| Le message de la slide | Gabarit |
|---|---|
| Une thèse, puis 2 à 4 options décrites chacune par un message | `these-et-lignes` |
| Des options comparées critère par critère, avec un état par case | `matrice-statuts` |
| Une démarche en 3 ou 4 filtres qui mène à une recommandation | `entonnoir-et-recommandation` |
| 3 ou 4 chiffres qui portent la démonstration | `chiffres-cles` |
| Un état de départ opposé à un état cible | `avant-apres` |
| Une conviction à faire retenir, seule ou avec 1 à 3 faits | `phrase-forte` |
| Un classement de 3 à 8 valeurs, dont une ou deux portent le message | `barres-classees` |
| Les parts d'un tout (2 à 5), dont une domine ou compte | `repartition` |
| Le calendrier d'un projet : phases, jalons, livrables, pilotage | `planning` |
| Un chiffre qui justifie une progression en 3 à 5 niveaux (échelle de maturité) | `constat-et-echelle` |
| 2 ou 3 scénarios côte à côte, dont éventuellement celui que l'on recommande | `options-cartes` |
| Où l'on en est dans une démarche, et ce que couvre l'étape en cours | `etape-active` |
| Les temps d'une méthode, dont un est souligné, sans dire où l'on en est | `etape-active` avec `"lecture": "mise-en-avant"` |
| Un mécanisme expliqué par un cas concret déroulé pas à pas | `exemple-file` |
| La synthèse d'un dossier : message, chiffres, décisions, avancement, risque, échéance | `bento-synthese` |
| 2 à 4 options notées sur 3 à 6 critères qualitatifs (boules de Harvey) | `tableau-harvey` |
| Ce qui entoure un cœur, en 3 à 5 couches | `couches` |
| Une évolution dans le temps, avec la conclusion écrite sur le graphique | `barres-annotees` |
| D'où vient l'écart entre deux chiffres (cascade) | `cascade` |
| Qui progresse et qui ne suit pas, entre un avant et un après (pente) | `pente` |
| 3 à 10 éléments situés sur deux axes, dont un quadrant est prioritaire | `matrice-2x2` |
| Un profil sur 3 à 8 axes, une à quatre séries : état actuel et cible, par exemple | `radar` |
| 4 à 6 éléments de même poids, chacun un titre et une phrase | `cartes-numerotees` |
| Des données en lignes et colonnes, avec les lignes à remarquer surlignées | `tableau-donnees` |
| 3 à 5 enjeux, risques ou pratiques courantes, chacun avec la réponse apportée | `vis-a-vis` |
| La gouvernance d'un projet : 3 instances, ce qu'elles décident, qui y siège | `gouvernance` |
| Le périmètre d'un projet : inclus, prérequis, hors périmètre | `perimetre` |
| Un plan de sprints : objectif, livré, démonstration, charge demandée | `sprints` |

Varier les gabarits : pas deux fois le même à la suite, trois fois au plus par support, et pas plus
d'une `phrase-forte` ni d'un `bento-synthese` par chapitre.

## Objets natifs et groupes

Le fichier produit se retouche dans PowerPoint : chaque carte ou tuile est un groupe,
`matrice-statuts` et `tableau-donnees` sont de vrais tableaux, `barres-classees` et `radar` des
graphiques modifiables par leurs données. La clé `"natif"`, à côté de `contenu`, change ce choix
pour une slide. Ne la poser que si l'utilisateur le demande. Détail : `reference/gabarits.md`.

## Procédés communs

Trois clés se posent sur n'importe quelle slide à gabarit, à côté de `contenu` :

| Clé | Effet | Quand l'employer |
|---|---|---|
| `"progression": {"etapes": […], "active": 2}` | Pastilles en haut à droite, l'étape en cours mise en avant | Pour situer la slide dans une démarche : mêmes étapes sur tout le chapitre |
| `"bandeau": "…"` | Phrase de conviction sous le titre | Quand le titre conclut et qu'une seconde phrase dit quoi en penser |
| `"tampon": "Illustratif"` | Tampon d'état en haut à droite | « Illustratif », « Préliminaire » : un contenu qui n'est pas encore un résultat |

Ne pas les poser partout : un bandeau sur chaque slide ne dit plus rien.

## Slides hors gabarit

Elles s'écrivent dans le même plan.

| Besoin | Clé de la slide | Où lire le détail |
|---|---|---|
| Acteurs et flux | `"recette": {"nom": "acteurs_flux", "arguments": {"acteurs": {…}, "flux": […]}}` | `reference/moteur-recettes.md`, dernière section |
| Tableau au-delà de `tableau-donnees` | `tableau` | `reference/format-du-plan.md` |
| Schéma d'architecture | `schema` (SVG écrit avec les primitives du moteur) | `reference/redaction-svg.md` |

Un schéma d'architecture reste écrit à la main : c'est la seule forme où des coordonnées sont
choisies par le modèle. L'écrire avec les primitives du moteur (`boite`, `zone`, `fleche`), pas en
SVG brut : elles replient le texte et posent les pointes de flèche. Le relire sur la planche avec
une attention particulière.

Ne pas écrire « Données fictives » dans un `sur_titre` : `"donnees_fictives": true`, à la racine du
plan, s'en charge sur la couverture et sur chaque slide.

## Slide trop vide : la commande bloque

Une slide peu remplie bloque la livraison (« SLIDE(S) TROP VIDE(S) ») : agrandir le contenu, passer
à un gabarit, ou fusionner la slide avec une voisine. Une slide volontairement aérée s'assume dans
le plan, à la racine : `"maigres_assumees": [numéros de slide]`.

## Autres besoins

| Besoin | Commande | À lire avant |
|---|---|---|
| Reprendre telle quelle une slide d'un fichier existant | `python $SKILL/scripts/importer_slides.py inventaire <chemin>`, puis la clé `externe` du plan | `reference/format-du-plan.md` |
| Auditer un support existant sans le modifier | `python $SKILL/scripts/atelier.py auditer support.pptx` ; recopier le rapport, ne rien corriger sans demande | — |
| Recontrôler un fichier déjà produit | `python $SKILL/scripts/generer.py verifier --rendu --planche support.pptx` | `reference/porte-de-livraison.md` |
| Support sans gabarit, demandé ainsi ou faute de navigateur | `python $SKILL/scripts/generer.py build_deck plan.json -o support.pptx`, puis `verifier` | `reference/format-du-plan.md` |

## Règles de contenu

- **La capacité se respecte, elle ne se contourne pas.** Si la commande répond « CAPACITÉ
  DÉPASSÉE », réécrire plus court ou retirer un élément. Ne jamais chercher à réduire une police.
- **Corriger la forme, jamais le sens.** Un contrôle en échec ne justifie pas de changer un statut,
  un chiffre, une conclusion ou le nombre d'éléments d'une démonstration. Raccourcir les textes
  d'abord ; si cela ne suffit pas, le dire à l'utilisateur.
- **Chiffres et statuts sourcés.** Une valeur ou un statut vient d'une source citée dans `sources`
  ou des éléments fournis par l'utilisateur. Sinon, poser `"donnees_fictives": true` à la racine.
- **Langue.** Français par défaut. Support en anglais : poser `"langue": "en"` à la racine du plan
  dès le premier jet, et écrire tout le plan en anglais.
- **Accents et typographie.** Écrire le français avec ses accents. Les apostrophes courbes et les
  espaces insécables sont posées par la commande.
- **Gras** : `**ainsi**` dans les textes courants, une fois par slide au plus.

## Lire la sortie de la commande

| Message | Que faire |
|---|---|
| `Les 9 contrôles passent : le fichier peut être livré.` | Verdict de réussite. Les lignes `AVIS` ou `WARN` qui l'accompagnent se recopient dans la réponse, elles ne se corrigent pas en boucle |
| `PLAN REFUSÉ`, `GABARIT RÉPÉTÉ`, `TEXTE DE REMPLISSAGE` | Corriger le plan selon le message ; ne pas contourner par `formes_assumees` |
| `CAPACITÉ DÉPASSÉE` | Raccourcir le champ nommé, ou retirer un élément ; les aperçus sont dans `support_atelier/` |
| `LIVRAISON BLOQUÉE`, `SLIDE(S) TROP VIDE(S)` | Un contrôle de livraison échoue : corriger la forme, reconstruire |
| `NAVIGATEUR INDISPONIBLE` | Le dire, proposer le support sans gabarit (« Autres besoins ») |
| `skill : … \| version … \| N fichiers` | Première ligne de la commande : la version qui s'exécute |

Tout autre message (`AVIS - …`, `NOTE - …`, `ERREUR DU MOTEUR`, `ÉCHEC`) : `reference/sortie-de-la-commande.md`.

## Limites connues

- Les capacités écrites dans `reference/gabarits.md` sont des maximums, mesurés sur une zone de
  contenu plus haute que celle de ce modèle : la commande dit ce qui dépasse, raccourcir alors.
- Les tableaux et graphiques natifs et les schémas ne sont pas mis en page par le navigateur : leur
  capacité est estimée. Regarder ces slides sur la planche avant de livrer.
- `barres-annotees`, `cascade`, `pente` et `repartition` sont faits de formes : pour changer un
  chiffre, modifier le plan et reconstruire.
- Le contrôle de rendu emploie une police de substitution quand celle de la charte n'est pas
  installée : un retour à la ligne peut différer dans PowerPoint. Le signaler à la livraison.

# Gabarits de slide

Chaque gabarit occupe la zone de contenu d'une slide à titre. La slide porte
toujours `titre` (la conclusion, deux lignes au plus), et si besoin `sur_titre` et `sources`.

Les longueurs données sont des repères. **Le contrôle de capacité de la commande fait foi** : il
mesure le texte réellement mis en page et nomme le champ qui déborde.

Exemple complet : `exemples/plan-temoin.json`.

**Ces exemples montrent la forme, pas le fond.** Leur contenu est fictif : ne pas copier une slide d'exemple, ni en reprendre un texte ou un chiffre. Chaque champ se remplit avec la matière de l'utilisateur.

Un gabarit s'ajuste à un contenu court : les cartes et les chevrons prennent la hauteur de leur texte et le bloc se centre dans la zone. Inutile d'ajouter du texte pour remplir.

## these-et-lignes

Une thèse sur aplat de la couleur principale à gauche, 2 à 4 options à droite. À choisir quand la slide défend une
idée et la décline option par option.

```json
{"gabarit": "these-et-lignes", "titre": "…", "sources": [["Libellé", "https://…"]],
 "contenu": {
  "these": {"etiquette": "Ce qui décide", "phrase": "…", "note": "…"},
  "lignes": [
   {"logo": "azure", "nom": "Azure AI Foundry", "message": "…",
    "details": [["Socle", "…"], ["Runtime", "…"]]}
  ]}}
```

| Champ | Capacité |
|---|---|
| `these.phrase` | 70 caractères ; obligatoire |
| `these.etiquette`, `these.note` | 20 et 110 caractères ; facultatifs |
| `lignes` | 2 à 4 |
| `lignes[].nom`, `message` | 30 et 80 caractères ; obligatoires |
| `lignes[].details` | 0 à 3 couples [libellé de 10 caractères, texte de 45]. Un détail précise sa propre ligne : ne pas y ranger une information sans rapport avec elle |
| `lignes[].logo` | chemin d'une image fournie par l'utilisateur ; facultatif. Sans aucun logo, la colonne disparaît |

## matrice-statuts

Critères en lignes, options en colonnes, un statut et un constat par case. À choisir pour une
comparaison où l'on veut voir d'un coup d'œil ce qui est acquis et ce qui reste à trancher.

```json
{"gabarit": "matrice-statuts", "titre": "…",
 "contenu": {
  "critere": "Critère de décision",
  "colonnes": [{"nom": "Azure AI Foundry", "logo": "azure"}, {"nom": "AWS Bedrock"}],
  "lignes": [
   {"libelle": "Intégration au SI", "accent": true,
    "cellules": [{"statut": "a_qualifier", "texte": "…"}, {"statut": "couvert", "texte": "…"}]}
  ],
  "legende": {"a_qualifier": "à qualifier en pilote"},
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `colonnes` | 2 à 4 options ; nom de 20 caractères. Ne pas y compter la colonne des libellés |
| `lignes` | 3 à 7 ; `libelle` de 24 caractères |
| `cellules` | autant que de colonnes ; `texte` de 40 caractères (60 sur deux lignes à 5 lignes ou moins) |
| `statut` | `couvert`, `partiel`, `a_qualifier`, `absent`, ou aucun (texte seul) |
| `accent` | `true` surligne la ligne ; deux lignes au plus, celles qui départagent |
| `legende` | facultatif : remplace le libellé d'un statut dans la légende, générée automatiquement |
| `a_retenir` | 130 caractères ; facultatif |

Un statut est une affirmation : il se justifie par une source, comme un chiffre.

**Rendu** : un tableau PowerPoint natif. L'utilisateur y ajoute une ligne avec la touche Tab, et le statut est un
caractère de texte (✓ couvert, ◐ partiel, ▲ à qualifier, ✕ absent). `"recommande": true` sur une colonne la teinte ;
cette clé n'a d'effet que sur le tableau natif. La capacité du tableau natif est estimée : la commande refuse la
cellule trop longue en donnant la longueur à viser. Avec `"natif": false` sur la slide, la matrice est dessinée en
formes, avec des pictogrammes de statut : rendu plus fin, retouche plus longue.

## entonnoir-et-recommandation

3 ou 4 filtres successifs à gauche, la recommandation sur aplat à droite. À choisir quand la
conclusion découle d'une démarche ordonnée. L'ordre des étapes doit être réel : les numéros sont affichés.

```json
{"gabarit": "entonnoir-et-recommandation", "titre": "…",
 "contenu": {
  "etapes": [{"titre": "Cloud de confiance", "points": ["…", "…", "…"]}],
  "recommandation": {"etiquette": "Recommandation", "phrase": "…",
                     "criteres": [["Sécurité", "…"], ["Qualité", "…"]]}}}
```

| Champ | Capacité |
|---|---|
| `etapes` | 3 ou 4 ; `titre` de 22 caractères, sans numéro : le gabarit numérote |
| `etapes[].points` | 1 à 3 ; 48 caractères chacun |
| `recommandation.phrase` | 75 caractères ; obligatoire |
| `recommandation.criteres` | 0 à 3 couples [libellé de 9 caractères, texte de 30] |

## chiffres-cles

3 ou 4 chiffres en grand sur aplat. À choisir quand les chiffres portent la démonstration à eux
seuls. Pour une série ou une évolution, préférer une recette du moteur (`barres`, `proportions`) ou le gabarit `barres-annotees`.

```json
{"gabarit": "chiffres-cles", "titre": "…",
 "contenu": {
  "chiffres": [{"valeur": "−38 %", "libelle": "de temps de traitement", "detail": "…"}],
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `chiffres` | 3 ou 4 |
| `valeur` | 8 caractères à 3 chiffres, 6 à 4 chiffres ; unité comprise, sur une seule ligne |
| `libelle` | 40 caractères ; dit ce que le chiffre mesure |
| `detail` | 70 caractères ; facultatif : périmètre, date ou méthode de mesure |
| `a_retenir` | 130 caractères ; facultatif |

**Hiérarchie** : un chiffre est mis en avant sur une carte sombre, les autres sont sur des cartes claires alignées.
Poser `"accent": true` sur le chiffre principal ; sans cela, c'est le premier. `"etiquette"` (20 caractères) est
facultative sur chaque chiffre.

## avant-apres

Deux états face à face : le départ en clair à gauche, la cible sur aplat à droite. À choisir pour
une transformation, un avant et un après, un problème et sa réponse.

```json
{"gabarit": "avant-apres", "titre": "…",
 "contenu": {
  "avant": {"etiquette": "Aujourd'hui", "titre": "…", "points": ["…", "…"]},
  "apres": {"etiquette": "Cible à douze mois", "titre": "…", "points": ["…", "…"]},
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `avant.titre`, `apres.titre` | 40 caractères |
| `points` | 2 à 5 par côté ; 55 caractères (110 sur deux lignes à 4 points ou moins) |
| `etiquette` | 24 caractères ; par défaut « Aujourd'hui » et « Cible » |
| `a_retenir` | 130 caractères ; facultatif |

Le même nombre de points des deux côtés, dans le même ordre, se lit mieux : chaque ligne de
gauche trouve sa réponse en face.

**Dimensions** : pour comparer ligne à ligne, nommer ce que chaque ligne compare. Soit `"dimensions": ["Gouvernance",
"Outils", …]` à la racine de `contenu` (une par point, dans l'ordre), soit des points écrits
`{"dimension": "Gouvernance", "texte": "…"}`. Une dimension tient en 14 caractères.

## phrase-forte

Une phrase seule sur aplat pleine largeur, appuyée par 0 à 3 faits. À choisir pour une conviction
à faire retenir, en ouverture ou en clôture de chapitre. Une seule par chapitre.

```json
{"gabarit": "phrase-forte", "titre": "…",
 "contenu": {
  "etiquette": "Notre conviction", "phrase": "…", "complement": "…",
  "appuis": [{"valeur": "3", "libelle": "…"}]}}
```

| Champ | Capacité |
|---|---|
| `phrase` | 110 caractères avec appuis, 90 sans ; obligatoire |
| `complement` | 130 caractères ; facultatif |
| `appuis` | 0 à 3 ; `valeur` de 4 caractères, `libelle` de 70 |

Le titre de la slide et la phrase ne doivent pas se répéter : le titre conclut, la phrase frappe.

## barres-classees

Graphique : 3 à 8 barres horizontales, classées, avec un chiffre clé sur aplat à droite. À choisir
quand une ou deux valeurs portent le message. Donner les séries dans l'ordre d'affichage.

```json
{"gabarit": "barres-classees", "titre": "…",
 "contenu": {
  "unite": "k",
  "series": [{"libelle": "Questions sur les garanties", "valeur": 310, "accent": true},
             {"libelle": "Résiliation", "valeur": 60}],
  "note": "Demandes traitées en 2026, en milliers.",
  "cle": {"etiquette": "Les deux premiers motifs", "valeur": "62 %", "libelle": "…", "note": "…"}}}
```

| Champ | Capacité |
|---|---|
| `series` | 3 à 8 ; `valeur` est un nombre, l'unité se donne une fois dans `unite`. Une unité de plus de 3 caractères (« min/jour ») s'affiche une seule fois, au-dessus des barres |
| `libelle` | 30 caractères |
| `accent` | `true` sur les barres dont parle le titre : une ou deux |
| `note` | 90 caractères ; périmètre, date, unité |
| `cle` | facultatif : `valeur` de 6 caractères, `libelle` de 45, `note` de 140. Sans `cle`, le graphique prend toute la largeur |

**Rendu** : un graphique PowerPoint natif, modifiable par ses données (clic droit, « Modifier les données »).
Avec `"natif": false` sur la slide, les barres sont dessinées en formes.

## repartition

Graphique : les parts d'un tout en barre segmentée, détaillées en cartes. À choisir pour 2 à 5
parts. Remplace les anneaux de pourcentage.

```json
{"gabarit": "repartition", "titre": "…",
 "contenu": {
  "parts": [{"libelle": "Phase 2 : Pilote", "valeur": 55, "accent": true,
             "details": ["40 jours sur 73", "8 semaines"]}],
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `parts` | 2 à 5 ; les `valeur` font 100. Pour des valeurs brutes, donner `unite` (ex. `"jours"`) : la barre reste proportionnelle |
| `libelle` | 28 caractères (20 à 4 ou 5 parts) |
| `details` | 0 à 3 lignes de 30 caractères |
| `accent` | `true` sur la part dont parle le titre : une seule |

## planning

Calendrier d'une mission : phases en lignes, périodes en colonnes, jalons, livrables et ligne de
pilotage.

```json
{"gabarit": "planning", "titre": "…",
 "contenu": {
  "bandeau": "2027", "periodes": ["Janvier", "Février", "Mars", "Avril"],
  "phases": [
   {"titre": "Phase 1 : Cadrage", "objectif": "Objectif : …", "debut": 0, "fin": 0,
    "jalons": [{"col": 0, "libelle": "Lancement et 6 entretiens", "type": "entretien"}],
    "livrables": [{"col": 1, "libelle": "Grille de mesure", "format": "excel"}]}],
  "pilotage": {"titre": "Pilotage", "detail": "…", "points": [0, 1, 2, 3]}}}
```

| Champ | Capacité |
|---|---|
| `periodes` | 3 à 8 |
| `phases` | 2 à 5 ; `titre` de 28 caractères, `objectif` de 70. À 4 phases, la mise en page se resserre (un jalon et un livrable par phase tiennent). À 5 phases, jalons seuls : pas de `livrables` |
| `debut`, `fin`, `col`, `points` | rang de période à partir de 0 ; les demi-périodes s'écrivent 0.5, 1.5… |
| `jalons` | un par période et par phase ; `type` : `atelier`, `entretien`, `restitution`, `arbitrage`, `jalon` ; `libelle` de 30 caractères |
| `livrables` | 0 à 3 par phase ; `format` : `powerpoint`, `word`, `excel`, `pdf` (affichés par leur icône), ou `sharepoint`, `web` (étiquette en texte) ; `libelle` de 35 caractères |

La légende des pictogrammes est générée à partir des types employés.

## Procédés communs à toute slide à gabarit

Trois clés se posent sur la slide, à côté de `gabarit` et `contenu`. Elles sont facultatives.

```json
{"gabarit": "options-cartes", "titre": "…",
 "progression": {"etapes": ["Cadrage", "Prototype", "Bilan"], "active": 2},
 "tampon": "Illustratif",
 "bandeau": "La vraie question n'est pas … mais **quelles briques garder en main**.",
 "contenu": {…}}
```

| Clé | Ce qu'elle pose | Capacité |
|---|---|---|
| `progression` | Pastilles en haut à droite, l'étape en cours mise en avant (fil d'Ariane, breadcrumb, tracker) | 2 à 5 étapes de 14 caractères ; `active` de 1 à n |
| `tampon` | Tampon d'état en haut à droite : « Illustratif », « Préliminaire », « Version A » (sticker) | 18 caractères |
| `bandeau` | Bandeau de conviction sous le titre : la phrase qui dit quoi penser avant le détail (so what) | 190 caractères, `**gras**` admis |

- `bandeau` prend de la hauteur au gabarit : raccourcir le contenu si la capacité est dépassée. Il est
  refusé sur `couches`, `barres-annotees`, `cascade` et `pente`, dont le dessin occupe toute la zone.
- `progression` sert à situer la slide dans une démarche : même liste d'étapes sur toutes les slides d'un chapitre.
- Ne pas écrire « Données fictives » en `tampon` : `"donnees_fictives": true` à la racine du plan s'en charge.

Deux éléments reviennent dans plusieurs gabarits :

- **Étiquette de maturité** (`maturite`) : `"mur"`, `"en_essor"`, `"emergent"`, ou `{"texte": "Pilote", "ton": "vert"}`
  (`ton` : `vert`, `violet`, `ambre` ; 14 caractères).
- **Jauges à trois points** (`jauges`) : une note entière de 0 à 3 par critère de `criteres` (1 à 4 critères, 28 caractères chacun).
- **Colonne de constat** (`constat`) : `{"etiquette": "Le constat", "valeur": "5 jours", "legende": "…", "texte": ["…", "…"], "source": "…"}`.
  `valeur` est le chiffre-héros (9 caractères) ; `legende` 80 caractères ; `texte` 0 à 2 paragraphes de 110 caractères.

## constat-et-echelle

Un constat chiffré en colonne de la couleur principale à gauche, 3 à 5 niveaux numérotés à droite, du premier au
dernier (échelle de maturité, stepper vertical). À choisir quand un chiffre justifie une progression.

```json
{"gabarit": "constat-et-echelle", "titre": "…",
 "contenu": {
  "constat": {"etiquette": "Le constat", "valeur": "5 jours", "legende": "…", "texte": ["…", "…"]},
  "niveaux": [
   {"nom": "Recherche dans les garanties", "texte": "…", "complement": ["Prérequis", "…"], "maturite": "mur"}
  ]}}
```

| Champ | Capacité |
|---|---|
| `niveaux` | 3 à 5 |
| `niveaux[].nom`, `texte` | 34 et 75 caractères ; obligatoires |
| `niveaux[].complement` | couple [étiquette de 12 caractères, texte de 50] ; facultatif |
| `niveaux[].maturite` | étiquette de maturité ; facultative |

## options-cartes

2 ou 3 options en cartes ombrées, avec jauges. Si une option porte `"recommande": true`, elle est
mise en avant et les autres passent en retrait (pricing table, option recommandée). À choisir pour
présenter des scénarios, et pour conclure sur celui que l'on conseille.

```json
{"gabarit": "options-cartes", "titre": "…",
 "contenu": {
  "criteres": ["Rapidité de mise en service", "Différenciation", "Effort d'ingénierie"],
  "options": [
   {"etiquette": "Scénario B", "nom": "Plateforme configurée", "valeur": "4 mois", "unite": "avant la mise en service",
    "points": ["…", "…", "…"], "jauges": [2, 3, 2], "recommande": true, "pourquoi": "…",
    "pied": ["À retenir quand", "…"]}
  ]}}
```

| Champ | Capacité |
|---|---|
| `options` | 2 ou 3 ; une seule `recommande` |
| `options[].etiquette`, `nom` | 14 et 26 caractères ; obligatoires |
| `options[].valeur`, `unite` | 10 et 30 caractères ; facultatifs |
| `options[].points` | 2 à 4 lignes de 55 caractères |
| `options[].jauges` | une note de 0 à 3 par critère ; facultatif. Une note vient de la matière : si elle ne permet pas de noter une option sur un critère, ne pas poser de jauges. La commande rappelle de les faire valider |
| `options[].pourquoi` | 110 caractères ; seulement sur l'option recommandée |
| `options[].pied` | couple [étiquette de 18 caractères, texte de 50] ; facultatif |

## etape-active

Les étapes d'une démarche en chevrons, l'étape en cours mise en avant, et jusqu'à trois cartes qui
la détaillent (slide-repère, tracker). À reprendre à chaque chapitre en changeant `active`.

Deux lectures, à choisir selon ce que la slide affirme :

- `"lecture": "avancement"` (par défaut) dit où l'on en est : les étapes passées portent « terminée »,
  l'étape active « en cours », et un repère « Vous êtes ici » la désigne. À réserver à un projet
  réellement en cours.
- `"lecture": "mise-en-avant"` souligne un temps d'une méthode ou d'un parcours sans rien dire de
  l'avancement : aucun statut, aucun repère. C'est la lecture à prendre pour décrire une méthode dans
  une proposition, où rien n'a commencé.

```json
{"gabarit": "etape-active", "titre": "…",
 "contenu": {
  "active": 2,
  "etapes": [{"nom": "Cadrage", "texte": "…"}, {"nom": "Prototype", "texte": "…"}, {"nom": "Pilote", "texte": "…"}],
  "details": [{"etiquette": "Ce que l'on fait", "titre": "…", "texte": "…"}]}}
```

| Champ | Capacité |
|---|---|
| `etapes` | 3 à 5 ; `nom` de 15 caractères, `texte` de 65 (50 à cinq étapes) |
| `active` | numéro de l'étape en cours, ou de l'étape soulignée |
| `lecture` | `avancement` (défaut) ou `mise-en-avant` |
| `repere` | 26 caractères ; facultatif. Remplace « Vous êtes ici », ou ajoute un repère en lecture `mise-en-avant` (« Le cœur de la méthode ») |
| `details` | 0 à 3 cartes ; `etiquette` de 26 caractères, `titre` de 34, `texte` de 85 |

## exemple-file

Un mécanisme en étapes à gauche, un cas concret déroulé ligne à ligne à droite (exemple filé,
worked example). À choisir pour faire comprendre un fonctionnement par un exemple.

```json
{"gabarit": "exemple-file", "titre": "…",
 "contenu": {
  "boucle": {"titre": ["La boucle", "de travail"], "etapes": ["Comprendre", "Chercher", "Rédiger", "Vérifier", "Répondre"], "retour": [4, 2]},
  "exemple": {"titre": "Exemple : …", "lignes": [{"etape": "Comprendre", "texte": "…"}, {"etape": "Chercher", "texte": "…", "retour": true}]},
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `boucle.etapes` | 3 à 5, de 12 caractères ; la dernière est l'aboutissement (en vert) |
| `boucle.retour` | [étape de départ, étape d'arrivée] : dessine la flèche de retour ; facultatif. Ne la poser que si la matière décrit un retour en arrière : une suite d'étapes n'est pas une boucle |
| `exemple.titre` | 85 caractères |
| `exemple.lignes` | 4 à 8 ; `etape` reprend un nom de `boucle.etapes`, `texte` de 80 caractères ; `"retour": true` encadre la ligne |
| `a_retenir` | 150 caractères ; facultatif |

## bento-synthese

Une synthèse en tuiles de tailles inégales (bento grid) : le message en grande tuile, deux
chiffres, les décisions attendues, l'avancement, une alerte, une échéance. À choisir pour une slide
de synthèse ou d'ouverture de comité. Toutes les tuiles sont obligatoires.

```json
{"gabarit": "bento-synthese", "titre": "…",
 "contenu": {
  "message": {"etiquette": "Le message", "phrase": "Démarrer par **deux usages guidés**, …", "note": "…"},
  "chiffres": [{"etiquette": "Délai visé", "avant": "5 j", "valeur": "3 j", "legende": "…"},
               {"etiquette": "Budget", "valeur": "121 k€", "legende": "…"}],
  "decisions": {"etiquette": "Ce que nous vous demandons de décider", "points": ["…", "…", "…"]},
  "avancement": {"etiquette": "Où nous en sommes", "texte": "…", "etapes": ["Cadrage", "Prototype", "Pilote"], "active": 2},
  "alerte": {"etiquette": "Le risque principal", "texte": "…"},
  "echeance": {"etiquette": "Prochaine étape", "valeur": "14 décembre", "legende": "…"}}}
```

| Champ | Capacité |
|---|---|
| `message.phrase`, `note` | 75 et 110 caractères ; `**gras**` passe en vert dans la phrase |
| `chiffres` | exactement 2 ; `valeur` de 8 caractères, `avant` de 5, `legende` de 45 |
| `decisions.points` | 2 ou 3 lignes de 70 caractères |
| `avancement` | `texte` de 55 caractères ; 3 ou 4 `etapes` de 14 caractères |
| `alerte.texte` | 85 caractères |
| `echeance` | `valeur` de 12 caractères, `legende` de 40 |

## tableau-harvey

Des options en colonnes, des critères en lignes, une boule de Harvey par case (Harvey balls). À
choisir pour comparer 2 à 4 options sur 3 à 6 critères qualitatifs. Pour trois critères au plus,
préférer les jauges de `options-cartes`.

```json
{"gabarit": "tableau-harvey", "titre": "…",
 "contenu": {
  "colonnes": [{"etiquette": "Scénario A", "nom": "Tout acheter"}, {"nom": "Plateforme configurée", "recommande": true}],
  "lignes": [{"critere": "Rapidité de mise en service", "detail": "Délai avant les premiers utilisateurs", "notes": [4, 3]}],
  "lecture": ["Rapide, mais générique", "Le meilleur compromis"]}}
```

| Champ | Capacité |
|---|---|
| `colonnes` | 2 à 4 ; `nom` de 28 caractères ; `etiquette` de 12 ; une seule `recommande` |
| `lignes` | 3 à 6 ; `critere` de 38 caractères, `detail` de 42 |
| `lignes[].notes` | un entier par colonne : 0 vide, 1 quart, 2 moitié, 3 trois quarts, 4 plein |
| `lecture` | un texte de 26 caractères par colonne ; facultatif |

Écrire les critères dans le sens où « plein » veut dire « bien » : « Sobriété en effort interne »,
pas « Effort interne ».

## couches

3 à 5 couches concentriques, de l'extérieur vers le cœur, chacune reliée à sa légende (onion
diagram). À choisir quand le message porte sur ce qui entoure un cœur.

```json
{"gabarit": "couches", "titre": "…",
 "contenu": {
  "couches": [{"nom": "Assistant", "texte": "…"}, {"nom": "Outils", "texte": "…"}, {"nom": "Modèle", "texte": "…"}],
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `couches` | 3 à 5, de l'extérieur vers le cœur ; `nom` de 18 caractères, `texte` de 62 |
| `a_retenir` | 150 caractères ; facultatif |

`"accent": "enveloppe"` met l'accent sur la couche extérieure et rend le cœur discret, quand le message valorise ce
qui entoure le cœur. Par défaut (`"coeur"`), c'est le cœur qui est mis en avant.

## barres-annotees

Des barres dans le temps, avec la conclusion écrite sur le graphique : période mise en avant, cible
en pointillés, annotation reliée à une barre (callout). La colonne de constat porte le chiffre-héros.

```json
{"gabarit": "barres-annotees", "titre": "…",
 "contenu": {
  "unite": "j",
  "barres": [{"libelle": "T1 2025", "valeur": 2.0}, {"libelle": "T2", "valeur": 2.1}],
  "periode": {"de": 5, "a": 8, "etiquette": "Depuis la fusion des portefeuilles"},
  "cible": {"valeur": 2, "libelle": "Engagement de service : 2 jours"},
  "annotation": {"barre": 5, "texte": "**+40 % de demandes** en un trimestre"},
  "constat": {"etiquette": "En deux ans", "valeur": "×2,5", "legende": "…", "texte": ["…"]},
  "source": "…"}}
```

| Champ | Capacité |
|---|---|
| `barres` | 4 à 10 ; `libelle` de 9 caractères ; valeurs positives |
| `periode` | `de` et `a` en numéros de barre ; `etiquette` de 40 caractères ; facultatif |
| `cible` | une valeur et son `libelle` de 45 caractères, posé en légende ; facultatif |
| `annotation` | `barre` visée et `texte` de 60 caractères ; facultatif |
| `source` | 120 caractères ; unité, périmètre et origine des données |

`"accent": true` sur une barre la met en avant à la place de la dernière (un pic intermédiaire, par exemple).

**Rendu** : des formes, parce qu'un graphique natif ne dessine ni la ligne de cible ni la zone de période. Avec
`"natif": true` sur la slide, le gabarit produit un graphique PowerPoint modifiable par ses données : `cible` et
`periode` ne sont alors pas dessinées, l'annotation n'est plus reliée à sa barre et tient en 90 caractères.

## cascade

Un total de départ, des écarts positifs ou négatifs, un total d'arrivée (waterfall, bridge). À
choisir pour expliquer d'où vient un écart entre deux chiffres.

```json
{"gabarit": "cascade", "titre": "…",
 "contenu": {
  "unite": "j",
  "etapes": [{"libelle": ["Délai", "en 2024"], "valeur": 2.0, "type": "total"},
             {"libelle": ["Volume", "de demandes"], "valeur": 1.2},
             {"libelle": ["FAQ", "en ligne"], "valeur": -0.2},
             {"libelle": ["Délai", "en 2026"], "valeur": 3.0, "type": "total"}],
  "marque": {"etiquette": "Levier assistant", "etapes": [2]},
  "constat": {…}, "source": "…"}}
```

| Champ | Capacité |
|---|---|
| `etapes` | 4 à 8 ; la première et la dernière portent `"type": "total"` |
| `etapes[].libelle` | couple de deux lignes de 12 caractères, ou un texte court |
| `marque` | une étiquette de 16 caractères posée sous les étapes citées ; facultatif |

La commande vérifie que le total d'arrivée est la somme des étapes, et refuse le plan sinon. Un libellé nomme le poste : il ne répète pas la valeur, déjà écrite au-dessus de la barre.

Dans `barres-annotees`, `cascade` et `pente`, les valeurs s'écrivent avec le nombre de décimales de la plus précise de la série, deux au plus.

`"sens"` dit ce qui est une bonne nouvelle. `"baisse_positive"` (par défaut) : une baisse est en vert, pour un délai ou
un coût. `"hausse_positive"` : une baisse est en ambre, pour un chiffre d'affaires, une marge ou une valeur.

## pente

3 à 6 lignes entre un avant et un après (slope chart). À choisir pour montrer qui progresse et qui
ne suit pas : `"exception": true` trace la ligne en pointillés, `annotation` l'explique.

```json
{"gabarit": "pente", "titre": "…",
 "contenu": {
  "avant": "Avant le pilote", "apres": "Après six semaines", "unite": "j",
  "lignes": [{"nom": "Réclamation", "avant": 7.5, "apres": 6.8, "exception": true, "annotation": "**Peu d'effet :** …"},
             {"nom": "Devis", "avant": 5.0, "apres": 2.5}],
  "constat": {…}, "source": "…"}}
```

| Champ | Capacité |
|---|---|
| `avant`, `apres` | 24 caractères |
| `lignes` | 3 à 6 ; `nom` de 26 caractères ; valeurs positives |
| `lignes[].annotation` | 50 caractères ; deux lignes annotées au plus. La commande pose la bulle là où elle ne touche aucune ligne ; faute de place, elle l'écrit en légende sous le graphique |

L'écart en pourcentage est calculé par la commande.

## matrice-2x2

Des éléments situés sur deux axes, un quadrant prioritaire teinté, une colonne de constat à droite. À choisir pour
une priorisation ou un positionnement : cas d'usage selon valeur et faisabilité, offres selon coût et couverture.

```json
{"gabarit": "matrice-2x2", "titre": "…",
 "contenu": {
  "axe_x": {"libelle": "Facilité de mise en service", "bas": "Complexe", "haut": "Immédiate"},
  "axe_y": {"libelle": "Valeur pour le métier", "bas": "Faible", "haut": "Forte"},
  "quadrants": {"hg": "Vague 2 · à préparer", "hd": "Vague 1 · pilote", "bg": "À écarter", "bd": "Gains secondaires"},
  "prioritaire": "hd",
  "legende": {"prioritaire": "Retenu pour le pilote", "secondaire": "Vague 2", "hors": "Hors périmètre"},
  "points": [
   {"nom": "…", "x": 80, "y": 88, "categorie": "prioritaire"},
   {"nom": "…", "x": 20, "y": 85, "categorie": "secondaire"},
   {"nom": "…", "x": 18, "y": 22, "categorie": "hors"}
  ],
  "constat": {"etiquette": "L'arbitrage", "valeur": "2 sur 6", "legende": "…", "texte": ["…"]}}}
```

| Champ | Capacité |
|---|---|
| `axe_x`, `axe_y` | `libelle` de 30 caractères ; `bas` et `haut` de 12 caractères |
| `quadrants` | les quatre clés `hg`, `hd`, `bg`, `bd` (haut gauche, haut droit, bas gauche, bas droit) ; 24 caractères chacune |
| `prioritaire` | le quadrant teinté ; `hd` par défaut |
| `points` | 3 à 10 ; `nom` de 28 caractères, sur une ligne ; `x` et `y` de 0 à 100 |
| `points[].categorie` | `prioritaire` (disque plein), `secondaire` (anneau) ou `hors` (gris) |
| `legende` | facultatif : libellé de chaque catégorie employée |
| `constat` | facultatif ; mêmes champs que la colonne de constat des graphiques |

Le nom s'écrit à droite de son point. Deux points proches se chevauchent, et le contrôle de livraison le refuse
(`chevauchement`) : écarter les coordonnées d'une dizaine de points, ou raccourcir les noms. Les coordonnées viennent
d'une évaluation : dire à l'utilisateur sur quoi elle repose, comme pour une note.

## radar

Un profil sur plusieurs axes, en graphique PowerPoint natif (modifiable par ses données), avec une colonne de
constat à droite. À choisir pour un diagnostic de maturité ou une comparaison entre un état actuel et une cible.
Ce gabarit n'a pas de rendu en formes : `"natif": false` est refusé.

```json
{"gabarit": "radar", "titre": "…",
 "contenu": {
  "axes": ["Données", "Outils", "Processus", "Compétences", "Gouvernance"],
  "max": 5, "pas": 1,
  "series": [
   {"nom": "Avant le pilote", "valeurs": [2.5, 3.0, 2.0, 1.5, 1.0]},
   {"nom": "Cible à six mois", "valeurs": [3.5, 4.0, 3.5, 3.0, 2.0]}
  ],
  "constat": {"etiquette": "Gain moyen visé", "valeur": "+1,2 pt", "legende": "…", "texte": ["…", "…"]},
  "source": "Grille de maturité sur 5 niveaux."}}
```

| Champ | Capacité |
|---|---|
| `axes` | 3 à 8 ; 36 caractères chacun |
| `max`, `pas` | borne haute de l'échelle (5 par défaut) et pas de la graduation |
| `series` | 1 à 4 ; `nom` de 30 caractères ; autant de `valeurs` que d'axes, entre 0 et `max` |
| `constat` | facultatif ; `texte` de 2 paragraphes au plus |
| `source` | 110 caractères ; facultatif |

Toutes les valeurs viennent de la matière de l'utilisateur : ne pas compléter un axe sans donnée.

## cartes-numerotees

4 à 6 cartes de même poids, chacune avec un numéro en pastille, un titre et une phrase. À choisir pour des engagements,
des principes ou des conditions de réussite : des éléments que l'on énumère sans les hiérarchiser. Chaque carte est un
groupe PowerPoint.

```json
{"gabarit": "cartes-numerotees", "titre": "…",
 "contenu": {
  "cartes": [
   {"titre": "Neutralité technologique", "texte": "Aucun partenariat éditeur mis en avant ; des solutions du marché présentées en atelier."},
   {"titre": "…", "texte": "…", "accent": true}
  ],
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `cartes` | 4 à 6 (4 : deux colonnes ; 5 ou 6 : trois colonnes) |
| `cartes[].titre` | 45 caractères, deux lignes au plus ; obligatoire |
| `cartes[].texte` | 110 caractères (80 à 5 ou 6 cartes avec `a_retenir`) ; obligatoire ; `**gras**` admis |
| `cartes[].etiquette` | 20 caractères ; facultatif, au-dessus du titre |
| `cartes[].accent` | `true` sur une carte au plus : elle passe sur fond de la couleur principale |
| `a_retenir` | 130 caractères ; facultatif (il réduit la hauteur des cartes) |

L'ordre des cartes est celui du plan : le numéro n'exprime pas une priorité. Pour une démarche en étapes, préférer
`etape-active` ; pour des options à comparer, `options-cartes`.

## tableau-donnees

Un tableau de données à la charte, en tableau PowerPoint natif : en-tête souligné, filets horizontaux, première colonne en
gras, lignes réparties sur la hauteur de la zone. À choisir pour des données en lignes et colonnes que l'utilisateur
complétera (touche Tab pour ajouter une ligne). Ce gabarit n'a pas de rendu en formes.

```json
{"gabarit": "tableau-donnees", "titre": "…",
 "contenu": {
  "colonnes": [{"nom": "Chantier", "largeur": 2.5}, {"nom": "Responsable"}, {"nom": "Échéance"},
               {"nom": "Charge", "alignement": "droite", "fort": true}],
  "lignes": [
   {"cellules": ["Cadrage des cas d'usage", "Direction métier", "Mars 2027", "12 j"], "accent": true},
   ["Mise en place du socle", "Direction des systèmes d'information", "Juin 2027", "30 j"]
  ],
  "legende_accent": "Chantiers déjà lancés",
  "source": "…", "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `colonnes` | 2 à 6 (4 au plus avec `constat`) ; un nom, ou `{"nom", "largeur", "alignement", "fort"}` |
| `colonnes[].largeur` | poids relatif, de 0,5 à 5 (1 par défaut ; sans aucune largeur, la première colonne vaut 1,6) |
| `colonnes[].alignement` | `gauche` (défaut), `centre`, `droite` (pour des nombres) |
| `colonnes[].fort` | `true` : la colonne est en gras, dans la couleur principale (la donnée que l'on vient lire) |
| `lignes` | 3 à 8 ; une liste de cellules, ou `{"cellules": […], "accent": true}` |
| cellule | un texte ou un nombre, non vide (« – » pour une case sans objet) ; `**gras**` admis |
| `accent` | la moitié des lignes au plus ; demande `legende_accent` (60 caractères), qui dit ce que le surlignage signifie |
| `source` | 110 caractères ; facultatif |
| `a_retenir` | 130 caractères ; facultatif |
| `constat` | facultatif ; colonne de constat à droite, mêmes champs que pour les graphiques |

Le corps du texte s'adapte : de 14 points pour un tableau court à 10 points pour huit lignes chargées. Un tableau de trois
ou quatre lignes reste donc lisible de loin, sans rien régler.

La capacité est estimée, sans navigateur : la commande refuse un tableau trop haut en nommant la cellule à raccourcir.
Au-delà de 8 lignes ou de 6 colonnes, employer la clé `tableau` du plan.



## vis-a-vis

Trois à cinq lignes qui se répondent : à gauche un enjeu, un risque ou une pratique courante, à droite la réponse
apportée. À choisir pour « notre compréhension de vos enjeux », un tableau des risques et de leurs parades, ou
« ce qui se fait d'habitude, ce que nous faisons ». Pour deux états d'un même système, préférer `avant-apres`.

```json
{"gabarit": "vis-a-vis", "titre": "…",
 "contenu": {
  "gauche": "Vos enjeux", "droite": "Notre réponse",
  "criteres": ["Probabilité", "Impact"],
  "lignes": [
   {"titre": "…", "texte": "…", "jauges": [3, 2], "reponse": "…", "detail": "…"},
   {"titre": "…", "texte": "…", "jauges": [1, 3], "reponse": "…", "detail": "…", "renvoi": "Page 9"}
  ],
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `gauche`, `droite` | l'intitulé de chaque colonne, 30 caractères ; obligatoires |
| `lignes` | 3 à 5. Le texte est plus grand à 3 lignes sans jauges, et à 4 lignes sans jauges quand chaque texte tient sur une ligne (`titre` 42 caractères, `texte` 55, `reponse` 46, `detail` 60 ; avec un `renvoi`, `reponse` 38 et `detail` 50) |
| `lignes[].titre`, `texte` | obligatoires. À 5 lignes : 34 et 55 caractères (une ligne chacun). À 4 lignes : 45 et 75. À 3 lignes : 55 et 110 |
| `lignes[].reponse` | obligatoire. 40 caractères à 5 lignes, 50 à 4 lignes, 60 à 3 lignes |
| `lignes[].detail` | facultatif. 60 caractères à 5 lignes, 80 à 4 lignes, 120 à 3 lignes ; `**gras**` admis |
| `lignes[].renvoi` | facultatif : une pastille de 12 caractères au plus (« Page 9 », « Annexe 2 ») |
| `criteres` et `lignes[].jauges` | facultatifs : 1 ou 2 critères, et pour chaque ligne une note entière de 0 à 3 par critère. Les jauges prennent de la largeur à gauche : `titre` 34 et `texte` 55 caractères à 3 ou 4 lignes, 30 et 45 à 5 lignes |
| `a_retenir` | 130 caractères ; facultatif |

Une note de jauge est une affirmation : ne la poser que si la matière la donne ou si l'utilisateur la confirme.

## gouvernance

La gouvernance d'une mission : trois instances en pyramide, de celle qui décide à celle qui produit, avec pour
chacune ce qu'elle décide et qui y siège des deux côtés. Les rituels (points courts, canal d'échange) se posent dessous.

```json
{"gabarit": "gouvernance", "titre": "…",
 "contenu": {
  "cote_client": "Côté client",
  "instances": [
   {"nom": "Comité de pilotage", "frequence": "Mensuel, 1 h", "role": "…", "client": "…", "equipe": "…"},
   {"nom": "Comité projet", "frequence": "Hebdomadaire, 45 min", "role": "…", "client": "…", "equipe": "…"},
   {"nom": "Équipe projet", "frequence": "Quotidien", "role": "…", "client": "…", "equipe": "…"}
  ],
  "rituels": [{"nom": "Point d'avancement", "texte": "…"}]}}
```

| Champ | Capacité |
|---|---|
| `instances` | exactement 3, de la plus haute à la plus opérationnelle. Deux ou quatre niveaux : `tableau-donnees` |
| `instances[].nom`, `frequence` | 34 caractères chacun ; obligatoires |
| `instances[].role` | ce que l'instance décide : 140 caractères ; obligatoire |
| `instances[].client`, `equipe` | les participants, par fonction : 90 caractères chacun ; obligatoires |
| `cote_client` | facultatif : l'intitulé de la colonne du client (« Côté Région », 22 caractères) |
| `rituels` | facultatif, 3 au plus : `nom` (24 caractères) et `texte` (110 caractères). Les cartes se partagent la largeur |

Les participants viennent de la matière. Si elle ne nomme pas qui siège, écrire les fonctions attendues et le dire à l'utilisateur.

## perimetre

Le périmètre d'une mission en trois colonnes : ce qui est inclus, ce qui est attendu du client, ce qui n'en fait pas
partie. À choisir dans une note de cadrage, pour que chacun lise sans ambiguïté ce qui est couvert.

```json
{"gabarit": "perimetre", "titre": "…",
 "contenu": {
  "inclus": {"note": "13 semaines, 73 jours", "points": ["…", "…"]},
  "prerequis": {"note": "Au lancement", "points": ["…", "…"]},
  "hors": {"points": ["…", "…"]},
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `inclus`, `prerequis`, `hors` | les trois colonnes, obligatoires. La première est la plus large |
| `points` | 2 à 6 par colonne ; `**gras**` admis. 5 points de 70 caractères dans `inclus`, 5 de 55 dans les deux autres. Une colonne de 6 points interdit `a_retenir`. Le texte est plus grand quand chaque point tient en 50 caractères et qu'aucune colonne n'a plus de 4 points (5 sans `a_retenir`) ; sinon les colonnes prennent la hauteur de leur contenu |
| `titre` | facultatif : remplace l'intitulé de la colonne (« Inclus et dimensionné », « Prérequis côté client », « Hors périmètre »), 26 caractères |
| `note` | facultatif : une précision sous l'intitulé, 30 caractères |
| `a_retenir` | 130 caractères ; facultatif |

Une ligne de « hors périmètre » est un engagement en creux : ne l'écrire que si la matière la donne.

## sprints

Un plan de sprints : 3 à 6 sprints en colonnes, avec pour chacun son objectif, ce qui est livré, la démonstration
de fin de sprint et la charge demandée au client. À choisir pour une réalisation en mode agile (pilote, MVP,
produit), quand le client doit lire ce qu'il verra et ce qu'il devra fournir à chaque itération. Pour des phases
sur un calendrier, préférer `planning`.

```json
{"gabarit": "sprints", "titre": "…",
 "contenu": {
  "sprints": [
   {"nom": "Sprint 1", "periode": "S1-S2", "objectif": "…", "livrons": ["…", "…"], "demo": "…",
    "contribution": [{"equipe": "Métier", "jours": 3}, {"equipe": "DSI", "jours": 1}]},
   {"nom": "Sprint 2", "periode": "S3-S4", "objectif": "…", "livrons": ["…", "…"], "demo": "…",
    "contribution": [{"equipe": "Métier", "jours": 2}]}
  ],
  "a_retenir": "…"}}
```

| Champ | Capacité |
|---|---|
| `sprints` | 3 à 6 |
| `sprints[].nom`, `periode` | 14 et 12 caractères ; `periode` facultatif |
| `sprints[].objectif` | obligatoire. 60 caractères à 3 sprints, 50 à 4, 40 à 5, 30 à 6 |
| `sprints[].livrons` | 1 à 4 points (3 à 6 sprints). 80 caractères par point à 3 sprints, 60 à 4, 45 à 5, 36 à 6 |
| `sprints[].demo` | facultatif : ce qui est montré en fin de sprint. 90 caractères à 3 sprints, 70 à 4, 55 à 5, 45 à 6 |
| `sprints[].contribution` | facultatif, 3 équipes au plus par sprint : `equipe` (14 caractères) et `jours` (un nombre). La commande calcule le total et l'affiche. Sans aucune contribution, le bandeau n'est pas posé |
| `contribution_titre` | facultatif : remplace « Votre contribution », 40 caractères |
| `a_retenir` | 130 caractères ; facultatif. À 5 sprints avec la bande, 3 points par sprint |

La commande choisit entre trois tailles de texte selon la longueur des contenus : plus les textes sont courts, plus
la slide est lisible de loin. Les jours demandés au client sont un engagement : ne les écrire que si la matière les
donne. Si `a_retenir` cite un nombre de jours de contribution, il doit être égal au total calculé, sinon le plan est refusé.

## Objets natifs et groupes

Le fichier produit se retouche dans PowerPoint. Trois choses à savoir, et à dire à l'utilisateur quand il le demande :

- **Groupes** : chaque carte, tuile, colonne ou ligne de légende est un groupe. La déplacer déplace son fond et ses textes.
- **Tableaux natifs** : `matrice-statuts` et `tableau-donnees` produisent de vrais tableaux PowerPoint. La touche Tab dans
  la dernière cellule ajoute une ligne ; dans `matrice-statuts`, le statut est un caractère de texte, à copier d'une autre cellule.
- **Graphiques natifs** : `barres-classees` et `radar` produisent des graphiques modifiables par leurs données
  (clic droit, « Modifier les données »).

La clé `"natif"`, à côté de `contenu`, change ce choix pour une slide :

| Gabarit | Sans la clé | Avec `"natif": false` | Avec `"natif": true` |
|---|---|---|---|
| `matrice-statuts` | Tableau natif | Formes dessinées, statuts en pictogrammes : rendu plus fin, retouche plus longue | |
| `barres-classees` | Graphique natif | Barres dessinées | |
| `radar` | Graphique natif | Refusé : pas de rendu en formes | |
| `tableau-donnees` | Tableau natif | Refusé : pas de rendu en formes | |
| `barres-annotees` | Barres dessinées, avec ligne de cible, zone de période et annotation reliée à sa barre | | Graphique natif : la cible et la période ne sont pas dessinées, l'annotation n'est plus reliée (un `AVIS` le rappelle) |

Ne poser `"natif"` que si l'utilisateur le demande : dire « le rendu le plus soigné » appelle `false`, dire
« je veux modifier les chiffres dans PowerPoint » appelle `true`. `bandeau` ne se combine pas avec un rendu natif.

## Comparer deux rendus

Quand l'utilisateur veut choisir sur pièces (« montre-moi les deux versions », « compare »), et
seulement alors :

1. Limiter la comparaison à 3 slides au plus, celles qu'il désigne.
2. Écrire chacune deux fois dans le plan, à la suite, avec le même `titre` : une version avec un
   gabarit, l'autre avec un autre gabarit ou une autre forme (tableau, recette, schéma).
3. Poser `"tampon": "Version A"` et `"tampon": "Version B"` sur les slides à gabarit. Sur une slide
   hors gabarit, ajouter « (version B) » à la fin du `sur_titre`.
4. Livrer, puis dire à l'utilisateur de supprimer dans PowerPoint la version qu'il ne garde pas.

Ne jamais construire tout un support en double.

## Limites connues

- Vingt-sept gabarits ; chacun occupe toute la zone de contenu d'une slide à titre.
- `barres-annotees`, `cascade`, `pente` et `repartition` sont faits de formes : ce ne sont pas des graphiques
  PowerPoint liés à des données. Pour changer un chiffre, modifier le plan et reconstruire.
- Les tableaux et les graphiques natifs sont posés à des cotes fixes, sans mise en page par le navigateur : leur
  capacité est estimée. Regarder ces slides sur la planche avant de livrer.
- Les statuts du tableau natif sont des caractères d'une police de symboles : leur dessin peut varier d'un poste à l'autre.
- Les schémas d'architecture sont dessinés par le moteur, sans passer par le navigateur.
- Un texte seul sur un fond (étiquette, pastille, bandeau) est écrit dans la forme elle-même.
- Les icônes de statut, les icônes de format de livrable et les courbes décoratives sont des images, pas des formes.
- La mise en page est calculée avec une police de mesure plus large que la police de la charte : le texte tient
  toujours, il peut paraître un peu plus aéré que nécessaire.
- Le contrôle d'emphase vérifie qu'il y en a, pas qu'elle porte sur les bons passages.

## Ajouter ou modifier un gabarit

Un gabarit tient en trois endroits :

1. dans `scripts/gabarits.py`, une fonction qui contrôle le contenu (`champ`, `liste`, `exiger`) et renvoie le HTML de la zone ;
2. son inscription dans le dictionnaire `GABARITS` ;
3. ses règles dans `assets/gabarits-css.txt`.

Règles à tenir pour que la conversion en PowerPoint reste fidèle :

- N'employer que ce que `scripts/dom2pptx.py` sait déposer (liste en tête du fichier) : fonds unis
  ou dégradés linéaires, coins arrondis, disques, polygones `clip-path`, bordures, ombre (`box-shadow`),
  textes, listes `ul > li::before`, `<img>`, `<svg>` (déposé en image) et `<svg data-natif>` (rejoué en
  formes : `rect`, `circle`, `polygon`, `path` en M et L seulement, sans texte).
- Préfixer les classes CSS d'un nouveau gabarit : les noms courts (`v`, `l`, `bas`, `reco`) sont déjà pris.
- Centrer un texte court avec `display:flex`, `align-items:center` et `text-align:center`, jamais avec une
  hauteur de ligne égale à la hauteur du cadre.
- Mettre en page avec `display: grid` ou `flex` et des hauteurs réparties (`1fr`) : le gabarit doit
  rester équilibré quel que soit le nombre d'éléments admis.
- Un texte et ses balises `<b>` vivent dans un élément bloc, jamais directement dans un conteneur `flex`.
- Poser `data-champ="…"` sur chaque bloc alimenté par le plan : le contrôle de capacité s'en sert
  pour nommer le champ trop long.
- Marquer `data-deco` tout élément décoratif qui dépasse volontairement de son cadre.
- Poser `data-groupe="nom"` sur chaque bloc que l'utilisateur déplacera d'un seul geste (une carte, une tuile, une
  ligne de légende) : ses formes et ses textes sont réunis en un groupe PowerPoint.
- Un élément qui porte à la fois un fond et un texte seul devient une forme contenant son texte. `data-nowrap`
  interdit le retour à la ligne (badge), `data-centrev` centre le texte en hauteur.
- Tailles de texte : 14,5 px au moins pour le texte courant (11 pt dans PowerPoint), 12,5 px pour une légende.
- Ne pas changer la police de mesure ni ses coefficients sans refaire une mesure dans PowerPoint.

Un rendu natif (tableau ou graphique PowerPoint) s'écrit dans `scripts/natifs.py`, s'inscrit dans `NATIFS`, et
dans `PAR_DEFAUT` s'il ne fait rien perdre au rendu en formes. Il est posé à des cotes fixes, sans navigateur :
lui écrire un contrôle de capacité, comme `capacite_matrice_statuts`.

Puis : ajouter le gabarit à `exemples/plan-temoin.json`, construire, regarder la planche, ouvrir le
fichier dans PowerPoint, et documenter le gabarit ici.

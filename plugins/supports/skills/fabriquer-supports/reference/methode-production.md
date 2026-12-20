# Production : sources, contrôles, hygiène

Sommaire : Sources · Ce qui ne s'invente jamais · Les affirmations réglementaires se vérifient une à une · Données fictives · Production commandée · Contrôles avant livraison · Pièges de manipulation vérifiés · Le contrôle qui saute en premier · Ce qu'on livre · Accessibilité : ce qui se mesure · Passe anti-slop : ce que le linter signale, et ce qu'il laisse passer

## Sources

Une ligne en pied de chaque slide de contenu, avec des **hyperliens cliquables** vers la
source exacte, pas seulement son nom. Le libellé du lien nomme la ressource ; l'URL vit
dans le lien.

Les schémas portent leur ligne de source comme les autres slides, avec la même formulation.
Harmoniser le pluriel : un support où alternent « Source : » et « Sources : » se voit.

Une slide finale liste **ce qui reste à vérifier, à une date donnée**. Sur un sujet qui
bouge, un support sans cette slide périme sans prévenir. Y faire figurer les statuts bêta,
les valeurs par défaut incertaines et les tarifs volatils.

Dater le support. Sur les sujets mouvants, considérer comme faux tout contenu de plus de
deux mois jusqu'à revérification.

## Ce qui ne s'invente jamais

Un chiffre sans source. Une coordonnée de contact. Un numéro de version de produit — c'est
le détail qui sera faux le jour de la présentation et qui décrédibilise le reste. Les
contacts se demandent à l'utilisateur ; sans réponse, laisser les placeholders du template
en place plutôt que d'inventer.

Une **citation** est un texte exact, entre guillemets, avec sa source et sa date. Une
idée reformulée ne se met pas entre guillemets : elle s'attribue (« selon l'ANSSI, … »).
Deux supports de test ont livré des citations recomposées.

## Les affirmations réglementaires se vérifient une à une

Une qualification (SecNumCloud, HDS, ISO 27001), une localisation d'hébergement, un
périmètre de résidence des données, une disponibilité de modèle chez un hébergeur :
chacune se vérifie **au catalogue officiel, offre par offre**, jamais fournisseur par
fournisseur, avec la date. Deux rapports de test ont relevé des affirmations fausses
ou périmées passées à la relecture parce qu'elles étaient plausibles. Règles :

- un label ne se colle jamais à un fournisseur (« Mistral, SecNumCloud ») : il se
  rattache à une offre nommée et datée ;
- sur un sujet de veille, faire une **passe 0 de sourçage** avant d'écrire la storyline :
  un lien vérifié par affirmation, ou l'affirmation sort du support ;
- ce qui n'a pas pu être vérifié va dans la slide « à vérifier », pas dans le corps.

## Données fictives

Un support de démonstration, de test ou d'avant-vente porte des données inventées :
`"donnees_fictives": true` dans le plan `{{NOM}}` marque chaque slide de contenu
et la couverture. Sans ce marquage, un chiffre fictif devient un chiffre faux.

## Production commandée

Quand l'utilisateur demande la production directe (« génère », « produis-moi »), le cadrage
tient en une ligne et la storyline est présentée **avec** le premier squelette, pas avant.
Les questions de cadrage se posent quand le besoin est ouvert, pas quand la commande est
précise. La couverture se propose par deux images nommées, avec leur sujet, en une
question à choix.

## Contrôles avant livraison

Dans cet ordre, parce que chacun rattrape ce que le précédent laisse passer.

1. **Intégrité du paquet.** Un fichier issu d'un template manipulé peut s'ouvrir dans
   LibreOffice et déclencher une demande de réparation dans PowerPoint. Le validateur du
   skill de template est obligatoire.
2. **Linter anti-slop**, profil adapté au mode. Ses remontées sont une invitation à
   regarder, pas un verdict : voir « Passe anti-slop » plus bas.
3. **Contraste**, calculé.
4. **Rendu image slide par slide.** Conversion en PDF puis en images, inspection des
   débordements, chevauchements et textes coupés. C'est le contrôle qui attrape le plus.
   **Seul le rendu PPTX fait foi** : l'aperçu SVG d'un schéma ne montre ni l'interligne,
   ni les puces, ni les retours à la ligne réels. Regarder la planche
   (`verifier.py --rendu --planche`), puis les slides une à une.
5. **Hygiène du fichier.** Propriétés du document renseignées, noms de fichiers images
   explicites, aucune trace de génération.

## Pièges de manipulation vérifiés

Sur un pattern cloné d'un template, **le placeholder de titre n'a pas toujours d'index**.
Un script qui cherche l'index 0 ne le trouve pas : la slide perd son image et sa ligne de
sources sans que rien ne le signale. Chercher l'index 0, puis se rabattre sur le type de
placeholder.

Un placeholder d'image déjà rempli refuse une nouvelle insertion. Repointer la relation
d'image plutôt que d'insérer.

Les slides masquées disparaissent d'un export PDF ordinaire. `validate_rendu` de
`{{NOM}}` rend une copie démasquée et nomme chaque PNG par sa position dans le
deck (`slide-07-masquee.png`) : la numérotation du rendu est celle du fichier.

## Le contrôle qui saute en premier

Sous contrainte de budget d'outils, ce sont le contraste et le rendu image qui sautent,
et ce sont eux qui attrapent le plus de défauts : libellés qui se chevauchent sur une
frise, lignes de source illisibles en projection, texte coupé au bord d'une forme.

S'ils n'ont pas été passés, le dire. Un support livré sans QA visuelle n'est pas un
support fini, c'est un brouillon présentable.

## Ce qu'on livre

Le fichier, et la liste de ce qui reste ouvert : décisions en attente, points à vérifier,
limites connues. Un livrable annoncé comme fini alors qu'il porte trois incertitudes coûte
plus cher qu'un livrable annoncé comme tel.

## Accessibilité : ce qui se mesure

### Le contraste se mesure

Ratio de 4,5 pour 1 minimum sur le texte courant, 3 pour 1 sur le texte de grande taille.
Se fier à l'œil ne marche pas : un gris à 3,3 paraît lisible sur un écran de travail et
disparaît en projection.

Calculer les ratios de toutes les paires de la palette du support avant livraison, et
corriger dans le générateur, pas à la main. Les fautes typiques : les lignes de source en
petit gris clair, et les libellés secondaires volontairement atténués.

### L'information ne repose jamais sur la couleur seule

Toute opposition portée par la couleur doit l'être aussi par un pictogramme, un libellé ou
une position. La couleur est un second signal, jamais le premier.

### Textes alternatifs

Sur les images, une description de ce que l'image montre. Sur un schéma composé de dizaines
de formes, la description d'ensemble se pose sur le titre de la slide : les formes portent
leur propre texte, donc un lecteur d'écran les restitue déjà.

Limite à connaître et à signaler : l'ordre de lecture suit l'ordre de création des formes,
pas l'ordre logique du schéma. Le corriger demande de réordonner forme par forme. Le dire
plutôt que de laisser croire que c'est fait.

### Taille minimale

Respecter le plancher de la charte. Un schéma dense descend vite sous les 10 points : c'est
acceptable pour des libellés de diagramme, jamais pour du texte de lecture. Si le plancher
est franchi, réduire le contenu plutôt que la taille.

## Passe anti-slop : ce que le linter signale, et ce qu'il laisse passer

`scripts/lint_slides.py` lit un `.pptx` et regroupe ses remontées par type. Il ne bloque
jamais la livraison : une remontée invite à regarder. Un tiret cadratin dans une
citation, un sigle voulu peuvent être légitimes. Corriger dans le générateur, pas à la
main.

```bash
python scripts/lint_slides.py support.pptx --profile branded   # ou blank
```

Calibrages à ne pas rouvrir. Ils viennent de faux positifs constatés sur des supports
dont le sujet est l'IA, et d'un relevé sur les slides de référence du cabinet.

- **Noms de produits.** Un support sur l'IA générative nomme Claude, Copilot et ChatGPT
  à chaque slide : c'est son sujet, pas une trace. Sur une slide, seule une formule
  d'attribution est signalée (« generated by X », « créé avec X », « slides by X »). Dans
  les propriétés du document, tout nom d'outil reste une trace à retirer.
- **« AGENDA » et « CONCLUSION ».** Titres imposés par la charte : ignorés avec
  `--profile branded`, signalés avec `--profile blank`, où ils sont un choix.
- **Titres-étiquettes.** « Contexte », « Enjeux », « Recommandations », « Prochaines
  étapes », « Synthèse », « Objectifs », « Méthodologie », « Résultats »… sont signalés
  sur le titre de la slide, pas en intertitre de carte.
- **Flèches et coches.** Une flèche qui relie deux étapes, une coche dans un tableau
  comparatif sont de la typographie, pas des emoji : elles ne sont pas signalées.
- **Emoji.** En mode charté, un emoji de repérage dans le corps n'est pas signalé ; dans
  un titre il l'est. En mode libre, tout emoji est signalé.
- **Tirets cadratins.** Toujours signalés, et à retirer, même si des slides de référence
  en portent.

Sur un support {{ORGANISATION}}, trois points sont déjà outillés par `{{NOM}}` et ne
se refont pas à la main : les sources en hyperliens (clé `sources`), les graphiques en
formes natives, et le contraste WCAG de sa porte de livraison, que ce linter ne couvre
pas.

Ne pas citer les statistiques des éditeurs de générateurs de slides (« 71 % des
spectateurs reconnaissent un deck IA en trois slides ») : elles sont invérifiables. Les
détecteurs automatiques n'ont pas d'importance non plus. C'est l'audience qui juge, et ce
qui la convainc, ce sont des choix délibérés et un point de vue réel.


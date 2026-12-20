# Narration : storyline, titres, structure

Sommaire : La storyline s'écrit avant les slides · Le titre porte la conclusion · La variété se contrôle · Une idée par slide · La densité varie · Exec summary et annexe · Structurer par le parcours, sortir le détail en annexe · Le fond détaillé va dans des slides masquées · Les prérequis affichés filtrent le public · Ton

## La storyline s'écrit avant les slides

Une phrase par slide, dans l'ordre, avant toute génération. Relues bout à bout, elles
forment un argument. C'est le seul contrôle qui attrape le défaut principal des supports
générés : bons slide par slide, incohérents d'une slide à l'autre.

À la fin, relire **les titres seuls**. C'est ce que l'audience enchaîne réellement.

Toute phrase qui n'avance pas l'argument désigne une slide à couper ou à déplacer. Pour
chaque slide, nommer ce qu'elle ajoute que la précédente n'avait pas : une preuve, une
conséquence, un contre-argument, une décision. Si on ne sait pas le nommer, on fusionne.

La structure découle de l'argument, pas d'un squelette par défaut (contexte, analyse,
recommandations, prochaines étapes). Si tout le propos est une recommandation, l'annoncer
d'emblée et faire du reste son appui.

## Le titre porte la conclusion

« Le coût culmine en 2029 » et non « Trajectoire des coûts ». « Un tenant Copilot appelle
déjà Claude hors d'Europe » et non « Analyse de la localisation ».

Deux formules à éviter. La formule libellé-deux-points-clause, qui donne un air
d'étiquette administrative. Et l'en-tête générique (« Contexte », « Enjeux », « Ce qu'il
faut retenir »), qui ne dit rien : un titre de chapitre porte un message comme un titre
de slide.

Le linter signale le titre-étiquette (« Contexte », « Enjeux », « Recommandations »,
« Prochaines étapes »…, sur le titre de la slide seulement) et la formule
libellé-deux-points quand une virgule balance sa seconde moitié ; la formule courte sans
virgule reste à l'œil du relecteur.

Phraser comme une personne parle, pas comme un rapport se rédige.

Un titre se lit hors contexte : il nomme le sujet en entier plutôt que de compter sur la
slide précédente. « Le pilote couvre deux agences ; pour ouvrir les dix autres le 1er octobre, il faut former 100 conseillers » porte mieux que « Deux agences sont couvertes : l'ouverture du 1er octobre demande 100 conseillers formés ». Deux lignes sont
acceptables quand c'est le prix de l'autonomie.

Quand la slide demande une action au lecteur, le titre s'adresse à lui — « Suivez ces
questions pour trouver votre certification », « Besoin de pratiquer Claude ? Direction
DataCamp » — plutôt que de décrire le contenu à la troisième personne.

## La variété se contrôle

Pas plus de deux slides consécutives sur la même recette, et aucune recette au-delà
d'un quart du support : trois `grille_cartes` de suite se lisent comme un générateur.
Alterner cartes, chiffres, opposition, matrice, citation, schéma libre. Le seuil de
découpage se juge **par schéma**, pas par slide : deux schémas denses valent mieux
qu'une slide qui essaie de tout dire, et une slide peut en porter deux courts.

## Une idée par slide

Une slide qui défend un point précis résiste au remplissage. Six tuiles de KPI ne sont
pas une slide, c'est une capture d'écran. Si une slide n'a pas de point unique, la scinder
ou la couper.

Sur chaque slide, décider ce qui doit être lu en premier et le rendre visiblement premier,
par la taille, la position ou l'isolement. C'est une décision de composition, pas de
style : elle vaut aussi à l'intérieur d'une charte imposée.

## La densité varie

Cible mesurable, calibrée sur dix-neuf slides de contenu de référence du cabinet :
une slide de contenu dense porte 30 à 60 formes et 800 à 1 800 caractères ; une slide
d'impact en porte moins de 15 et moins de 400. Un support de lecture (proposition,
restitution) tient un tiers à une moitié de slides denses ; un support de projection
(formation, COMEX) au plus un quart, le reste étant des slides d'impact. La clé
`destination` du plan `{{NOM}}` porte ce choix.

Un deck humain est inégal : trois mots ici, un tableau là, une citation pleine page, puis
une annexe dense. Un générateur normalise tout autour d'une médiane confortable, et cette
médiane se reconnaît. Donner du poids aux deux ou trois slides qui portent l'argument,
laisser une slide de transition presque vide. Le blanc se lit comme de la confiance.

## Exec summary et annexe

Le support porte deux usages. Un à trois slides extractibles pour la présentation
stratégique, autonomes, formulés pour être copiés ailleurs. Puis le détail, pour répondre
aux questions et pour les pitchs dédiés.

Conséquence de rédaction : l'exec summary ne dit pas « votre tenant » mais « un tenant »,
sauf si le support est nommément destiné à un client. Ce qui est spécifique à une mission
se remplace au moment de l'extraction.

## Structurer par le parcours, sortir le détail en annexe

Les chapitres suivent les étapes du destinataire — comprendre l'enjeu, suivre le
dispositif, s'entraîner, régler l'administratif — et non les objets traités. Tout ce qui
se décline par item (une certification, une offre, une filiale) part dans un chapitre
d'annexes, avec un séparateur par item.

Viser une trentaine de slides visibles au maximum, annexes comprises, et vérifier qu'une
notion n'apparaît qu'à un seul endroit : un seuil, une règle, un prix répétés dans trois
chapitres signalent que la structure suit les objets et non le parcours.

## Le fond détaillé va dans des slides masquées

Pas dans les notes du présentateur. Une slide masquée se met en forme comme du contenu :
rubriques titrées, amorce en gras qui nomme le sujet, suite qui explique, couleur
sémantique pour distinguer un piège d'une garantie. On balaie les amorces, on ne lit que
ce qui intéresse.

Elles se placent juste après la slide qu'elles servent, portent la mention « slide
masquée » en sur-titre pour rester identifiables si on les extrait, et leurs propres
sources.

Neuf à douze slides masquées sur une trentaine de slides visibles est un bon ratio.
Au-delà, le fichier devient pénible à manipuler et un document séparé sert mieux.

## Les prérequis affichés filtrent le public

Quand le support sert à recruter des participants ou des candidats, l'expérience
« recommandée » par un éditeur devient un filtre : reprise telle quelle, elle dissuade
ceux qu'on cherche à embarquer. Annoncer le plancher, pas la fourchette haute, et laisser
la recommandation complète en annexe ou en source.

## Ton

Les slides de recommandation sont directes : ce qu'on ferait et pourquoi, dans les mots
qu'on emploierait à l'oral. Une phrase franche au milieu d'un support est un signal humain
fort. Le registre poliment neutre du début à la fin est un tell.

# Lire la sortie de la commande de construction

Tous les messages de `scripts/atelier.py construire` et ce qu'ils demandent. `SKILL.md` en reprend les principaux.

| Message | Que faire |
|---|---|
| `NAVIGATEUR INDISPONIBLE` | Les gabarits ne peuvent pas être mis en page ici : le dire, proposer le support sans gabarit (« Autres besoins ») |
| `PLAN REFUSÉ` | Un contenu manque ou est mal formé : corriger le plan selon le message |
| `CAPACITÉ DÉPASSÉE` | Raccourcir le champ nommé ; les aperçus sont dans `support_atelier/` |
| `TEXTE DE REMPLISSAGE` | Une slide décrit ce qui lui manque : demander la matière, ou retirer l'élément |
| `NOTE - … sans objet` | Rien à faire : l'avertissement « slide maigre » cité ne s'applique pas à un pattern dense |
| `AVIS - … trop synthétique` | Détailler si l'utilisateur a fourni la matière ; sinon le lui dire |
| `ÉCHEC : le moteur n'a pas construit le deck` | Erreur de plan hors gabarit : suivre le message du moteur |
| `LIVRAISON BLOQUÉE` | Un contrôle de livraison échoue : corriger, reconstruire |
| `Les 9 contrôles passent : le fichier peut être livré.` | Verdict de réussite. Des lignes `AVIS` ou `WARN` peuvent l'accompagner : elles se recopient dans la réponse, elles ne se corrigent pas en boucle |
| `skill : … \| version … \| N fichiers` | Première ligne de la commande : la version qui s'exécute. Le fichier produit, lui, ne porte aucune trace du skill |
| `AVIS - logo …` | Logo absent ou à diffusion restreinte : le dire à l'utilisateur |
| `dispositif : rôle « … » de N caractères` | Écrire le rôle seul, 34 caractères au plus, sans le nom de la personne |
| `ERREUR DU MOTEUR : …` | La cause tient sur cette ligne, suivie d'un conseil quand elle est connue. Corriger le plan en conséquence ; la trace Python est dans le fichier indiqué |
| `GABARIT RÉPÉTÉ` | Reprendre les slides concernées avec « Quelle forme pour quel contenu » ; ne pas contourner par `formes_assumees` |
| `chapitre « … » : aucun CV` ou `aucune référence` | Écrire ces slides en pattern 10 ou 3 ; si la matière manque, la demander |
| `AVIS - … jauges` | Dire à l'utilisateur sur quoi reposent les notes et les lui faire valider, ou retirer les jauges |
| `AVIS - planning : des livrables sont nommés avec leur format` | Vérifier que chaque format vient de la demande ; sinon retirer `format` du livrable, ou le faire confirmer |
| `AVIS - barres-annotees en graphique natif` | Dire à l'utilisateur ce qui n'est pas dessiné, ou retirer `"natif": true` |
| `matrice-statuts.lignes[…] : environ N lignes pour M possibles` | Raccourcir la cellule nommée à la longueur indiquée, ou retirer une ligne du tableau |
| `tableau-donnees : le tableau demande environ X po de haut` | Raccourcir la cellule nommée, élargir sa colonne avec `largeur`, ou retirer une ligne |
| `FAIL - … chevauchement` sur une `matrice-2x2` | Deux points sont trop proches : écarter leurs coordonnées ou raccourcir leurs noms |
| `AVIS - référence … photo` | Rien à corriger dans le plan : signaler dans la réponse que la photo est celle du modèle. Ne pas choisir d'image soi-même |

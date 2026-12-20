# Porte de livraison : les neuf contrôles

`verifier.py --rendu` enchaîne neuf contrôles et annonce chaque anomalie par sa
**position dans le deck** (`slide 7`). Chaque ligne porte un niveau : `FAIL` bloque,
`WARN` se lit et se tranche, `INFO` n'appelle aucune action. Aucun contrôle ne
suffit seul, et **un rendu PDF réussi ne prouve rien** : LibreOffice ouvre sans
broncher des fichiers que PowerPoint refuse — mais un rendu non regardé ne prouve
rien non plus.

| Contrôle | Ce qu'il attrape |
|---|---|
| `validate_accents.py` | Un support français sans accents (« cout », « modele », « a la ») : refus à partir de trois formes distinctes ; ignore les `.rels` et les URL |
| `validate_rendu.py` | FAIL : texte hors de la slide, chevauchement de zones de texte, **texte hors de son cadre mesuré sur le PDF**, **image recouverte** par une forme pleine, tableau sous la source, encre dans le pied. WARN : slide de contenu dont la zone est couverte à moins de 20 % (projection) / 35 % (lecture), en formes et caractères. INFO : densité par slide, part de pixels blancs. Rend **toutes** les slides, masquées comprises (`slide-NN-masquee.png`), avec Carlito à la place d'Aptos ; `--planche` assemble `<deck>_planche.png` |
| `validate_proprietes.py` | Titre « PowerPoint Presentation », auteur du template, commentaires : ce qui fuit dans les propriétés du fichier |
| `validate_liens.py` | WARN : hyperliens signés ou temporaires (`X-Amz-Expires`), en clair, vers un CDN de téléversement |
| `validate_ooxml.py` | Relation sans cible, `Override` manquant, `cNvPr id` dupliqué, slide hors section |
| `validate_cardinalite.py` | Une part à propriétaire unique (tags, graphique, classeur, SmartArt, notes) référencée par deux parts |
| `validate_rids.py` | Un `rId` qui désigne une relation du mauvais type — la relation existe, sa cible existe, le sens est faux |
| `validate_amorces.py` | Un texte d'amorce du template resté visible sur une slide |
| `validate_contraste.py` | Un texte sous le seuil WCAG de son fond résolu |

Les trois contrôles de paquet regardent le fichier, les autres ce que le lecteur
voit : un support truffé de « Click here to edit text » passait les trois autres
sans un mot. `build_deck.py` imprime son journal avec les mêmes niveaux
(`INFO` / `WARN`) et préfixe chaque ligne par la slide concernée.

`validate_contraste.py` résout le fond d'un texte à trois niveaux : le
remplissage propre de la forme, sinon celui de la dernière forme pleine qui la
contient, sinon le blanc. Depuis août 2026 il résout aussi les **couleurs de
thème**, les transformations `lumMod` / `lumOff` / `tint` / `shade`, et les
**dégradés** — dont chaque arrêt est évalué, le pire rapport faisant foi.

`scripts/test_integrite.py` rejoue le cas de référence : chaque pattern retenu
cloné deux fois, puis la porte de livraison. À lancer après toute modification de
`cloner()`.

## Auditer un support qu'on n'a pas produit

`python scripts/atelier.py auditer support.pptx [-o rapport.md]` ne modifie jamais le fichier : il
travaille sur une copie et vérifie à la fin que l'original n'a pas changé. Il rend un rapport en quatre
rubriques. Un constat y figure une fois par nature, avec son nombre d'occurrences, les slides concernées (les
slides masquées sont signalées) et un ou deux exemples.

| Rubrique | Ce qui s'y range |
|---|---|
| Bloquant | fichier abîmé (PowerPoint proposerait une réparation), texte d'amorce du modèle, étiquette de travail restée (`DRAFT`, `TBC`, `À COMPLÉTER`) |
| À corriger | image sans texte alternatif, contraste, accents (un mot anglais ou un terme de métier peut y figurer à tort), propriétés du fichier, mise en page (texte hors cadre, chevauchement), zone laissée à remplir (`[X]`, `<Client>`), police hors charte, plusieurs masques, commentaires de relecture, paragraphe sous 9 pt |
| Remarques | notes du présentateur, slides masquées, liens à vérifier |
| Non vérifié | droit de citer un client, exactitude du fond, charte au-delà des polices et du masque, rendu fait avec une police de substitution |

Un constat de mise en page est une mesure : le confirmer sur le rendu de la slide (dossier indiqué en tête
du rapport) avant de le présenter comme un défaut. Recopier le rapport à l'utilisateur dans sa langue. Ne
corriger le fichier que s'il le demande, et alors dans un nouveau fichier.

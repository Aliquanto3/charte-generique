# Pièges vérifiés du générateur

(Déplacé du SKILL.md le 19/09/2026 : la limite de 20 000 caractères d'Agent Builder.)

## Pieges verifies

1. **Supprimer la `sectionLst` en premier.** Le template utilise les Sections PowerPoint :
   `presentation.xml` contient une seconde liste de slides sous
   `<p:extLst>` → `<p14:sectionLst>`. `add_slide.py` ne la met pas a jour, et PowerPoint
   refuse d'ouvrir le fichier (« doit reparer »). `build_deck.py` retire cette liste des
   l'ouverture — ne jamais court-circuiter cette etape.
2. **Slide 34 en liste noire.** Elle porte deux defauts natifs du template : une relation
   `Target="NULL"` et un `cNvPr id` duplique, lies a son `chartEx`. Utiliser la slide 35 a
   la place. Ces deux erreurs apparaissent dans le validateur tant que la slide 34 est
   presente ; elles disparaissent des qu'elle est exclue.
3. **Cloner deux fois la meme demonstration.** C'est le piege le plus couteux, et il se
   decline en trois defauts distincts qui se cachent l'un derriere l'autre. Tous les trois
   sont corriges dans `cloner()` ; ne pas les reintroduire.

   - **Parts a proprietaire unique partagees.** Le template vient de Templafy : chaque
     slide de demonstration porte une part de metadonnees (`ppt/tags/tagN.xml`, 72 dans le
     template) attachee par un `<p:custDataLst>`. Deux clones de la meme demo la
     partageaient. `cloner()` retire desormais le `custDataLst` — ces metadonnees n'ont
     aucune valeur ici, et l'une d'elles contenait un chemin de fichier local d'une
     collaboratrice, a ne pas laisser dans un livrable client.
   - **Supports de graphique partagees.** Un graphique n'est pas autonome : il porte sa
     palette (`colorsN.xml`), son style (`styleN.xml`) et le classeur Excel de ses donnees.
     Dupliquer le seul `chartN.xml` deplace le probleme d'un cran. La duplication est
     **recursive** : toute part 1:1 copiee entraine la copie de ses propres supports 1:1.
     Les images restent partagees, ce qui est legitime.
   - **`rId` renumerotes a la copie.** Le contenu XML d'une part copiee est repris tel
     quel et cite ses supports par `rId`. Recreer les relations dans un autre ordre laisse
     `<c:externalData r:id="rId3"/>` pointer le style au lieu du classeur : XML valide,
     cibles presentes, sens faux. La copie **impose les `rId` de la source**.

   Effet de bord bienvenu : deux slides issues de la meme demonstration graphique ne
   partagent plus leur `chartN.xml`, donc editer l'une ne modifie plus l'autre.
4. **Ne jamais lancer `clean.py`** sur ce template : il contient des graphiques et des
   classeurs Excel embarques dont les parts support sont referencees par un layout, pas par
   une slide.
5. **Un placeholder image vide ne se degrade pas.** Il laisse un bloc blanc a l'ecran. Sans
   image disponible, basculer sur la variante `without picture` du layout.
6. **Image sur un pattern clone.** Le placeholder porte deja l'image de demonstration :
   ce n'est plus un placeholder vide mais un `p:pic`, sans `insert_picture`.
   `inserer_image` remplace alors la reference du blip et **recalcule le recadrage** —
   le `srcRect` du template etait taille pour l'image d'origine et reduirait une image
   de proportions differentes dans un coin.
7. **La reduction de densite n'est pas recuperable.** Supprimer les cellules
   excedentaires d'un pattern en grille ne suffit pas : les cadres correspondants
   vivent sur le layout et se redessinent, vides et bordes. Trois sessions de
   production l'ont confirme sur les patterns 39, 43, 57 et 65. La fonction et la
   cle `items` ont ete retirees ; les formes concernees sont desormais composees
   (`recettes.md` du moteur).
8. **Texte perdu au-dessus de `MARGE_HAUTE`.** `svg2pptx` ignore tout texte
   au-dessus de y=80 : la slide porte deja son titre. C'etait un echec silencieux —
   le PNG de controle correct, le PPT ampute. `composer.py` signale desormais les
   textes ecartes dans le journal.
9. **Marqueurs de fleche poses deux fois.** `svg()` les met dans `<defs>`, que
   `svg2pptx` ignore a dessein. Les rappeler dans le corps du schema fait apparaitre
   un chevron parasite en haut a gauche de la slide.


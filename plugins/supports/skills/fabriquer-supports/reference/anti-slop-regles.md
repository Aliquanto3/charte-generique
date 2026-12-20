# Passe anti-slop : trancher les signalements

> Dans `{{NOM}}` (Copilot Chat), la passe anti-slop du skill `designing-slide-decks`
> (version 2026-12-03.3) est embarquée. Elle s'applique toujours en mode charté (profil `branded`).

Les générateurs convergent vers les mêmes réflexes d'écriture et de composition, et une
audience qui a vu quelques supports générés les reconnaît. La méthode
(`reference/methode-conception.md`) en évite la plupart en amont ; cette passe attrape le
reste.

1. **Linter.** Il lit le `.pptx` et liste les défauts détectables :
   ```bash
   python scripts/lint_slides.py support.pptx --profile branded
   ```
   Il ne bloque jamais : ses remontées invitent à regarder, ce ne sont pas des verdicts.
   Corriger dans le plan ou le générateur, pas à la main.
2. **Relecture au catalogue.** `reference/anti-slop-writing-tells.md` (rédaction) et
   `reference/anti-slop-visual-tells-common.md` (composition, images, logos).
3. **Ce que le linter signale ou laisse passer volontairement** :
   `reference/methode-production.md`, section « Passe anti-slop ».

Le catalogue des défauts de style hors charte n'est pas embarqué : appliqué contre une
charte, il ne retire rien de généré, il casse la marque.

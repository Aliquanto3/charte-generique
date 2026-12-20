# Run autonome — pistes de la veille du 2026-12-20

Source : `docs/veille-concurrence-2026-12-20.md`, section « Pistes d'inspiration ». Plan validé par Anaël le 2026-12-20 (enchaîner sans arrêt ; piste 2 : README seul, sans GitHub Pages ; piste 4 en réserve ; piste 5 proposée à part après la release).

## Périmètre

| Périmètre | Epics | Note |
|---|---|---|
| Dans le run | Epics 7 à 7 | 7.1 DESIGN.md · 7.2 planche README · 7.3 APCA · 7.4 modèles Office · 7.5 release v1.1.0 |
| Hors run | Epics 8 à 8 | 8.1 Tailwind v4 (réserve : aucun projet d'Anaël ne l'utilise) · 8.2 audit de la page rendue (proposé à part) |

Au plus 1 stories en développement à la fois

## Sprint 7 — pistes de veille

| Vague | Stories en parallèle | Après |
|---|---|---|
| V0 | 7.1 | |
| V1 | 7.2 | 7.2 ← 7.1 |
| V2 | 7.3 | 7.3 ← 7.2 |
| V3 | 7.4 | 7.4 ← 7.3 |
| V4 | 7.5 | 7.5 ← 7.4 |

## Journal

- 2026-12-20 17:14 · run · décision · plan validé, enchaînement séquentiel, une PR par piste · e69d70b
- 2026-12-20 17:18 · 7.1 · dev · fini · 8562b15
- 2026-12-20 17:19 · 7.1 · second-avis · 0 high, 0 medium, 4 low · 8562b15
- 2026-12-20 17:21 · 7.1 · review · 1 medium corrigé (dossier cible absent), 2 low corrigés · ffa3f4e
- 2026-12-20 17:22 · 7.1 · CI · verte (3 OS) · ffa3f4e
- 2026-12-20 17:22 · 7.1 · fusion · PR #17 MERGED · aa61d4c
- 2026-12-20 17:24 · 7.2 · dev · fini · 5bc7868
- 2026-12-20 17:25 · 7.2 · second-avis · 1 medium (bannière du projet témoin), 3 low · 5bc7868
- 2026-12-20 17:27 · 7.2 · review · 1 medium corrigé (bannière propre au dépôt), 3 low corrigés · 8246485
- 2026-12-20 17:28 · 7.2 · CI · verte (3 OS) · 8246485
- 2026-12-20 17:28 · 7.2 · fusion · PR #18 MERGED · 9ae0064
- 2026-12-20 17:38 · 7.4 · dev · fini · 0f60990
- 2026-12-20 17:41 · 7.4 · second-avis · 1 medium (contenu des modèles non contrôlé en CI), 2 low · 0f60990
- 2026-12-20 17:46 · 7.4 · review · 1 medium corrigé (empreinte des modèles), 3 low corrigés · 9f1d9be
- 2026-12-20 17:47 · 7.4 · CI · verte (3 OS) · 9f1d9be
- 2026-12-20 17:47 · 7.4 · fusion · PR #19 MERGED · cc38762
- 2026-12-20 17:47 · 7.3 · attente humaine · licence APCA restrictive, décision demandée (recommandation : réserve) ·
- 2026-12-20 17:50 · 7.3 · décision · Anaël : réserve (licence APCA) ·
- 2026-12-20 17:50 · 7.5 · dev · notes de version, version 1.1.0 ·
- 2026-12-20 18:58 · 8.1 · dev · fini · a4ff4ad
- 2026-12-20 19:04 · 8.1 · second-avis · 2 high (import propale restant, build_propale), 3 medium, 4 low · a4ff4ad
- 2026-12-20 19:14 · 8.1 · review · passe 1, 6 Important corrigés · 5dc05fd
- 2026-12-20 19:19 · 8.1 · review · passe 2, 1 medium corrigé (fontconfig hors /tmp partagé) · 2d11a38
- 2026-12-20 19:28 · 8.1 · fusion · PR #22 MERGED · e860a97
- 2026-12-20 19:29 · release · dev · notes v1.2.0 ·
- 2026-12-20 20:16 · 8.1 · fusion · PR #24 MERGED (rendu Windows, supports 0.1.1) · 42b5d04
- 2026-12-20 20:16 · release · dev · notes v1.2.1 ·

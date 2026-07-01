# Pair Model Document-Level Evaluation

Datum: 2026-07-02

## Sta je testirano

Testiran je `tfidf_structured_fields_logreg` pair model integrisan u `run_single_proposal_test.py`.

Model je prvo bio testiran kao auto-promoter: svaki `needs_verifier` / `uncertain` nalaz koji predje pair-model red prag bio je podignut u `conflict`.

Zatim je testiran bez auto-promocije: model samo upisuje `pair_model_assessment.score`, `bucket` i pragove u JSON/MD/UI/feedback snapshot.

## Manual gold: auto-promocija

Command output:

- `tp=28`
- `fp=133`
- `fn=0`
- precision `17.39%`
- recall `100.0%`

Zakljucak: pair-level prag nije bezbedan kao document-level auto-red prag. Dobija se recall, ali uz neprihvatljiv false-positive skok.

Najveci uzrok:

- `final_source=pair_model` je proizveo vecinu novih crvenih nalaza;
- score je visok i za mnogo tekstualno slicnih, ali pravno pogresnih kandidata.

## Manual gold: score-only default

Output:

- `MANUAL_GOLD_EVAL_PAIRMODEL_SCOREONLY.md`
- `manual_gold_eval_pairmodel_scoreonly.json`

Rezultat:

| Metric | Value |
|---|---:|
| TP | 27 |
| FP | 0 |
| FN | 1 |
| Precision | 100.0% |
| Recall | 96.43% |

Jedini FN:

- `000215k`, proposal article `14`, existing `10_000215`, article `14`, type `sanction_changed`.

Napomena: ovaj nalaz postoji u reportu kao `needs_verifier` sa visokim pair-model score-om (`0.864528` i vise za povezane sanction candidate-e), ali nije automatski crven jer je promocija iskljucena.

## Synthetic proposals v1: score-only default

Output:

- `synthetic_proposals_v1/eval_results_pairmodel_scoreonly/EVAL.md`
- `synthetic_proposals_v1/eval_results_pairmodel_scoreonly/eval.json`

Rezultat:

| Metric | Value |
|---|---:|
| strict precision red | 79.31% |
| strict recall red | 25.56% |
| surfaced recall red/yellow | 85.56% |
| red FP rate vs red | 20.69% |
| no-conflict red FP rate | 4.0% |

Ovo je u praksi isti decision quality kao prethodni lokalni pipeline, sto je ocekivano: score-only integracija ne menja finalne odluke, vec cuva dodatni signal za ranking i kalibraciju.

## Simulirana uska promocija

Manual gold simulacija:

- policy `rank1_specific + pair_score >= 0.90`
- rezultat: `tp=28`, `fp=1`, `fn=0`
- precision `96.55%`, recall `100.0%`

Synthetic v1 simulacija:

- isti policy ne donosi znacajan pomak;
- na `score >= 0.90` nije promovisao nijedan dodatni synthetic nalaz;
- na `score >= 0.85` promovisao je samo jedan nalaz i blago podigao strict recall sa `25.56%` na `26.67%`.

Zakljucak: ovo nije dovoljno stabilno za ukljucivanje kao default. Potrebno je vise realnog UI feedback-a i posebna per-rule/per-source kalibracija.

## Odluka

Bezbedan default od 2026-07-02:

- pair model je ukljucen;
- score se cuva u reportu, UI-u i feedback snapshot-u;
- automatska promocija je iskljucena;
- opcija `--pair-model-promote` ostaje samo za eksperimente.

## Sledeci koraci

1. U UI feedback dashboard dodati agregaciju po `pair_model_assessment.bucket` i score opsezima.
2. Prikupiti bar 100-200 novih ljudski ocenjenih substantive nalaza iz UI-a.
3. Kalibrisati per-rule policy, posebno za `SANCTION_CHANGED_001`, `DEADLINE_CONFLICT_001`, `COMPETENCE_TRANSFER_001` i `DEFINITION_CHANGED_001`.
4. Tek ako document-level precision ostaje preko 95%, ukljuciti usku automatsku pair-model promociju.

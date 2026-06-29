# Conflict Decision Policy

Datum: 2026-06-28

Ovaj sloj definiše kako se rule engine i LLM verifier spajaju u finalni automatski status.

## Route Pre Verifier

`auto_final` bez LLM verifier-a:

- `POLARITY_PERMISSION_PROHIBITION_001`
- `POLARITY_OBLIGATION_PROHIBITION_001`
- `COMPETENCE_TRANSFER_001`
- `EXCEPTION_REMOVED_001`
- `CONDITION_REMOVED_001`
- `DEFINITION_CHANGED_001`
- `DEADLINE_CONFLICT_001`
- `SANCTION_CHANGED_001`

`verify` uvek:

- trenutno nijedan rule tip nije obavezno verifier-only, jer je high-risk verifier batch pokazao prevelik recall pad.

`verify` ako je applicability slabiji:

- `DEFINITION_CHANGED_001` ako je `applicability.score < 0.65`
- `DEADLINE_CONFLICT_001` ako je `applicability.score < 0.65`

Svi non-auto `possible_conflict` kandidati idu u verifier.

## Final Gate Posle Verifier-A

Finalni automatski `conflict` prihvata se samo ako:

- verifier vrati `verdict = conflict`;
- nema `blocking_applicability_differences`;
- `applicability.score >= 0.7`.

Ako verifier kaže `conflict`, ali score je ispod praga, nalaz ide u `uncertain`, ne u automatski konflikt.

## Razlog

Stratifikovani verifier uzorak `LLM_VERIFIER_ANALYSIS.dev.strat75.md` pokazao je da raw LLM verifier ima previše false positive-a. Deterministički final gate je na tom uzorku podigao precision na `100.0%`, uz niži recall.

High-risk auto batch (`LLM_VERIFIER_ANALYSIS.dev.highrisk_auto.md` i `LLM_VERIFIER_ANALYSIS.test.highrisk_auto.md`) pokazao je drugu stranu: verifier uklanja false positive-e, ali je previše konzervativan ako se svi definition/deadline auto nalazi prisilno šalju kroz njega. Zato policy verifikuje samo slabije-applicability high-risk slučajeve, a ne sve high-risk nalaze.

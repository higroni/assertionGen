# Real No-Conflict Pair Generation

- db: `legal_assertions.db`
- out_dir: `real_no_conflicts_v1`
- target_total: 500
- target_real: 220
- proposal_dirs: `['D:\\POSAO\\OllamaProjects\\LEGALFILES\\predlozi u proceduri']`

## Summary

- generated rows: 500
- duplicates dropped: 8
- review DB: `real_no_conflicts_v1\real_no_conflict_review.db`
- review status: `confirmed`

## Review update

- review updated at: `2026-07-01`
- verdict: all 500 rows marked as `confirmed`
- meaning: examples are accepted as correct `no_conflict` training negatives
- reviewer note: `bulk confirmed: quality accepted by user`

## Counts

```json
{
  "real_proposal_files": 37,
  "real_proposal_errors": 15,
  "real_proposal_assertions": 128,
  "pseudo_proposal_assertions": 1019,
  "pseudo_pairs": 330,
  "final_real_rows": 198,
  "final_pseudo_rows": 302,
  "by_category": {
    "normative": 104,
    "hierarchical": 91,
    "definitional": 133,
    "temporal": 107,
    "procedural": 19,
    "scope": 31,
    "implementation": 15
  },
  "by_strategy": {
    "medium_similarity": 164,
    "easy_cross_topic": 143,
    "low_medium_similarity": 193
  }
}
```

## Proposal extraction errors

- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1624_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1625_26_Predlog_zakona.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1626_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1627_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1628_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1629_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1630_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1631_26 (1).pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1631_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1632_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1681_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1764_26_PZ.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1786_26_PZ.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-1986_26.pdf`: PDF nema tekst koji se može ekstrahovati.
- `D:\POSAO\OllamaProjects\LEGALFILES\predlozi u proceduri\011-2012_26.pdf`: PDF nema tekst koji se može ekstrahovati.

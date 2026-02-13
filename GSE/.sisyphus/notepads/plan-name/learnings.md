### GSE Vocabulary CEFR Normalization (2026-02-08)
- Normalized 40,045 rows in  to canonical CEFR bands (<A1, A1, A2, A2+, B1, B1+, B2, B2+, C1, C2).
- Updated  to use a  function that handles non-numeric suffixes (e.g., '15*') by stripping non-digit characters before mapping.
- Verified that post-update mismatch count is 0.

### GSE Vocabulary CEFR Normalization (2026-02-08)
- Normalized 40,045 rows in gse_vocabulary to canonical CEFR bands (<A1, A1, A2, A2+, B1, B1+, B2, B2+, C1, C2).
- Updated scripts/insert_gse_vocabulary.py to use a map_gse_to_cefr function that handles non-numeric suffixes (e.g., '15*') by stripping non-digit characters before mapping.
- Verified that post-update mismatch count is 0.

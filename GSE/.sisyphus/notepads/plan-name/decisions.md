### GSE Vocabulary CEFR Mapping (2026-02-08)
- Decision: Strip non-numeric characters from  before mapping to CEFR. Some GSE values in the source data contain suffixes like '*' or additional range info in parentheses (e.g., 'A1 (10-21)'). Regular expression replacement  was used in SQL and  in Python to ensure robust mapping.

### GSE Vocabulary CEFR Mapping (2026-02-08)
- Decision: Strip non-numeric characters from gse_level before mapping to CEFR. Some GSE values in the source data contain suffixes like '*' or additional range info in parentheses (e.g., 'A1 (10-21)'). Regular expression replacement regexp_replace(gse_level, '[^0-9]', '', 'g') was used in SQL and re.sub in Python to ensure robust mapping.

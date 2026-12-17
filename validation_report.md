# O*NET CSV validation report

Prepared from the six latest uploaded CSV files. The uploaded source files were not modified.

## Summary of cleaned outputs

| Output file | Data rows | Notes |
|---|---:|---|
| `cs_roles.csv` | 14 | Valid role list rebuilt from occupation records |
| `occupations.csv` | 14 | Occupation lookup with descriptions |
| `essential_skills.csv` | 140 | IM / Importance rows only |
| `knowledge.csv` | 462 | IM / Importance rows only |
| `transferable_skills.csv` | 350 | IM / Importance rows only |
| `software_skills.csv` | 3884 | CS occupation technology examples |

Total skill and technology rows (excluding lookup tables): **4,836**.

## Findings from the uploaded files

1. `CS_Roles(1).csv` was exported with two unnamed columns; its first data row contained the intended headings. The corrected `cs_roles.csv` has proper headers.
2. The submitted career list contained 15 entries, but code `15-2051.01` (Business Intelligence Analysts) was not present in the supplied filtered occupation lookup or any of the four filtered data files. It was excluded from the valid role list and recorded in `review_excluded_roles.csv`.
3. The other 14 career codes had consistent occupation titles across all uploaded filtered files.
4. No exact duplicate rows were found in the supplied filtered files.
5. No duplicate key pairs were found for the skill datasets using occupation code + element ID + scale ID, or for software using occupation code + commodity code + software example.
6. `essential_CS(1).csv` used `sample_size`; the cleaned output standardizes this to `sample_size_n`.
7. The `not_relevant` column was entirely empty in the essential, knowledge and transferable datasets, so it was omitted from the cleaned outputs.
8. Knowledge data has missing statistical fields: standard error 231 rows, lower confidence bound 235 rows, upper confidence bound 235 rows, and recommend-suppress 231 rows. These are preserved as missing values and are not replaced by zero.
9. All skill importance data values are within 1 to 5. The skill-rating files contain only `scale_id = IM` and `scale_name = Importance`.
10. Software `hot_technology` and `in_demand` values are Y/N. No software rows had missing required fields.

## Data design decisions

- Use occupation code as the join key; do not join by title alone.
- Keep the three O*NET rating categories separate: essential skills, knowledge and transferable skills.
- Keep software examples separate from general skills; software records do not have the same O*NET importance score.
- The prototype calculates category-level weighted coverage using each skill's O*NET importance (`data_value`) and averages the three category scores equally.
- Software technology coverage is calculated separately for distinct technology names flagged Hot Technology or In Demand.
- TF-IDF character n-gram similarity is used only to show possible related phrases. It does not count a suggestion as a matched skill.
- The result is an educational gap-analysis estimate, not a formal proficiency test or employment prediction.

## Recommended next improvements

1. Add a validated alias dictionary for common skill names and abbreviations.
2. Add a separate learning-resources CSV with verified course/resource titles and URLs.
3. Add resume text extraction (PDF/DOCX) only after manual skill entry and matching work reliably.
4. Test the system with several manually reviewed student skill profiles and career targets.

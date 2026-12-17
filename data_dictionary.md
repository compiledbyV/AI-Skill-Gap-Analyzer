# Data dictionary

## cs_roles.csv
- `occupation_code`: O*NET occupation identifier; primary career key.
- `occupation_title`: displayed target career name.

## occupations.csv
- `occupation_code`: O*NET occupation identifier.
- `occupation_title`: occupation name.
- `description`: O*NET occupation description.

## essential_skills.csv, knowledge.csv, transferable_skills.csv
- `occupation_code`, `occupation_title`: occupation link.
- `element_id`, `element_name`: O*NET element identifier and label.
- `scale_id`, `scale_name`: rating scale. These filtered files contain IM / Importance.
- `data_value`: O*NET importance score, kept numeric.
- `sample_size_n`, `standard_error`, `lower_ci_bound`, `upper_ci_bound`, `recommend_suppress`, `date`, `domain_source`: supporting source/statistical fields. Some knowledge statistical fields are legitimately blank.

## software_skills.csv
- `occupation_code`, `occupation_title`: occupation link.
- `software_example`: workplace software/technology name.
- `commodity_code`, `commodity_title`: O*NET technology classification.
- `hot_technology`, `in_demand`: O*NET Y/N flags. These are source flags, not live market analytics.

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = BASE_DIR / "data"

REQUIRED_COLUMNS = {
    "cs_roles": ["occupation_code", "occupation_title"],
    "occupations": ["occupation_code", "occupation_title", "description"],
    "essential_skills": ["occupation_code", "occupation_title", "element_id", "element_name", "scale_id", "scale_name", "data_value"],
    "knowledge": ["occupation_code", "occupation_title", "element_id", "element_name", "scale_id", "scale_name", "data_value"],
    "transferable_skills": ["occupation_code", "occupation_title", "element_id", "element_name", "scale_id", "scale_name", "data_value"],
    "software_skills": ["occupation_code", "occupation_title", "software_example", "commodity_code", "commodity_title", "hot_technology", "in_demand"],
}

FILES = {
    "cs_roles": "cs_roles.csv",
    "occupations": "occupations.csv",
    "essential_skills": "essential_skills.csv",
    "knowledge": "knowledge.csv",
    "transferable_skills": "transferable_skills.csv",
    "software_skills": "software_skills.csv",
}


def _read_and_check(path: Path, required_columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    df = pd.read_csv(
        path,
        dtype={
            "occupation_code": "string",
            "element_id": "string",
            "commodity_code": "string",
        },
    )
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(
            f"{path.name} is missing required columns: {', '.join(missing)}. "
            "Check that the CSV was exported with its header row."
        )
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    return df


def load_data(data_dir: str | Path | None = None) -> dict[str, pd.DataFrame]:
    """Load and validate the cleaned O*NET datasets."""
    folder = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
    loaded = {}

    for key, filename in FILES.items():
        loaded[key] = _read_and_check(folder / filename, REQUIRED_COLUMNS[key])

    roles = loaded["cs_roles"]
    occupations = loaded["occupations"]

    valid_codes = set(occupations["occupation_code"].dropna().astype(str))
    invalid_role_codes = sorted(
        set(roles["occupation_code"].dropna().astype(str)) - valid_codes
    )
    if invalid_role_codes:
        raise ValueError(
            f"Career codes do not exist in occupations.csv: {invalid_role_codes}"
        )
    if roles["occupation_code"].duplicated().any():
        raise ValueError("cs_roles.csv contains duplicate occupation codes.")

    occupation_title_by_code = dict(
        zip(
            occupations["occupation_code"].astype(str),
            occupations["occupation_title"].astype(str),
        )
    )

    for key in ("essential_skills", "knowledge", "transferable_skills"):
        df = loaded[key]
        required_values = [
            "occupation_code",
            "occupation_title",
            "element_id",
            "element_name",
            "scale_id",
            "scale_name",
            "data_value",
        ]

        if df[required_values].isna().any().any():
            raise ValueError(f"{key} has missing values in required fields.")

        expected_titles = df["occupation_code"].map(occupation_title_by_code)
        title_mismatch = expected_titles.isna() | (
            expected_titles != df["occupation_title"]
        )
        if title_mismatch.any():
            raise ValueError(f"{key} has occupation-code/title mismatches.")

        if not set(df["scale_id"].astype(str).str.upper()).issubset({"IM"}):
            raise ValueError(f"{key} must contain only IM (Importance) records.")

        df["data_value"] = pd.to_numeric(df["data_value"], errors="coerce")
        if df["data_value"].isna().any():
            raise ValueError(f"{key} has missing or non-numeric importance values.")
        if not df["data_value"].between(1, 5).all():
            raise ValueError(
                f"{key} contains importance values outside the expected 1–5 scale."
            )
        if df.duplicated(["occupation_code", "element_id", "scale_id"]).any():
            raise ValueError(
                f"{key} contains duplicate occupation/element/scale keys."
            )

    software = loaded["software_skills"]
    software_required = [
        "occupation_code",
        "occupation_title",
        "software_example",
        "commodity_code",
        "commodity_title",
    ]
    if software[software_required].isna().any().any():
        raise ValueError("software_skills.csv has missing values in required fields.")

    expected_titles = software["occupation_code"].map(occupation_title_by_code)
    software_title_mismatch = expected_titles.isna() | (
        expected_titles != software["occupation_title"]
    )
    if software_title_mismatch.any():
        raise ValueError("software_skills.csv has occupation-code/title mismatches.")

    if software.duplicated(
        ["occupation_code", "commodity_code", "software_example"]
    ).any():
        raise ValueError(
            "software_skills.csv contains duplicate occupation/software keys."
        )

    for flag in ("hot_technology", "in_demand"):
        if not set(software[flag].astype(str).str.upper()).issubset({"Y", "N"}):
            raise ValueError(
                f"software_skills.csv has unexpected values in {flag}."
            )

    # Do not silently accept records for careers outside the selected career list.
    selected = set(roles["occupation_code"].astype(str))
    for key in (
        "essential_skills",
        "knowledge",
        "transferable_skills",
        "software_skills",
        "occupations",
    ):
        codes = set(loaded[key]["occupation_code"].dropna().astype(str))
        extra = codes - selected
        if extra:
            raise ValueError(
                f"{key} contains occupation codes outside cs_roles.csv: {sorted(extra)}"
            )

    return loaded


def list_roles(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return the career list sorted alphabetically by occupation title."""
    return (
        data["cs_roles"][["occupation_code", "occupation_title"]]
        .sort_values("occupation_title")
        .reset_index(drop=True)
    )

"""Feature Transformation and Feature Scaling pipeline for O*NET skill & technology data."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler


def build_feature_matrix(data: dict[str, pd.DataFrame], occupation_code: str) -> pd.DataFrame:
    """Apply feature transformation (encoding, log rarity) and scaling (MinMax, Standard) for a role."""
    frames: list[pd.DataFrame] = []
    category_map = {
        "essential_skills": "Essential skills",
        "knowledge": "Knowledge",
        "transferable_skills": "Transferable skills",
    }
    for key, label in category_map.items():
        df = data[key][["occupation_code", "element_name", "data_value"]].copy()
        df["category"] = label
        frames.append(df)

    all_skills = pd.concat(frames, ignore_index=True)
    total_roles = max(all_skills["occupation_code"].nunique(), 1)

    # Role frequency across the 14 CS occupations -> log-IDF rarity transformation
    freq_by_skill = (
        all_skills.groupby("element_name")["occupation_code"]
        .nunique()
        .rename("role_frequency")
    )

    role_df = all_skills[all_skills["occupation_code"].astype(str) == str(occupation_code)].copy()
    if role_df.empty:
        return pd.DataFrame()

    role_df = role_df.merge(freq_by_skill, on="element_name", how="left")
    role_df["importance"] = pd.to_numeric(role_df["data_value"], errors="coerce").fillna(1.0)

    # 1) Feature Transformation: One-Hot Encoding of category + Log Rarity transform
    encoder = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
    cat_encoded = encoder.fit_transform(role_df[["category"]])
    cat_cols = [f"cat_{c.lower().replace(' ', '_')}" for c in encoder.categories_[0]]
    for idx, col_name in enumerate(cat_cols):
        role_df[col_name] = cat_encoded[:, idx].astype(int)

    role_df["log_rarity"] = np.log1p(total_roles / role_df["role_frequency"].clip(lower=1))

    # 2) Feature Scaling: MinMaxScaler [0, 1] and StandardScaler (z-score)
    minmax = MinMaxScaler()
    standard = StandardScaler()

    scaled_mm = minmax.fit_transform(role_df[["importance", "log_rarity"]])
    role_df["importance_minmax"] = np.round(scaled_mm[:, 0], 3)
    role_df["rarity_minmax"] = np.round(scaled_mm[:, 1], 3)

    if len(role_df) > 1 and role_df["importance"].std() > 0:
        role_df["importance_zscore"] = np.round(
            standard.fit_transform(role_df[["importance"]])[:, 0], 3
        )
    else:
        role_df["importance_zscore"] = 0.0

    # Composite 0-100 Priority Index combining scaled importance (75%) + scaled rarity (25%)
    role_df["priority_index"] = np.round(
        (0.75 * role_df["importance_minmax"] + 0.25 * role_df["rarity_minmax"]) * 100, 1
    )

    return role_df.sort_values("priority_index", ascending=False).reset_index(drop=True)


def encode_technology_features(data: dict[str, pd.DataFrame], occupation_code: str) -> pd.DataFrame:
    """Transform Y/N technology flags into binary features and compute scaled demand score."""
    sw = data["software_skills"]
    role_sw = sw[sw["occupation_code"].astype(str) == str(occupation_code)].copy()
    if role_sw.empty:
        return pd.DataFrame()

    role_sw["is_hot_tech"] = (role_sw["hot_technology"].astype(str).str.upper() == "Y").astype(int)
    role_sw["is_in_demand"] = (role_sw["in_demand"].astype(str).str.upper() == "Y").astype(int)

    grouped = (
        role_sw.groupby("software_example", as_index=False)[["is_hot_tech", "is_in_demand"]]
        .max()
    )
    raw_demand = grouped["is_in_demand"] * 2.0 + grouped["is_hot_tech"] * 1.0
    scaler = MinMaxScaler()
    grouped["demand_scaled"] = np.round(scaler.fit_transform(raw_demand.to_frame())[:, 0], 3)
    return grouped.sort_values(["demand_scaled", "software_example"], ascending=[False, True]).reset_index(drop=True)

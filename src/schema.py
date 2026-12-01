"""Inferensi skema kolom untuk dashboard generik."""
from __future__ import annotations

import pandas as pd


def _coba_datetime(seri: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(seri):
        return seri
    try:
        return pd.to_datetime(seri, errors="coerce", format="mixed")
    except Exception:
        return pd.to_datetime(seri, errors="coerce")


def infer_schema(df: pd.DataFrame) -> dict:
    date_cols, numeric_cols, categorical_cols, text_cols = [], [], [], []
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_datetime64_any_dtype(s):
            date_cols.append(c)
            continue
        if pd.api.types.is_numeric_dtype(s):
            numeric_cols.append(c)
            continue
        # coba datetime
        parsed = _coba_datetime(s)
        if s.notna().sum() > 0 and parsed.notna().mean() >= 0.7:
            date_cols.append(c)
            continue
        # kolom berisi list/dict tidak bisa di-hash -> perlakukan sebagai teks
        sampel = s.dropna().head(20).tolist()
        if any(isinstance(x, (list, tuple, set, dict)) for x in sampel):
            text_cols.append(c)
            continue
        # coba numerik
        conv = pd.to_numeric(s, errors="coerce")
        if s.notna().sum() > 0 and conv.notna().mean() >= 0.85:
            numeric_cols.append(c)
            continue
        try:
            nunique = s.nunique(dropna=True)
        except TypeError:
            text_cols.append(c)
            continue
        if nunique <= min(50, max(5, int(0.2 * len(s)))) and nunique > 0:
            categorical_cols.append(c)
        else:
            text_cols.append(c)

    primary_date = date_cols[0] if date_cols else None
    return {
        "date_cols": date_cols,
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
        "text_cols": text_cols,
        "primary_date": primary_date,
    }


def is_netflix_schema(df: pd.DataFrame) -> bool:
    return {"type", "title", "listed_in"}.issubset(set(df.columns))

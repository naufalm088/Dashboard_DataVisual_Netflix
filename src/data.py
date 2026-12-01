"""Pemuatan, pembersihan, dan utilitas data untuk dashboard."""
from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import KANDIDAT_CSV
from .schema import infer_schema, is_netflix_schema


def cari_csv_lokal():
    return next((p for p in KANDIDAT_CSV if p.exists()), None)


def _baca_bytes(nama: str, data: bytes) -> pd.DataFrame:
    nama = (nama or "").lower()
    bio = io.BytesIO(data)
    if nama.endswith((".xlsx", ".xls")):
        return pd.read_excel(bio)
    if nama.endswith(".json"):
        try:
            return pd.read_json(bio)
        except Exception:
            bio.seek(0)
            return pd.read_json(bio, lines=True)
    if nama.endswith(".parquet"):
        return pd.read_parquet(bio)
    # CSV
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        for sep in (None, ",", ";", "\t"):
            try:
                bio.seek(0)
                if sep is None:
                    df = pd.read_csv(bio, encoding=enc)
                else:
                    df = pd.read_csv(bio, encoding=enc, sep=sep)
                if df.shape[1] >= 1:
                    return df
            except Exception:
                continue
    bio.seek(0)
    return pd.read_csv(bio, encoding="latin-1")


def _bersihkan_nama_kolom(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    # hapus kolom unnamed kosong
    drop = [c for c in df.columns if c.lower().startswith("unnamed") and df[c].isna().all()]
    if drop:
        df = df.drop(columns=drop)
    return df


def muat_dari_bytes(nama: str, data: bytes) -> pd.DataFrame:
    df = _baca_bytes(nama, data)
    df = _bersihkan_nama_kolom(df)
    return df


def muat_lokal() -> pd.DataFrame:
    path = cari_csv_lokal()
    if path is None:
        raise FileNotFoundError("File CSV bawaan tidak ditemukan.")
    return muat_dari_bytes(path.name, path.read_bytes())


def bersihkan_netflix(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "rating" in df.columns and "duration" in df.columns:
        mask = df["rating"].astype(str).str.contains("min", na=False)
        df.loc[mask, "duration"] = df.loc[mask, "rating"]
        df.loc[mask, "rating"] = pd.NA
    if "date_added" in df.columns:
        df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")
    if "release_year" in df.columns:
        df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce")
    # durasi film (menit) dan season
    if "duration" in df.columns and "type" in df.columns:
        dur = df["duration"].astype(str).str.extract(r"(\d+)")[0]
        num = pd.to_numeric(dur, errors="coerce")
        df["duration_min"] = np.where(df["type"].astype(str).str.lower().eq("movie"), num, np.nan)
        df["seasons"] = np.where(df["type"].astype(str).str.lower().ne("movie"), num, np.nan)
    for col in ("country", "listed_in", "cast", "director"):
        if col in df.columns:
            df[f"{col}_list"] = (
                df[col].fillna("").astype(str).str.split(",").map(lambda x: [i.strip() for i in x if i.strip()])
            )
    if "date_added" in df.columns:
        df["year_added"] = df["date_added"].dt.year
        df["month_added"] = df["date_added"].dt.to_period("M").astype(str)
    return df


def siapkan_generik(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # coba konversi kolom object ke datetime/numerik
    for c in list(df.columns):
        s = df[c]
        if pd.api.types.is_datetime64_any_dtype(s) or pd.api.types.is_numeric_dtype(s):
            continue
        parsed = pd.to_datetime(s, errors="coerce", format="mixed")
        if s.notna().sum() > 0 and parsed.notna().mean() >= 0.7:
            df[c] = parsed
            continue
        conv = pd.to_numeric(s, errors="coerce")
        if s.notna().sum() > 0 and conv.notna().mean() >= 0.85:
            df[c] = conv
    # drop duplikat baris persis
    df = df.drop_duplicates().reset_index(drop=True)
    return df


def siapkan_data(df: pd.DataFrame) -> pd.DataFrame:
    if is_netflix_schema(df):
        return bersihkan_netflix(df)
    return siapkan_generik(df)


def profil_data(df: pd.DataFrame) -> dict:
    schema = infer_schema(df)
    missing = df.isna().sum()
    return {
        "shape": df.shape,
        "schema": schema,
        "missing": missing,
        "missing_pct": (missing / len(df) * 100).round(2) if len(df) else missing,
        "duplicate_rows": int(df.duplicated().sum()),
    }


def filter_netflix(df: pd.DataFrame, pilihan: dict) -> pd.DataFrame:
    out = df.copy()
    if pilihan.get("type"):
        out = out[out["type"].isin(pilihan["type"])]
    if "release_year" in out.columns and pilihan.get("year_range"):
        lo, hi = pilihan["year_range"]
        out = out[out["release_year"].between(lo, hi)]
    if "date_added" in out.columns and pilihan.get("date_range"):
        lo, hi = pilihan["date_range"]
        out = out[out["date_added"].between(pd.Timestamp(lo), pd.Timestamp(hi))]
    if pilihan.get("country"):
        sel = set(pilihan["country"])
        out = out[out["country_list"].apply(lambda x: bool(sel & set(x)) if isinstance(x, list) else False)]
    if pilihan.get("genre"):
        sel = set(pilihan["genre"])
        out = out[out["listed_in_list"].apply(lambda x: bool(sel & set(x)) if isinstance(x, list) else False)]
    if pilihan.get("rating"):
        out = out[out["rating"].isin(pilihan["rating"])]
    if pilihan.get("search"):
        q = pilihan["search"].lower().strip()
        if q:
            mask = out["title"].astype(str).str.lower().str.contains(q, na=False)
            if "director" in out.columns:
                mask = mask | out["director"].astype(str).str.lower().str.contains(q, na=False)
            if "cast" in out.columns:
                mask = mask | out["cast"].astype(str).str.lower().str.contains(q, na=False)
            out = out[mask]
    return out.reset_index(drop=True)


def filter_generik(df: pd.DataFrame, schema: dict, pilihan: dict) -> pd.DataFrame:
    out = df.copy()
    pdcol = schema.get("primary_date")
    if pdcol and pilihan.get("date_range"):
        lo, hi = pilihan["date_range"]
        out = out[out[pdcol].between(pd.Timestamp(lo), pd.Timestamp(hi))]
    for col, vals in (pilihan.get("cat") or {}).items():
        if vals:
            out = out[out[col].isin(vals)]
    for col, rng in (pilihan.get("num") or {}).items():
        if rng is not None:
            lo, hi = rng
            out = out[out[col].between(lo, hi)]
    if pilihan.get("search"):
        q = pilihan["search"].lower().strip()
        if q:
            text_cols = schema.get("text_cols", []) + schema.get("categorical_cols", [])
            mask = pd.Series(False, index=out.index)
            for c in text_cols:
                mask = mask | out[c].astype(str).str.lower().str.contains(q, na=False)
            if not text_cols:
                for c in out.columns:
                    mask = mask | out[c].astype(str).str.lower().str.contains(q, na=False)
            out = out[mask]
    return out.reset_index(drop=True)


def agregat_waktu(df: pd.DataFrame, date_col: str, freq: str = "M") -> pd.DataFrame:
    if date_col not in df.columns:
        return pd.DataFrame()
    d = df.dropna(subset=[date_col]).copy()
    d["_p"] = d[date_col].dt.to_period(freq)
    return d.groupby("_p").size().rename("jumlah").reset_index().rename(columns={"_p": "periode"})


def top_explode(df: pd.DataFrame, list_col: str, top_n: int = 15) -> pd.DataFrame:
    if list_col not in df.columns:
        return pd.DataFrame()
    exploded = df[[list_col]].explode(list_col)
    exploded[list_col] = exploded[list_col].astype(str).str.strip()
    exploded = exploded[exploded[list_col].ne("") & exploded[list_col].ne("nan")]
    counts = exploded[list_col].value_counts().head(top_n).rename_axis("item").reset_index(name="jumlah")
    return counts


def gabung_multi(files: list[tuple[str, bytes]]) -> pd.DataFrame:
    dfs = []
    for nama, data in files:
        dfs.append(muat_dari_bytes(nama, data))
    if not dfs:
        raise ValueError("Tidak ada file.")
    if len(dfs) == 1:
        return dfs[0]
    # jika kolom sama -> concat
    cols = [tuple(d.columns) for d in dfs]
    if len(set(cols)) == 1:
        return pd.concat(dfs, ignore_index=True)
    # cari kolom common
    common = set(dfs[0].columns)
    for d in dfs[1:]:
        common &= set(d.columns)
    if common:
        key = sorted(common)[0]
        out = dfs[0]
        for d in dfs[1:]:
            out = out.merge(d, on=key, how="inner", suffixes=("", "_y"))
        return out
    return dfs[0]

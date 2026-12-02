"""Interpretasi dinamis untuk setiap visualisasi Netflix."""
from __future__ import annotations

import pandas as pd

from .formatting import fmt_id


def _kosong():
    return "Data tidak cukup untuk interpretasi pada filter ini."


def donut_type(df: pd.DataFrame) -> str:
    if df.empty or "type" not in df.columns:
        return _kosong()
    vc = df["type"].value_counts()
    total = len(df)
    top = vc.index[0]
    pct = vc.iloc[0] / total * 100
    return f"Sebagian besar judul adalah **{top}** ({fmt_id(pct, 1)}%, {fmt_id(vc.iloc[0])} dari {fmt_id(total)} judul)."


def additions_timeline(df: pd.DataFrame, freq: str = "M") -> str:
    if df.empty or "date_added" not in df.columns:
        return _kosong()
    d = df.dropna(subset=["date_added"]).copy()
    if d.empty:
        return _kosong()
    d["_p"] = d["date_added"].dt.to_period(freq)
    counts = d.groupby("_p").size()
    puncak = counts.idxmax()
    label = str(puncak)
    return f"Penambahan tertinggi terjadi pada **{label}** dengan **{fmt_id(int(counts.max()))} judul**. Total periode tercatat: {fmt_id(len(counts))}."


def top_list(df: pd.DataFrame, list_col: str, label: str) -> str:
    if df.empty or list_col not in df.columns:
        return _kosong()
    exploded = df[[list_col]].explode(list_col)
    exploded[list_col] = exploded[list_col].astype(str).str.strip()
    exploded = exploded[exploded[list_col].ne("") & exploded[list_col].ne("nan")]
    if exploded.empty:
        return _kosong()
    vc = exploded[list_col].value_counts()
    top = vc.index[0]
    return f"{label} teratas adalah **{top}** dengan **{fmt_id(int(vc.iloc[0]))} judul**. Peringkat kedua: **{vc.index[1]}** ({fmt_id(int(vc.iloc[1]))})" if len(vc) > 1 else f"{label} teratas adalah **{top}** dengan **{fmt_id(int(vc.iloc[0]))} judul**."


def top_directors(df: pd.DataFrame) -> str:
    return top_list(df, "director_list", "Sutradara")


def top_cast(df: pd.DataFrame) -> str:
    return top_list(df, "cast_list", "Pemeran")


def cumulative(df: pd.DataFrame) -> str:
    if df.empty or "date_added" not in df.columns:
        return _kosong()
    d = df.dropna(subset=["date_added"])
    if d.empty:
        return _kosong()
    return f"Katalog bertambah dari **{d['date_added'].min():%d %b %Y}** hingga **{d['date_added'].max():%d %b %Y}**, total **{fmt_id(len(d))} judul** pada rentang filter."


def seasonality(df: pd.DataFrame) -> str:
    if df.empty or "date_added" not in df.columns:
        return _kosong()
    d = df.dropna(subset=["date_added"])
    if d.empty:
        return _kosong()
    m = d["date_added"].dt.month.value_counts()
    nama = ["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"]
    top_m = int(m.idxmax())
    return f"Bulan dengan penambahan terbanyak adalah **{nama[top_m-1]}** ({fmt_id(int(m.max()))} judul), menunjukkan pola seasonality rilis/penambahan."


def release_hist(df: pd.DataFrame) -> str:
    if df.empty or "release_year" not in df.columns:
        return _kosong()
    d = df["release_year"].dropna()
    if d.empty:
        return _kosong()
    mode_year = int(d.mode().iloc[0])
    return f"Tahun rilis paling umum adalah **{mode_year}**. Rentang rilis: **{int(d.min())}–{int(d.max())}**, median **{int(d.median())}**."


def duration_hist(df: pd.DataFrame) -> str:
    d = df[df.get("type", "").astype(str).str.lower().eq("movie")]["duration_min"].dropna() if "duration_min" in df.columns else pd.Series(dtype=float)
    if d.empty:
        return _kosong()
    return f"Durasi film rata-rata **{fmt_id(d.mean(), 1)} menit** (median {fmt_id(d.median(), 0)} menit), rentang {fmt_id(d.min(), 0)}–{fmt_id(d.max(), 0)} menit."


def duration_box(df: pd.DataFrame) -> str:
    d = df[df.get("type", "").astype(str).str.lower().eq("movie")].dropna(subset=["duration_min", "rating"]) if {"duration_min","rating"}.issubset(df.columns) else pd.DataFrame()
    if d.empty:
        return _kosong()
    med = d.groupby("rating")["duration_min"].median().sort_values(ascending=False)
    return f"Rating dengan durasi median tertinggi adalah **{med.index[0]}** ({fmt_id(med.iloc[0], 0)} menit). Distribusi menunjukkan variasi durasi antar rating."


def duration_violin(df: pd.DataFrame) -> str:
    d = df[df.get("type", "").astype(str).str.lower().eq("movie")]["duration_min"].dropna() if "duration_min" in df.columns else pd.Series(dtype=float)
    if d.empty:
        return _kosong()
    q1, q3 = d.quantile(0.25), d.quantile(0.75)
    return f"Sebaran durasi film terkonsentrasi di IQR **{fmt_id(q1, 0)}–{fmt_id(q3, 0)} menit**. Outlier menunjukkan ada film sangat pendek/panjang."


def seasons_bar(df: pd.DataFrame) -> str:
    d = df[df.get("type", "").astype(str).str.lower().ne("movie")]["seasons"].dropna() if "seasons" in df.columns else pd.Series(dtype=float)
    if d.empty:
        return _kosong()
    vc = d.astype(int).value_counts()
    return f"Sebagian besar TV Show memiliki **{int(vc.idxmax())} season** ({fmt_id(int(vc.max()))} judul). Jumlah season maksimum: {int(d.max())}."


def rating_pie(df: pd.DataFrame) -> str:
    if df.empty or "rating" not in df.columns:
        return _kosong()
    vc = df["rating"].value_counts()
    if vc.empty:
        return _kosong()
    pct = vc.iloc[0] / vc.sum() * 100
    return f"Rating paling dominan adalah **{vc.index[0]}** ({fmt_id(pct, 1)}%). Ini menggambarkan target audiens utama pada data terfilter."


def rating_heatmap(df: pd.DataFrame) -> str:
    if df.empty or not {"type", "rating"}.issubset(df.columns):
        return _kosong()
    ct = pd.crosstab(df["type"], df["rating"])
    if ct.empty:
        return _kosong()
    max_val = ct.values.max()
    idx = list(zip(*np_where(ct.values == max_val)))[0] if max_val else (0,0)
    # find manually
    best_t, best_r, best_v = None, None, -1
    for t in ct.index:
        for r in ct.columns:
            v = ct.loc[t, r]
            if v > best_v:
                best_t, best_r, best_v = t, r, v
    return f"Kombinasi terbanyak adalah **{best_t} - {best_r}** ({fmt_id(int(best_v))} judul), menunjukkan konsentrasi rating per tipe konten."


def np_where(cond):
    import numpy as np
    return np.where(cond)


def release_vs_added(df: pd.DataFrame) -> str:
    d = df.dropna(subset=["release_year", "year_added"]) if {"release_year","year_added"}.issubset(df.columns) else pd.DataFrame()
    if d.empty:
        return _kosong()
    same = (d["release_year"] == d["year_added"]).mean() * 100
    return f"**{fmt_id(same, 1)}%** judul ditambahkan pada tahun rilis yang sama. Titik jauh dari diagonal menunjukkan konten katalog lama yang ditambahkan belakangan."


def treemap_genre(df: pd.DataFrame) -> str:
    return top_list(df, "listed_in_list", "Genre")


def sunburst_type_genre(df: pd.DataFrame) -> str:
    if df.empty or "type" not in df.columns or "listed_in_list" not in df.columns:
        return _kosong()
    return "Sunburst menunjukkan komposisi genre di dalam tiap tipe konten; area lebih besar berarti genre lebih dominan pada tipe tersebut."


def genre_cooccurrence(df: pd.DataFrame) -> str:
    if df.empty or "listed_in_list" not in df.columns:
        return _kosong()
    return "Heatmap ko-okurensi menunjukkan pasangan genre yang sering muncul bersama pada judul yang sama; nilai tinggi menandakan kombinasi genre umum."


def choropleth(df: pd.DataFrame) -> str:
    return top_list(df, "country_list", "Negara")


def top_longest(df: pd.DataFrame) -> str:
    d = df[df.get("type", "").astype(str).str.lower().eq("movie")].dropna(subset=["duration_min", "title"]) if {"duration_min","title"}.issubset(df.columns) else pd.DataFrame()
    if d.empty:
        return _kosong()
    top = d.loc[d["duration_min"].idxmax()]
    return f"Film terpanjang pada filter ini adalah **{top['title']}** ({fmt_id(top['duration_min'], 0)} menit)."


def top_rating_bar(df: pd.DataFrame) -> str:
    if df.empty or "rating" not in df.columns:
        return _kosong()
    vc = df["rating"].value_counts()
    if vc.empty:
        return _kosong()
    return f"Rating paling sering muncul adalah **{vc.index[0]}** ({fmt_id(int(vc.iloc[0]))} judul), diikuti **{vc.index[1] if len(vc)>1 else '-'}**."
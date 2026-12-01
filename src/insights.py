"""Teks insight otomatis."""
from __future__ import annotations

import pandas as pd

from .formatting import fmt_id


def _md_list(baris: list[str]) -> list[str]:
    return baris


def netflix_overview(df: pd.DataFrame, df_full: pd.DataFrame) -> list[str]:
    if df.empty:
        return ["Tidak ada data pada filter ini."]
    total = len(df)
    n_movie = int((df["type"].astype(str).str.lower() == "movie").sum()) if "type" in df.columns else 0
    n_show = total - n_movie
    negara = 0
    if "country_list" in df.columns:
        negara = len({c for lst in df["country_list"] for c in (lst if isinstance(lst, list) else [])})
    genre = 0
    if "listed_in_list" in df.columns:
        genre = len({g for lst in df["listed_in_list"] for g in (lst if isinstance(lst, list) else [])})
    rilis_min = int(df["release_year"].min()) if "release_year" in df.columns and df["release_year"].notna().any() else None
    rilis_max = int(df["release_year"].max()) if "release_year" in df.columns and df["release_year"].notna().any() else None
    baris = [
        f"Menampilkan **{fmt_id(total)} judul** ({fmt_id(n_movie)} Movie, {fmt_id(n_show)} TV Show).",
        f"Mencakup **{fmt_id(negara)} negara** dan **{fmt_id(genre)} genre**.",
    ]
    if rilis_min and rilis_max:
        baris.append(f"Rentang tahun rilis: **{rilis_min} – {rilis_max}**.")
    if "date_added" in df.columns and df["date_added"].notna().any():
        baris.append(f"Penambahan terakhir: **{df['date_added'].max():%d %b %Y}**.")
    # top genre
    if "listed_in_list" in df.columns:
        from collections import Counter
        c = Counter(g for lst in df["listed_in_list"] for g in (lst if isinstance(lst, list) else []))
        if c:
            g, n = c.most_common(1)[0]
            baris.append(f"Genre paling sering: **{g}** ({fmt_id(n)} judul).")
    return baris


def netflix_insights_filter(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return ["Tidak ada data."]
    baris = netflix_overview(df, df)
    # top country
    if "country_list" in df.columns:
        from collections import Counter
        c = Counter(ct for lst in df["country_list"] for ct in (lst if isinstance(lst, list) else []))
        if c:
            ct, n = c.most_common(1)[0]
            baris.append(f"Negara paling banyak: **{ct}** ({fmt_id(n)} judul).")
    # durasi rata-rata film
    if "duration_min" in df.columns:
        d = df["duration_min"].dropna()
        if not d.empty:
            baris.append(f"Durasi film rata-rata: **{d.mean():.0f} menit** (min {d.min():.0f}, max {d.max():.0f}).")
    # rating terbanyak
    if "rating" in df.columns and df["rating"].notna().any():
        r = df["rating"].value_counts().idxmax()
        baris.append(f"Rating paling umum: **{r}**.")
    return baris


def generic_overview(df: pd.DataFrame, schema: dict) -> list[str]:
    if df.empty:
        return ["Tidak ada data pada filter ini."]
    baris = [f"Menampilkan **{fmt_id(len(df))} baris** dan **{df.shape[1]} kolom**."]
    if schema.get("primary_date"):
        col = schema["primary_date"]
        d = df[col].dropna()
        if not d.empty:
            baris.append(f"Rentang {col}: **{d.min():%d %b %Y} – {d.max():%d %b %Y}**.")
    # missing
    miss = df.isna().sum()
    total_miss = int(miss.sum())
    if total_miss:
        baris.append(f"Total nilai kosong: **{fmt_id(total_miss)}** (kolom terbanyak: {miss.idxmax()}).")
    else:
        baris.append("Tidak ada nilai kosong.")
    # numerik
    nums = schema.get("numeric_cols", [])
    if nums:
        baris.append(f"Kolom numerik: **{len(nums)}** ({', '.join(nums[:6])}{'...' if len(nums)>6 else ''}).")
    cats = schema.get("categorical_cols", [])
    if cats:
        baris.append(f"Kolom kategorikal: **{len(cats)}**.")
    return baris


def generic_insights(df: pd.DataFrame, schema: dict) -> list[str]:
    if df.empty:
        return ["Tidak ada data."]
    baris = generic_overview(df, schema)
    nums = [c for c in schema.get("numeric_cols", []) if c in df.columns]
    # korelasi terkuat
    if len(nums) >= 2:
        corr = df[nums].corr(numeric_only=True)
        # ambil pasangan terkuat (selain diagonal)
        best = None
        for i in range(len(corr.columns)):
            for j in range(i + 1, len(corr.columns)):
                v = corr.iloc[i, j]
                if pd.isna(v):
                    continue
                if best is None or abs(v) > abs(best[2]):
                    best = (corr.columns[i], corr.columns[j], v)
        if best:
            baris.append(f"Korelasi terkuat: **{best[0]}** vs **{best[1]}** (r = {best[2]:.2f}).")
    # top kategori
    cats = [c for c in schema.get("categorical_cols", []) if c in df.columns]
    if cats:
        c = cats[0]
        vc = df[c].value_counts()
        if not vc.empty:
            baris.append(f"Kategori terbanyak pada `{c}`: **{vc.index[0]}** ({fmt_id(vc.iloc[0])}).")
    # outlier IQR pada kolom numerik pertama
    if nums:
        col = nums[0]
        s = df[col].dropna()
        if len(s) >= 10:
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            out = ((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()
            baris.append(f"Outlier (IQR) pada `{col}`: **{fmt_id(int(out))}** baris.")
    return baris

"""Fungsi pembuat grafik Plotly (Netflix + generik)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import LAYOUT_PLOT, PALET_KATEGORI, WARNA
from .data import top_explode
from .formatting import fmt_id

LEGEND_ATAS = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)


def _empty(fig_title: str = "Tidak ada data") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=fig_title, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(size=14, color="#808080"))
    fig.update_layout(**LAYOUT_PLOT, height=320, title=fig_title)
    return fig


def _apply(fig: go.Figure, title: str = "", height: int = 420) -> go.Figure:
    fig.update_layout(**LAYOUT_PLOT, title=title, height=height, legend=LEGEND_ATAS)
    return fig


# ---------- Netflix ----------
def netflix_type_donut(df: pd.DataFrame) -> go.Figure:
    if df.empty or "type" not in df.columns:
        return _empty()
    counts = df["type"].value_counts()
    fig = go.Figure(go.Pie(
        labels=counts.index, values=counts.values, hole=0.6, sort=False,
        marker=dict(colors=[WARNA["movie"], WARNA["tvshow"]], line=dict(color="#141414", width=2)),
        textinfo="label+percent+value", textfont=dict(color="#141414"),
        hovertemplate="%{label}: %{value} judul (%{percent})<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{fmt_id(len(df))}</b><br>judul", x=0.5, y=0.5, showarrow=False, font=dict(size=16, color="#F5F5F1"))
    return _apply(fig, "Komposisi Movie vs TV Show", 380)


def netflix_additions_timeline(df: pd.DataFrame, freq: str = "M") -> go.Figure:
    if df.empty or "date_added" not in df.columns:
        return _empty()
    d = df.dropna(subset=["date_added"]).copy()
    if d.empty:
        return _empty()
    d["_p"] = d["date_added"].dt.to_period(freq)
    grp = d.groupby(["_p", "type"]).size().reset_index(name="jumlah")
    pivot = grp.pivot(index="_p", columns="type", values="jumlah").fillna(0)
    fig = go.Figure()
    for col, color in [("Movie", WARNA["movie"]), ("TV Show", WARNA["tvshow"])]:
        if col in pivot.columns:
            fig.add_trace(go.Scatter(
                x=pivot.index.astype(str), y=pivot[col], name=col, mode="lines",
                stackgroup="satu", fillcolor=color, line=dict(width=0.5, color=color),
                hovertemplate="%{x}: %{y} judul<extra></extra>",
            ))
    fig.update_xaxes(tickangle=-45)
    return _apply(fig, "Penambahan judul ke Netflix per bulan", 420)


def netflix_top_list(df: pd.DataFrame, list_col: str, top_n: int = 15, title: str = "") -> go.Figure:
    counts = top_explode(df, list_col, top_n)
    if counts.empty:
        return _empty()
    counts = counts.sort_values("jumlah")
    fig = go.Figure(go.Bar(
        x=counts["jumlah"], y=counts["item"], orientation="h",
        marker=dict(color=counts["jumlah"], colorscale=[[0, "#2A2A2A"], [1, WARNA["aksen"]]], showscale=False),
        text=counts["jumlah"], textposition="outside",
        hovertemplate="%{y}: %{x} judul<extra></extra>",
    ))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    return _apply(fig, title or f"Top {top_n}", 440)


def netflix_top_directors(df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    counts = top_explode(df, "director_list", top_n)
    if counts.empty:
        return _empty()
    counts = counts.sort_values("jumlah")
    fig = go.Figure(go.Bar(
        x=counts["jumlah"], y=counts["item"], orientation="h",
        marker_color=WARNA["aksen"],
        text=counts["jumlah"], textposition="outside",
        hovertemplate="%{y}: %{x} judul<extra></extra>",
    ))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    return _apply(fig, f"Top {top_n} sutradara (jumlah judul)", 440)


def netflix_duration_hist(df: pd.DataFrame) -> go.Figure:
    if df.empty or "duration_min" not in df.columns:
        return _empty()
    d = df[df["type"].astype(str).str.lower().eq("movie")]["duration_min"].dropna()
    if d.empty:
        return _empty()
    fig = go.Figure(go.Histogram(
        x=d, nbinsx=30, marker_color=WARNA["aksen"], opacity=0.85,
        hovertemplate="Durasi %{x} menit: %{y} film<extra></extra>",
    ))
    fig.add_vline(x=d.mean(), line_dash="dash", line_color=WARNA["highlight"],
                  annotation_text=f"Rata-rata {d.mean():.0f} menit")
    return _apply(fig, "Distribusi durasi film (menit)", 380)


def netflix_seasons_bar(df: pd.DataFrame) -> go.Figure:
    if df.empty or "seasons" not in df.columns:
        return _empty()
    d = df[df["type"].astype(str).str.lower().ne("movie")]["seasons"].dropna()
    if d.empty:
        return _empty()
    counts = d.astype(int).value_counts().sort_index()
    fig = go.Figure(go.Bar(
        x=counts.index.astype(str), y=counts.values, marker_color=WARNA["tvshow"],
        text=counts.values, textposition="outside",
        hovertemplate="%{x} season: %{y} show<extra></extra>",
    ))
    return _apply(fig, "Distribusi jumlah season (TV Show)", 380)


def netflix_rating_heatmap(df: pd.DataFrame) -> go.Figure:
    if df.empty or not {"type", "rating"}.issubset(df.columns):
        return _empty()
    ct = pd.crosstab(df["type"], df["rating"])
    fig = go.Figure(go.Heatmap(
        z=ct.values, x=ct.columns, y=ct.index,
        colorscale=[[0, "#1F1F1F"], [1, WARNA["aksen"]]],
        text=ct.values, texttemplate="%{text}",
        hovertemplate="Tipe %{y} · Rating %{x}: %{z}<extra></extra>",
    ))
    return _apply(fig, "Heatmap tipe × rating", 380)


def netflix_release_vs_added(df: pd.DataFrame) -> go.Figure:
    if df.empty or not {"release_year", "year_added"}.issubset(df.columns):
        return _empty()
    d = df.dropna(subset=["release_year", "year_added"]).copy()
    if d.empty:
        return _empty()
    if len(d) > 2000:
        d = d.sample(2000, random_state=42)
    fig = px.scatter(
        d, x="release_year", y="year_added", color="type",
        color_discrete_map={"Movie": WARNA["movie"], "TV Show": WARNA["tvshow"]},
        opacity=0.6,
        labels={"release_year": "Tahun rilis", "year_added": "Tahun ditambahkan"},
    )
    fig.update_traces(marker=dict(size=6))
    return _apply(fig, "Tahun rilis vs tahun ditambahkan", 420)


# ---------- Generik ----------
def generic_time_series(df: pd.DataFrame, date_col: str, value_col: str | None, freq: str = "M") -> go.Figure:
    if df.empty or date_col not in df.columns:
        return _empty()
    d = df.dropna(subset=[date_col]).copy()
    if d.empty:
        return _empty()
    d["_p"] = d[date_col].dt.to_period(freq).astype(str)
    if value_col and value_col in d.columns and pd.api.types.is_numeric_dtype(d[value_col]):
        agg = d.groupby("_p")[value_col].sum().reset_index()
        fig = go.Figure(go.Scatter(x=agg["_p"], y=agg[value_col], mode="lines+markers", line=dict(color=WARNA["aksen"], width=2.5)))
        fig.update_xaxes(tickangle=-45)
        return _apply(fig, f"{value_col} per periode ({freq})", 400)
    counts = d.groupby("_p").size().reset_index(name="jumlah")
    fig = go.Figure(go.Bar(x=counts["_p"], y=counts["jumlah"], marker_color=WARNA["aksen"]))
    fig.update_xaxes(tickangle=-45)
    return _apply(fig, f"Jumlah baris per periode ({freq})", 400)


def generic_top_category(df: pd.DataFrame, cat_col: str, measure_col: str | None, agg: str = "count", top_n: int = 15) -> go.Figure:
    if df.empty or cat_col not in df.columns:
        return _empty()
    if measure_col and measure_col in df.columns and pd.api.types.is_numeric_dtype(df[measure_col]):
        if agg == "sum":
            s = df.groupby(cat_col)[measure_col].sum()
        elif agg == "mean":
            s = df.groupby(cat_col)[measure_col].mean()
        else:
            s = df.groupby(cat_col)[measure_col].count()
    else:
        s = df[cat_col].value_counts()
    s = s.sort_values(ascending=False).head(top_n).sort_values()
    fig = go.Figure(go.Bar(
        x=s.values, y=s.index.astype(str), orientation="h", marker_color=WARNA["aksen"],
        text=[fmt_id(v, 1) if isinstance(v, float) else fmt_id(v) for v in s.values],
        textposition="outside",
    ))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    return _apply(fig, f"Top {top_n}: {cat_col}", 420)


def generic_distribution(df: pd.DataFrame, num_col: str) -> go.Figure:
    if df.empty or num_col not in df.columns:
        return _empty()
    d = df[num_col].dropna()
    if d.empty:
        return _empty()
    fig = go.Figure(go.Histogram(x=d, nbinsx=30, marker_color=WARNA["aksen"], opacity=0.85))
    fig.add_vline(x=d.mean(), line_dash="dash", line_color=WARNA["highlight"], annotation_text=f"mean {d.mean():.2f}")
    return _apply(fig, f"Distribusi {num_col}", 380)


def generic_scatter(df: pd.DataFrame, x: str, y: str, color: str | None = None) -> go.Figure:
    if df.empty or x not in df.columns or y not in df.columns:
        return _empty()
    d = df[[x, y] + ([color] if color else [])].dropna()
    if d.empty:
        return _empty()
    if len(d) > 2000:
        d = d.sample(2000, random_state=42)
    fig = px.scatter(d, x=x, y=y, color=color, color_discrete_sequence=PALET_KATEGORI, opacity=0.65)
    fig.update_traces(marker=dict(size=6))
    return _apply(fig, f"{y} vs {x}", 420)


def generic_correlation_heatmap(df: pd.DataFrame, numeric_cols: list[str]) -> go.Figure:
    cols = [c for c in numeric_cols if c in df.columns]
    if len(cols) < 2:
        return _empty("Butuh >=2 kolom numerik")
    corr = df[cols].corr(numeric_only=True)
    fig = go.Figure(go.Heatmap(
        z=corr.values, x=corr.columns, y=corr.index,
        colorscale="RdBu", zmin=-1, zmax=1, text=corr.round(2).values, texttemplate="%{text}",
        hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>",
    ))
    return _apply(fig, "Korelasi antar kolom numerik", 440)


def generic_missing_bar(missing: pd.Series) -> go.Figure:
    if missing is None or missing.empty:
        return _empty()
    m = missing[missing > 0].sort_values(ascending=True)
    if m.empty:
        return _empty("Tidak ada nilai kosong")
    fig = go.Figure(go.Bar(x=m.values, y=m.index.astype(str), orientation="h", marker_color=WARNA["aksen"]))
    return _apply(fig, "Nilai kosong per kolom", max(300, 20 * len(m)))


# ---------- Netflix tambahan ----------
def netflix_country_choropleth(df: pd.DataFrame) -> go.Figure:
    counts = top_explode(df, "country_list", 200)
    if counts.empty:
        return _empty()
    fig = px.choropleth(
        counts, locations="item", locationmode="country names", color="jumlah",
        color_continuous_scale=[[0, "#1F1F1F"], [1, WARNA["aksen"]]],
        labels={"jumlah": "Judul", "item": "Negara"},
    )
    fig.update_layout(**LAYOUT_PLOT, title="Peta jumlah judul per negara", height=460, coloraxis_colorbar=dict(title="Judul"))
    return fig


def netflix_treemap_genre(df: pd.DataFrame) -> go.Figure:
    counts = top_explode(df, "listed_in_list", 30)
    if counts.empty:
        return _empty()
    fig = px.treemap(counts, path=["item"], values="jumlah", color="jumlah",
                      color_continuous_scale=[[0, "#2A2A2A"], [1, WARNA["aksen"]]])
    fig.update_layout(**LAYOUT_PLOT, title="Treemap genre", height=420)
    return fig


def netflix_sunburst_type_genre(df: pd.DataFrame) -> go.Figure:
    if df.empty or not {"type", "listed_in_list"}.issubset(df.columns):
        return _empty()
    rows = []
    for _, r in df.iterrows():
        for g in (r["listed_in_list"] if isinstance(r["listed_in_list"], list) else []):
            rows.append({"type": r["type"], "genre": g})
    if not rows:
        return _empty()
    d = pd.DataFrame(rows)
    counts = d.groupby(["type", "genre"]).size().reset_index(name="jumlah")
    fig = px.sunburst(counts, path=["type", "genre"], values="jumlah", color="jumlah",
                      color_continuous_scale=[[0, "#2A2A2A"], [1, WARNA["aksen"]]])
    fig.update_layout(**LAYOUT_PLOT, title="Sunburst tipe -> genre", height=460)
    return fig


def netflix_duration_box(df: pd.DataFrame) -> go.Figure:
    if df.empty or "duration_min" not in df.columns:
        return _empty()
    d = df[df["type"].astype(str).str.lower().eq("movie")].dropna(subset=["duration_min", "rating"])
    if d.empty:
        return _empty()
    fig = px.box(d, x="rating", y="duration_min", color="rating", color_discrete_sequence=PALET_KATEGORI)
    fig.update_layout(**LAYOUT_PLOT, title="Boxplot durasi film per rating", height=400, showlegend=False)
    fig.update_xaxes(tickangle=-45)
    return fig


def netflix_duration_violin(df: pd.DataFrame) -> go.Figure:
    if df.empty or "duration_min" not in df.columns:
        return _empty()
    d = df[df["type"].astype(str).str.lower().eq("movie")].dropna(subset=["duration_min"])
    if d.empty:
        return _empty()
    fig = px.violin(d, y="duration_min", box=True, points="outliers", color_discrete_sequence=[WARNA["aksen"]])
    fig.update_layout(**LAYOUT_PLOT, title="Violin durasi film", height=380)
    return fig


def netflix_release_hist(df: pd.DataFrame) -> go.Figure:
    if df.empty or "release_year" not in df.columns:
        return _empty()
    d = df["release_year"].dropna()
    if d.empty:
        return _empty()
    fig = go.Figure(go.Histogram(x=d, nbinsx=30, marker_color=WARNA["aksen"], opacity=0.85))
    fig.update_layout(**LAYOUT_PLOT, title="Distribusi tahun rilis", height=380)
    return fig


def netflix_top_cast(df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    counts = top_explode(df, "cast_list", top_n)
    if counts.empty:
        return _empty()
    counts = counts.sort_values("jumlah")
    fig = go.Figure(go.Bar(x=counts["jumlah"], y=counts["item"], orientation="h", marker_color=WARNA["aksen"],
                           text=counts["jumlah"], textposition="outside"))
    fig.update_layout(**LAYOUT_PLOT, title=f"Top {top_n} pemeran", height=440, yaxis=dict(autorange="reversed"))
    return fig


def netflix_genre_cooccurrence(df: pd.DataFrame, top_n: int = 12) -> go.Figure:
    genres = top_explode(df, "listed_in_list", top_n)["item"].tolist()
    if len(genres) < 2:
        return _empty()
    # build co-occurrence
    mat = pd.DataFrame(0, index=genres, columns=genres)
    for lst in df.get("listed_in_list", []):
        if not isinstance(lst, list):
            continue
        g = [x for x in lst if x in genres]
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                mat.loc[g[i], g[j]] += 1
                mat.loc[g[j], g[i]] += 1
    fig = go.Figure(go.Heatmap(z=mat.values, x=mat.columns, y=mat.index,
                                colorscale=[[0, "#1F1F1F"], [1, WARNA["aksen"]]],
                                text=mat.values, texttemplate="%{text}"))
    fig.update_layout(**LAYOUT_PLOT, title="Ko-okurensi genre (top)", height=460)
    return fig


def netflix_cumulative_additions(df: pd.DataFrame) -> go.Figure:
    if df.empty or "date_added" not in df.columns:
        return _empty()
    d = df.dropna(subset=["date_added"]).sort_values("date_added")
    if d.empty:
        return _empty()
    d = d.copy()
    d["cum"] = range(1, len(d) + 1)
    fig = go.Figure(go.Scatter(x=d["date_added"], y=d["cum"], mode="lines", line=dict(color=WARNA["aksen"], width=2.5)))
    fig.update_layout(**LAYOUT_PLOT, title="Kumulatif penambahan judul", height=380, xaxis_title="Tanggal", yaxis_title="Jumlah kumulatif")
    return fig


def netflix_seasonality(df: pd.DataFrame) -> go.Figure:
    if df.empty or "date_added" not in df.columns:
        return _empty()
    d = df.dropna(subset=["date_added"])
    if d.empty:
        return _empty()
    counts = d["date_added"].dt.month.value_counts().sort_index()
    nama_bulan = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    fig = go.Figure(go.Bar(x=[nama_bulan[m - 1] for m in counts.index], y=counts.values, marker_color=WARNA["aksen"]))
    fig.update_layout(**LAYOUT_PLOT, title="Seasonality penambahan per bulan", height=380)
    return fig


def netflix_top_longest(df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    if df.empty or "duration_min" not in df.columns:
        return _empty()
    d = df[df["type"].astype(str).str.lower().eq("movie")].dropna(subset=["duration_min", "title"]).nlargest(top_n, "duration_min")
    if d.empty:
        return _empty()
    d = d.sort_values("duration_min")
    fig = go.Figure(go.Bar(x=d["duration_min"], y=d["title"], orientation="h", marker_color=WARNA["aksen"],
                           text=d["duration_min"].astype(int).astype(str) + " min", textposition="outside"))
    fig.update_layout(**LAYOUT_PLOT, title=f"Top {top_n} film terpanjang", height=420, yaxis=dict(autorange="reversed"))
    return fig


def netflix_rating_pie(df: pd.DataFrame) -> go.Figure:
    if df.empty or "rating" not in df.columns:
        return _empty()
    counts = df["rating"].value_counts().head(12)
    if counts.empty:
        return _empty()
    fig = px.pie(values=counts.values, names=counts.index, hole=0.45, color_discrete_sequence=PALET_KATEGORI)
    fig.update_layout(**LAYOUT_PLOT, title="Distribusi rating", height=400)
    return fig


# ---------- Generik tambahan ----------
def generic_multi_timeseries(df: pd.DataFrame, date_col: str, value_cols: list[str], freq: str = "M") -> go.Figure:
    if df.empty or date_col not in df.columns or not value_cols:
        return _empty()
    d = df.dropna(subset=[date_col]).copy()
    if d.empty:
        return _empty()
    d["_p"] = d[date_col].dt.to_period(freq).astype(str)
    fig = go.Figure()
    for i, col in enumerate(value_cols):
        if col not in d.columns:
            continue
        agg = d.groupby("_p")[col].sum().reset_index()
        fig.add_trace(go.Scatter(x=agg["_p"], y=agg[col], mode="lines+markers", name=col,
                                 line=dict(color=PALET_KATEGORI[i % len(PALET_KATEGORI)], width=2)))
    fig.update_xaxes(tickangle=-45)
    return _apply(fig, "Multi-metrik per periode", 420)


def generic_rolling(df: pd.DataFrame, date_col: str, value_col: str, window: int = 7) -> go.Figure:
    if df.empty or date_col not in df.columns or value_col not in df.columns:
        return _empty()
    d = df.dropna(subset=[date_col, value_col]).sort_values(date_col).copy()
    if d.empty:
        return _empty()
    d["ma"] = d[value_col].rolling(window, min_periods=1).mean()
    d["std"] = d[value_col].rolling(window, min_periods=1).std()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d[date_col], y=d[value_col], mode="lines", name=value_col, line=dict(color=WARNA["netral"], width=1), opacity=0.5))
    fig.add_trace(go.Scatter(x=d[date_col], y=d["ma"], mode="lines", name=f"MA{window}", line=dict(color=WARNA["aksen"], width=2.5)))
    fig.add_trace(go.Scatter(x=d[date_col], y=d["ma"] + d["std"], mode="lines", line=dict(width=0), showlegend=False))
    fig.add_trace(go.Scatter(x=d[date_col], y=d["ma"] - d["std"], mode="lines", fill="tonexty", fillcolor="rgba(229,9,20,0.15)", line=dict(width=0), name="±1 std"))
    fig.update_layout(**LAYOUT_PLOT, title=f"Rolling mean ± std ({value_col})", height=400)
    return fig


def generic_choropleth(df: pd.DataFrame) -> go.Figure:
    # cari kolom negara
    country_col = None
    for c in df.columns:
        if "country" in c.lower() or "negara" in c.lower():
            country_col = c
            break
    if country_col is None:
        return _empty("Tidak ada kolom negara")
    counts = df[country_col].astype(str).str.split(",").explode().str.strip().value_counts().reset_index()
    counts.columns = ["country", "jumlah"]
    counts = counts[counts["country"].ne("") & counts["country"].ne("nan")]
    if counts.empty:
        return _empty()
    fig = px.choropleth(counts, locations="country", locationmode="country names", color="jumlah",
                        color_continuous_scale=[[0, "#1F1F1F"], [1, WARNA["aksen"]]])
    fig.update_layout(**LAYOUT_PLOT, title="Peta jumlah per negara", height=460)
    return fig


def generic_treemap(df: pd.DataFrame, cat_cols: list[str], value_col: str | None = None) -> go.Figure:
    if not cat_cols:
        return _empty()
    path = cat_cols[:2]
    if value_col and value_col in df.columns and pd.api.types.is_numeric_dtype(df[value_col]):
        agg = df.groupby(path)[value_col].sum().reset_index()
        fig = px.treemap(agg, path=path, values=value_col, color=value_col,
                         color_continuous_scale=[[0, "#2A2A2A"], [1, WARNA["aksen"]]])
    else:
        agg = df.groupby(path).size().reset_index(name="jumlah")
        fig = px.treemap(agg, path=path, values="jumlah", color="jumlah",
                         color_continuous_scale=[[0, "#2A2A2A"], [1, WARNA["aksen"]]])
    fig.update_layout(**LAYOUT_PLOT, title="Treemap kategori", height=420)
    return fig


def generic_sunburst(df: pd.DataFrame, cat_cols: list[str]) -> go.Figure:
    if len(cat_cols) < 2:
        return _empty("Butuh >=2 kolom kategorikal")
    path = cat_cols[:3]
    agg = df.groupby(path).size().reset_index(name="jumlah")
    fig = px.sunburst(agg, path=path, values="jumlah", color="jumlah",
                      color_continuous_scale=[[0, "#2A2A2A"], [1, WARNA["aksen"]]])
    fig.update_layout(**LAYOUT_PLOT, title="Sunburst kategori", height=460)
    return fig


def generic_scatter_matrix(df: pd.DataFrame, numeric_cols: list[str]) -> go.Figure:
    cols = [c for c in numeric_cols if c in df.columns][:6]
    if len(cols) < 2:
        return _empty("Butuh >=2 kolom numerik")
    d = df[cols].dropna()
    if len(d) > 1000:
        d = d.sample(1000, random_state=42)
    fig = px.scatter_matrix(d, dimensions=cols, color_discrete_sequence=[WARNA["aksen"]])
    fig.update_traces(diagonal_visible=False, marker=dict(size=4, opacity=0.5))
    fig.update_layout(**LAYOUT_PLOT, title="Scatter matrix", height=520)
    return fig


def generic_box_by_category(df: pd.DataFrame, num_col: str, cat_col: str) -> go.Figure:
    if df.empty or num_col not in df.columns or cat_col not in df.columns:
        return _empty()
    d = df[[num_col, cat_col]].dropna()
    if d.empty:
        return _empty()
    fig = px.box(d, x=cat_col, y=num_col, color=cat_col, color_discrete_sequence=PALET_KATEGORI)
    fig.update_layout(**LAYOUT_PLOT, title=f"Boxplot {num_col} per {cat_col}", height=400, showlegend=False)
    fig.update_xaxes(tickangle=-45)
    return fig


def generic_violin_by_category(df: pd.DataFrame, num_col: str, cat_col: str) -> go.Figure:
    if df.empty or num_col not in df.columns or cat_col not in df.columns:
        return _empty()
    d = df[[num_col, cat_col]].dropna()
    if d.empty:
        return _empty()
    fig = px.violin(d, x=cat_col, y=num_col, color=cat_col, box=True, points="outliers", color_discrete_sequence=PALET_KATEGORI)
    fig.update_layout(**LAYOUT_PLOT, title=f"Violin {num_col} per {cat_col}", height=400, showlegend=False)
    fig.update_xaxes(tickangle=-45)
    return fig


def generic_missing_heatmap(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty()
    miss = df.isna()
    if not miss.values.any():
        return _empty("Tidak ada nilai kosong")
    # sample rows
    d = miss
    if len(d) > 200:
        d = d.sample(200, random_state=42)
    fig = go.Figure(go.Heatmap(z=d.values.astype(int), x=d.columns, y=list(range(len(d))),
                                colorscale=[[0, "#1F1F1F"], [1, WARNA["aksen"]]], showscale=False))
    fig.update_layout(**LAYOUT_PLOT, title="Heatmap nilai kosong (sample 200 baris)", height=400, yaxis=dict(visible=False))
    return fig


def generic_outlier_box(df: pd.DataFrame, numeric_cols: list[str]) -> go.Figure:
    cols = [c for c in numeric_cols if c in df.columns][:8]
    if not cols:
        return _empty("Tidak ada kolom numerik")
    d = df[cols]
    fig = go.Figure()
    for i, c in enumerate(cols):
        fig.add_trace(go.Box(y=d[c], name=c, marker_color=PALET_KATEGORI[i % len(PALET_KATEGORI)]))
    fig.update_layout(**LAYOUT_PLOT, title="Boxplot outlier kolom numerik", height=420)
    return fig


def generic_autocorr(df: pd.DataFrame, date_col: str, value_col: str, max_lag: int = 30) -> go.Figure:
    if df.empty or date_col not in df.columns or value_col not in df.columns:
        return _empty()
    d = df.sort_values(date_col)[value_col].dropna()
    if len(d) < max_lag + 5:
        return _empty("Data terlalu pendek")
    acf = [d.autocorr(lag=lag) for lag in range(1, max_lag + 1)]
    fig = go.Figure(go.Bar(x=list(range(1, max_lag + 1)), y=acf, marker_color=WARNA["aksen"]))
    fig.add_hline(y=0, line_color=WARNA["netral"])
    fig.update_layout(**LAYOUT_PLOT, title=f"Autokorelasi {value_col}", height=380, xaxis_title="Lag", yaxis_title="Autocorr")
    return fig


def generic_distribution_all(df: pd.DataFrame, numeric_cols: list[str]) -> go.Figure:
    cols = [c for c in numeric_cols if c in df.columns][:6]
    if not cols:
        return _empty("Tidak ada kolom numerik")
    fig = make_subplots(rows=len(cols), cols=1, subplot_titles=cols)
    for i, c in enumerate(cols, start=1):
        fig.add_trace(go.Histogram(x=df[c].dropna(), marker_color=WARNA["aksen"], opacity=0.8, nbinsx=20), row=i, col=1)
    fig.update_layout(**LAYOUT_PLOT, title="Distribusi semua kolom numerik", height=180 * len(cols), showlegend=False)
    return fig


def generic_top_values(df: pd.DataFrame, cat_col: str, top_n: int = 15) -> go.Figure:
    if df.empty or cat_col not in df.columns:
        return _empty()
    counts = df[cat_col].astype(str).value_counts().head(top_n).sort_values()
    fig = go.Figure(go.Bar(x=counts.values, y=counts.index, orientation="h", marker_color=WARNA["aksen"],
                           text=counts.values, textposition="outside"))
    fig.update_layout(**LAYOUT_PLOT, title=f"Top nilai: {cat_col}", height=420, yaxis=dict(autorange="reversed"))
    return fig

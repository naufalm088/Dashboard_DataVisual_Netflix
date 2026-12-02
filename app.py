"""Dashboard interaktif Netflix Titles dengan interpretasi dinamis."""
import base64
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts, data, export, insights
from src import interpretations as interp
from src.config import BASE_DIR, LAYOUT_PLOT, PLOT_CONFIG, WARNA
from src.formatting import fmt_id

st.set_page_config(
    page_title="Dashboard Data Interaktif",
    page_icon="D",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Tema
if "theme" not in st.session_state:
    st.session_state["theme"] = "Gelap"
theme = st.session_state["theme"]

if theme == "Terang":
    BG, CARD, TEXT, SUB, BORDER = "#FFFFFF", "#F6F6F6", "#141414", "#555555", "#DDDDDD"
    HERO_GRAD = "linear-gradient(135deg, #FFFFFF 0%, #F2F2F2 60%, #FDECEA 100%)"
else:
    BG, CARD, TEXT, SUB, BORDER = "#141414", "#1F1F1F", "#F5F5F1", "#B3B3B3", "#2A2A2A"
    HERO_GRAD = "linear-gradient(135deg, #141414 0%, #1F1F1F 60%, #2A1212 100%)"

st.markdown(
    f"""
    <style>
    :root {{
        --app-bg: {BG};
        --app-card: {CARD};
        --app-text: {TEXT};
        --app-sub: {SUB};
        --app-border: {BORDER};
        --app-aksen: #E50914;
    }}
    .stApp, .main, section.main > div {{
        background-color: var(--app-bg) !important;
        color: var(--app-text) !important;
    }}
    .block-container {{padding-top: 1rem; padding-bottom: 2rem;}}
    .hero {{
        background: {HERO_GRAD};
        border: 1px solid var(--app-border);
        border-radius: 16px;
        padding: 1.2rem 1.6rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 14px rgba(0,0,0,0.15);
    }}
    .hero h1 {{margin: 0; font-size: 2rem; color: var(--app-text); font-weight: 800;}}
    .hero p {{margin: .3rem 0 0; color: var(--app-sub); font-size: 1rem;}}
    .stMetric {{
        background: var(--app-card);
        border: 1px solid var(--app-border);
        border-radius: 12px;
        padding: .7rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }}
    div[data-testid="stMetricValue"] {{color: var(--app-text) !important;}}
    div[data-testid="stMetricLabel"] {{color: var(--app-sub) !important;}}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 6px;
        background: var(--app-card);
        border-radius: 12px;
        padding: 6px;
        border: 1px solid var(--app-border);
    }}
    .stTabs [data-baseweb="tab"] {{
        background: transparent;
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 700;
        color: var(--app-sub);
        border: none;
    }}
    .stTabs [aria-selected="true"] {{
        background: var(--app-aksen) !important;
        color: #FFFFFF !important;
        border-radius: 8px;
    }}
    .stTabs [data-baseweb="tab"]:hover {{
        color: var(--app-aksen) !important;
    }}
    div[data-testid="stExpander"] {{
        background: var(--app-card);
        border: 1px solid var(--app-border);
        border-radius: 12px;
    }}
    div[data-testid="stDataFrame"] {{
        border: 1px solid var(--app-border);
        border-radius: 12px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

_chart_counter = 0


def tampil(fig, key=None):
    global _chart_counter
    if key is None:
        _chart_counter += 1
        key = f"chart_{_chart_counter}"
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG, key=key)


def kartu(fig, key=None):
    with st.container(border=True):
        tampil(fig, key=key)


def kartu_interp(fig, teks, key=None):
    with st.container(border=True):
        tampil(fig, key=key)
        st.markdown(f"**Interpretasi:** {teks}")


def kotak_insight(baris):
    isi = "\n".join(f"- {b}" for b in baris) if isinstance(baris, list) else baris
    with st.container(border=True):
        st.markdown(isi)


def _norm_date(val, default):
    if isinstance(val, (tuple, list)) and len(val) == 2:
        return val
    return default


@st.cache_data(show_spinner="Memuat data bawaan...")
def _load_default():
    return data.muat_lokal()


# ----------------------------- LOAD DATA -----------------------------
@st.cache_data(show_spinner="Memuat data Netflix...")
def _load_netflix():
    df = data.muat_lokal()
    return data.siapkan_data(df)

try:
    prepared = _load_netflix()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

# ----------------------------- HEADER -----------------------------
logo_path = BASE_DIR / "logonetflix.png"
logo_html = ""
if logo_path.exists():
    logo_b64 = base64.b64encode(logo_path.read_bytes()).decode("utf-8")
    logo_html = f'<img src="data:image/png;base64,{logo_b64}" alt="Logo" style="height:56px; width:auto; display:block;" />'
st.markdown(
    f'<div class="hero" style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">'
    f'{logo_html}'
    f'<div><h1>Dashboard Netflix Titles</h1><p>Analitik data visual Netflix dengan interpretasi dinamis</p></div>'
    f'</div>',
    unsafe_allow_html=True,
)

# ----------------------------- TOP FILTER (collapsible) -----------------------------
with st.expander("Filter dan Kontrol (klik untuk buka/tutup)", expanded=True):
    th1, th2 = st.columns([1, 3])
    with th1:
        new_theme = st.radio("Tema", ["Gelap", "Terang"], index=0 if st.session_state.get("theme", "Gelap") == "Gelap" else 1, horizontal=True, key="theme_radio")
        if new_theme != st.session_state.get("theme", "Gelap"):
            st.session_state["theme"] = new_theme
            st.rerun()
    with th2:
        if st.button("Reset filter", width="stretch"):
            for k in ["nf_type", "nf_year", "nf_rating", "nf_country", "nf_genre", "nf_search", "nf_date"]:
                if k in st.session_state:
                    del st.session_state[k]
            st.rerun()

    st.caption(f"Sumber: netflix_titles.csv | Baris: {fmt_id(len(prepared))} | Kolom: {prepared.shape[1]}")

    f1, f2, f3 = st.columns(3)
    with f1:
        types = sorted(prepared["type"].dropna().unique().tolist()) if "type" in prepared.columns else []
        sel_type = st.multiselect("Tipe", types, default=types, key="nf_type")
    with f2:
        if "release_year" in prepared.columns and prepared["release_year"].notna().any():
            ymin = int(prepared["release_year"].min())
            ymax = int(prepared["release_year"].max())
            year_range = st.slider("Tahun rilis", ymin, ymax, (ymin, ymax), key="nf_year")
        else:
            year_range = None
    with f3:
        ratings = sorted(prepared["rating"].dropna().unique().tolist()) if "rating" in prepared.columns else []
        sel_rating = st.multiselect("Rating", ratings, key="nf_rating")

    f4, f5, f6 = st.columns(3)
    with f4:
        countries = sorted({c for lst in prepared.get("country_list", []) for c in (lst if isinstance(lst, list) else [])})
        sel_country = st.multiselect("Negara", countries, key="nf_country")
    with f5:
        genres = sorted({g for lst in prepared.get("listed_in_list", []) for g in (lst if isinstance(lst, list) else [])})
        sel_genre = st.multiselect("Genre", genres, key="nf_genre")
    with f6:
        search = st.text_input("Cari judul/sutradara/cast", key="nf_search")

    date_range = None
    if "date_added" in prepared.columns and prepared["date_added"].notna().any():
        dmin = prepared["date_added"].min().date()
        dmax = prepared["date_added"].max().date()
        dr = st.date_input("Tanggal ditambahkan", value=(dmin, dmax), min_value=dmin, max_value=dmax, key="nf_date")
        date_range = _norm_date(dr, (dmin, dmax))

    pilihan = {
        "type": sel_type,
        "year_range": year_range,
        "date_range": date_range,
        "country": sel_country,
        "genre": sel_genre,
        "rating": sel_rating,
        "search": search,
    }
    filtered = data.filter_netflix(prepared, pilihan)
    st.caption(f"Hasil filter: {fmt_id(len(filtered))} baris")

if filtered.empty:
    st.warning("Tidak ada data untuk filter ini. Ubah filter di atas.")
    st.stop()

# ----------------------------- KPI -----------------------------
total = len(filtered)
n_movie = int((filtered["type"].astype(str).str.lower() == "movie").sum()) if "type" in filtered.columns else 0
n_show = total - n_movie
negara = len({c for lst in filtered.get("country_list", []) for c in (lst if isinstance(lst, list) else [])})
genre = len({g for lst in filtered.get("listed_in_list", []) for g in (lst if isinstance(lst, list) else [])})
dur = filtered["duration_min"].dropna() if "duration_min" in filtered.columns else pd.Series(dtype=float)
kpi = [
    ("Total judul", fmt_id(total), "hasil filter"),
    ("Movie", fmt_id(n_movie), f"{n_movie/total*100:.1f}%" if total else "-"),
    ("TV Show", fmt_id(n_show), f"{n_show/total*100:.1f}%" if total else "-"),
    ("Negara", fmt_id(negara), "asal produksi"),
    ("Genre", fmt_id(genre), "kategori"),
    ("Durasi film rata-rata", (f"{dur.mean():.0f} menit" if not dur.empty else "-"), "Movie"),
]

kpi_cols = st.columns(3)
for i, (judul, nilai, sub) in enumerate(kpi[:3]):
    with kpi_cols[i]:
        with st.container(border=True):
            st.metric(judul, nilai)
            st.caption(sub)
kpi_cols2 = st.columns(3)
for i, (judul, nilai, sub) in enumerate(kpi[3:]):
    with kpi_cols2[i]:
        with st.container(border=True):
            st.metric(judul, nilai)
            st.caption(sub)

# ----------------------------- TABS -----------------------------
tab_overview, tab_tren, tab_kat, tab_dist, tab_rel, tab_data, tab_insight, tab_export = st.tabs(
    ["Overview", "Tren", "Kategori", "Distribusi", "Relasi", "Data", "Insight", "Ekspor"]
)

chart_map = {}

with tab_overview:
    c1, c2 = st.columns(2)
    with c1:
        fig = charts.netflix_type_donut(filtered)
        kartu_interp(fig, interp.donut_type(filtered), key="ov_donut"); chart_map["netflix_type_donut"] = fig
    with c2:
        fig = charts.netflix_additions_timeline(filtered, "M")
        kartu_interp(fig, interp.additions_timeline(filtered, "M"), key="ov_timeline"); chart_map["netflix_additions_timeline"] = fig
    c3, c4 = st.columns(2)
    with c3:
        fig = charts.netflix_top_list(filtered, "listed_in_list", 12, "Top genre")
        kartu_interp(fig, interp.top_list(filtered, "listed_in_list", "Genre"), key="ov_genre"); chart_map["netflix_top_genre"] = fig
    with c4:
        fig = charts.netflix_top_list(filtered, "country_list", 12, "Top negara")
        kartu_interp(fig, interp.top_list(filtered, "country_list", "Negara"), key="ov_country"); chart_map["netflix_top_country"] = fig
    c5, c6 = st.columns(2)
    with c5:
        fig = charts.netflix_cumulative_additions(filtered)
        kartu_interp(fig, interp.cumulative(filtered), key="ov_cum"); chart_map["netflix_cumulative"] = fig
    with c6:
        fig = charts.netflix_seasonality(filtered)
        kartu_interp(fig, interp.seasonality(filtered), key="ov_season"); chart_map["netflix_seasonality"] = fig
    kotak_insight(insights.netflix_insights_filter(filtered))

with tab_tren:
    freq = st.radio("Frekuensi", ["M", "Y"], horizontal=True, format_func=lambda x: "Bulanan" if x == "M" else "Tahunan", key="nf_freq")
    fig = charts.netflix_additions_timeline(filtered, freq)
    kartu_interp(fig, interp.additions_timeline(filtered, freq), key="tren_timeline"); chart_map["netflix_timeline"] = fig
    c1, c2 = st.columns(2)
    with c1:
        fig = charts.netflix_release_hist(filtered)
        kartu_interp(fig, interp.release_hist(filtered), key="tren_relhist"); chart_map["netflix_release_hist"] = fig
    with c2:
        fig = charts.netflix_cumulative_additions(filtered)
        kartu_interp(fig, interp.cumulative(filtered), key="tren_cum2"); chart_map["netflix_cumulative2"] = fig

with tab_kat:
    c1, c2 = st.columns(2)
    with c1:
        n_g = st.slider("Top genre", 5, 20, 12, key="nf_topg")
        fig = charts.netflix_top_list(filtered, "listed_in_list", n_g, "Top genre")
        kartu_interp(fig, interp.top_list(filtered, "listed_in_list", "Genre"), key="kat_genre"); chart_map["nf_genre"] = fig
    with c2:
        n_c = st.slider("Top negara", 5, 20, 12, key="nf_topc")
        fig = charts.netflix_top_list(filtered, "country_list", n_c, "Top negara")
        kartu_interp(fig, interp.top_list(filtered, "country_list", "Negara"), key="kat_country"); chart_map["nf_country"] = fig
    c3, c4 = st.columns(2)
    with c3:
        n_d = st.slider("Top sutradara", 5, 20, 12, key="nf_topd")
        fig = charts.netflix_top_directors(filtered, n_d)
        kartu_interp(fig, interp.top_directors(filtered), key="kat_director"); chart_map["nf_director"] = fig
    with c4:
        rc = filtered["rating"].value_counts().head(15).sort_values() if "rating" in filtered.columns else pd.Series(dtype=int)
        if not rc.empty:
            fig = go.Figure()
            fig.add_bar(x=rc.values, y=rc.index, orientation="h", marker_color=WARNA["aksen"])
            fig.update_layout(**LAYOUT_PLOT, title="Top rating", height=420)
            kartu_interp(fig, interp.top_rating_bar(filtered), key="kat_rating"); chart_map["nf_rating"] = fig
    st.subheader("Visualisasi tambahan")
    c5, c6 = st.columns(2)
    with c5:
        fig = charts.netflix_treemap_genre(filtered)
        kartu_interp(fig, interp.treemap_genre(filtered), key="kat_treemap"); chart_map["nf_treemap"] = fig
    with c6:
        fig = charts.netflix_sunburst_type_genre(filtered)
        kartu_interp(fig, interp.sunburst_type_genre(filtered), key="kat_sunburst"); chart_map["nf_sunburst"] = fig
    c7, c8 = st.columns(2)
    with c7:
        fig = charts.netflix_top_cast(filtered, 15)
        kartu_interp(fig, interp.top_cast(filtered), key="kat_cast"); chart_map["nf_cast"] = fig
    with c8:
        fig = charts.netflix_genre_cooccurrence(filtered, 12)
        kartu_interp(fig, interp.genre_cooccurrence(filtered), key="kat_cooc"); chart_map["nf_cooc"] = fig
    fig = charts.netflix_country_choropleth(filtered)
    kartu_interp(fig, interp.choropleth(filtered), key="kat_choro"); chart_map["nf_choro"] = fig

with tab_dist:
    c1, c2 = st.columns(2)
    with c1:
        fig = charts.netflix_duration_hist(filtered)
        kartu_interp(fig, interp.duration_hist(filtered), key="dist_durhist"); chart_map["nf_durhist"] = fig
    with c2:
        fig = charts.netflix_duration_box(filtered)
        kartu_interp(fig, interp.duration_box(filtered), key="dist_durbox"); chart_map["nf_durbox"] = fig
    c3, c4 = st.columns(2)
    with c3:
        fig = charts.netflix_duration_violin(filtered)
        kartu_interp(fig, interp.duration_violin(filtered), key="dist_durviolin"); chart_map["nf_durviolin"] = fig
    with c4:
        fig = charts.netflix_release_hist(filtered)
        kartu_interp(fig, interp.release_hist(filtered), key="dist_relhist"); chart_map["nf_relhist"] = fig
    c5, c6 = st.columns(2)
    with c5:
        fig = charts.netflix_seasons_bar(filtered)
        kartu_interp(fig, interp.seasons_bar(filtered), key="dist_seasons"); chart_map["nf_seasons"] = fig
    with c6:
        fig = charts.netflix_rating_pie(filtered)
        kartu_interp(fig, interp.rating_pie(filtered), key="dist_ratingpie"); chart_map["nf_ratingpie"] = fig
    fig = charts.netflix_rating_heatmap(filtered)
    kartu_interp(fig, interp.rating_heatmap(filtered), key="dist_heatmap"); chart_map["nf_heatmap"] = fig

with tab_rel:
    fig = charts.netflix_release_vs_added(filtered)
    kartu_interp(fig, interp.release_vs_added(filtered), key="rel_scatter"); chart_map["nf_rel"] = fig
    fig2 = charts.netflix_rating_heatmap(filtered)
    kartu_interp(fig2, interp.rating_heatmap(filtered), key="rel_heatmap"); chart_map["nf_heatmap2"] = fig2
    fig3 = charts.netflix_genre_cooccurrence(filtered, 12)
    kartu_interp(fig3, interp.genre_cooccurrence(filtered), key="rel_cooc2"); chart_map["nf_cooc2"] = fig3

with tab_data:
    st.dataframe(filtered, width="stretch", hide_index=True, height=420)
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("Unduh CSV", data=export.df_to_csv_bytes(filtered), file_name="data_terfilter.csv", mime="text/csv", width="stretch")
    with c2:
        xb = export.df_to_xlsx_bytes(filtered)
        if xb is not None:
            st.download_button("Unduh Excel", xb, file_name="data_terfilter.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
        else:
            st.info("openpyxl tidak tersedia untuk ekspor Excel.")

with tab_insight:
    kotak_insight(insights.netflix_insights_filter(filtered))
    st.caption("Interpretasi dihitung dinamis dari data hasil filter.")

with tab_export:
    st.subheader("Ekspor data")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button("Data CSV", export.df_to_csv_bytes(filtered), file_name="data_terfilter.csv", mime="text/csv", width="stretch")
    with c2:
        xb = export.df_to_xlsx_bytes(filtered)
        if xb is not None:
            st.download_button("Data Excel", xb, file_name="data_terfilter.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
    with c3:
        isi_insight = insights.netflix_insights_filter(filtered)
        st.download_button("Insight Markdown", ("\n".join(isi_insight)).encode("utf-8"), file_name="insight.md", mime="text/markdown", width="stretch")

    st.divider()
    st.subheader("Ekspor chart")
    if chart_map:
        st.download_button("Semua chart ZIP (HTML)", export.charts_to_zip(chart_map), file_name="charts.zip", mime="application/zip", width="stretch")
        for name, fig in chart_map.items():
            col_a, col_b, col_c = st.columns([3, 1, 1])
            col_a.write(name)
            col_b.download_button("HTML", export.fig_to_html_bytes(fig), file_name=f"{name}.html", mime="text/html", key=f"html_{name}")
            if col_c.button("PNG", key=f"genpng_{name}"):
                with st.spinner("Membuat PNG..."):
                    st.session_state[f"pngbytes_{name}"] = export.fig_to_png_bytes(fig)
            png = st.session_state.get(f"pngbytes_{name}")
            if png:
                st.download_button("Unduh PNG", png, file_name=f"{name}.png", mime="image/png", key=f"dlpng_{name}")
    else:
        st.info("Belum ada chart.")

    st.divider()
    st.subheader("State filter (JSON)")
    state = {"source": "netflix_titles.csv", "rows": len(filtered)}
    st.download_button("Unduh state JSON", export.state_to_json_bytes(state), file_name="state.json", mime="application/json", width="stretch")
    if not export.PNG_OK:
        st.caption("PNG membutuhkan paket kaleido. Chart tetap bisa diunduh sebagai HTML.")
    if not export.XLSX_OK:
        st.caption("Excel membutuhkan paket openpyxl.")

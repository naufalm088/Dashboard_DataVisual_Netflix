"""Dashboard interaktif (Netflix default + mode generik untuk CSV apa pun)."""
import base64
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts, data, export, insights
from src import schema as sch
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
if "raw_df" not in st.session_state:
    try:
        st.session_state["raw_df"] = _load_default()
        p = data.cari_csv_lokal()
        st.session_state["source_name"] = p.name if p else "default"
    except FileNotFoundError as e:
        st.error(str(e))
        st.stop()

raw_df = st.session_state["raw_df"]
prepared = data.siapkan_data(raw_df)
schema = sch.infer_schema(prepared)
is_netflix = sch.is_netflix_schema(prepared)

# ----------------------------- HEADER -----------------------------
logo_path = BASE_DIR / "logonetflix.png"
logo_html = ""
if logo_path.exists():
    logo_b64 = base64.b64encode(logo_path.read_bytes()).decode("utf-8")
    logo_html = f'<img src="data:image/png;base64,{logo_b64}" alt="Logo" style="height:56px; width:auto; display:block;" />'
st.markdown(
    f'<div class="hero" style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">'
    f'{logo_html}'
    f'<div><h1>Dashboard Data Interaktif</h1><p>Analitik data dengan visualisasi lengkap</p></div>'
    f'</div>',
    unsafe_allow_html=True,
)

# ----------------------------- TOP FILTER (collapsible) -----------------------------
with st.expander("Filter dan Kontrol (klik untuk buka/tutup)", expanded=True):
    th1, th2 = st.columns([1, 3])
    with th1:
        new_theme = st.radio("Tema", ["Gelap", "Terang"], index=0 if st.session_state["theme"] == "Gelap" else 1, horizontal=True, key="theme_radio")
        if new_theme != st.session_state["theme"]:
            st.session_state["theme"] = new_theme
            st.rerun()
    uc1, uc2 = st.columns([3, 1])
    with uc1:
        uploads = st.file_uploader(
            "Unggah dataset (CSV/Excel/JSON/Parquet)",
            type=["csv", "xlsx", "xls", "json", "parquet"],
            accept_multiple_files=True,
            key="uploader",
        )
    with uc2:
        if st.button("Muat unggahan", width="stretch"):
            if uploads:
                try:
                    files = [(u.name, u.getvalue()) for u in uploads]
                    st.session_state["raw_df"] = data.gabung_multi(files)
                    st.session_state["source_name"] = ", ".join(u.name for u in uploads)
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal memuat: {e}")
        if st.button("Reset ke bawaan", width="stretch"):
            st.session_state["raw_df"] = _load_default()
            p = data.cari_csv_lokal()
            st.session_state["source_name"] = p.name if p else "default"
            st.rerun()

    raw_df = st.session_state["raw_df"]
    prepared = data.siapkan_data(raw_df)
    schema = sch.infer_schema(prepared)
    is_netflix = sch.is_netflix_schema(prepared)

    st.caption(f"Sumber: {st.session_state.get('source_name', '-')} | Baris: {fmt_id(len(prepared))} | Kolom: {prepared.shape[1]} | Mode: {'Netflix' if is_netflix else 'Generik'}")

    # filters
    if is_netflix:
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
    else:
        pdcol = schema.get("primary_date")
        date_range = None
        if pdcol and pd.notna(prepared[pdcol].min()):
            dmin = pd.Timestamp(prepared[pdcol].min()).date()
            dmax = pd.Timestamp(prepared[pdcol].max()).date()
            dr = st.date_input("Rentang tanggal", value=(dmin, dmax), min_value=dmin, max_value=dmax, key="g_date")
            date_range = _norm_date(dr, (dmin, dmax))

        cat_filters = {}
        cat_cols = schema.get("categorical_cols", [])
        if cat_cols:
            cc = st.columns(min(3, len(cat_cols)))
            for i, col in enumerate(cat_cols[:6]):
                opts = sorted(prepared[col].dropna().astype(str).unique().tolist())
                if 1 < len(opts) <= 50:
                    with cc[i % len(cc)]:
                        sel = st.multiselect(col, opts, key=f"g_cat_{col}")
                        if sel:
                            cat_filters[col] = sel

        num_filters = {}
        nums = schema.get("numeric_cols", [])
        if nums:
            with st.expander("Filter numerik", expanded=False):
                ncc = st.columns(min(3, len(nums)))
                for i, col in enumerate(nums[:8]):
                    mn = prepared[col].min()
                    mx = prepared[col].max()
                    if pd.isna(mn) or pd.isna(mx) or mn == mx:
                        continue
                    with ncc[i % len(ncc)]:
                        rng = st.slider(col, float(mn), float(mx), (float(mn), float(mx)), key=f"g_num_{col}")
                        num_filters[col] = rng

        search = st.text_input("Cari teks", key="g_search")
        pilihan = {
            "date_range": date_range,
            "cat": cat_filters,
            "num": num_filters,
            "search": search,
        }
        filtered = data.filter_generik(prepared, schema, pilihan)

    st.caption(f"Hasil filter: {fmt_id(len(filtered))} baris")

if filtered.empty:
    st.warning("Tidak ada data untuk filter ini. Ubah filter di atas.")
    st.stop()

# ----------------------------- KPI -----------------------------
if is_netflix:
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
else:
    total = len(filtered)
    miss = int(filtered.isna().sum().sum())
    kpi = [
        ("Baris", fmt_id(total), "hasil filter"),
        ("Kolom", fmt_id(filtered.shape[1]), "total kolom"),
        ("Nilai kosong", fmt_id(miss), "seluruh kolom"),
        ("Kolom numerik", fmt_id(len(schema.get("numeric_cols", []))), "terdeteksi"),
        ("Kolom kategorikal", fmt_id(len(schema.get("categorical_cols", []))), "terdeteksi"),
        ("Kolom tanggal", fmt_id(len(schema.get("date_cols", []))), "terdeteksi"),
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

# ---------------- OVERVIEW ----------------
with tab_overview:
    if is_netflix:
        c1, c2 = st.columns(2)
        with c1:
            fig = charts.netflix_type_donut(filtered)
            kartu(fig, key="ov_donut"); chart_map["netflix_type_donut"] = fig
        with c2:
            fig = charts.netflix_additions_timeline(filtered, "M")
            kartu(fig, key="ov_timeline"); chart_map["netflix_additions_timeline"] = fig
        c3, c4 = st.columns(2)
        with c3:
            fig = charts.netflix_top_list(filtered, "listed_in_list", 12, "Top genre")
            kartu(fig, key="ov_genre"); chart_map["netflix_top_genre"] = fig
        with c4:
            fig = charts.netflix_top_list(filtered, "country_list", 12, "Top negara")
            kartu(fig, key="ov_country"); chart_map["netflix_top_country"] = fig
        # tambahan
        c5, c6 = st.columns(2)
        with c5:
            fig = charts.netflix_cumulative_additions(filtered)
            kartu(fig, key="ov_cum"); chart_map["netflix_cumulative"] = fig
        with c6:
            fig = charts.netflix_seasonality(filtered)
            kartu(fig, key="ov_season"); chart_map["netflix_seasonality"] = fig
        kotak_insight(insights.netflix_insights_filter(filtered))
    else:
        prof_missing = filtered.isna().sum()
        c1, c2 = st.columns(2)
        with c1:
            fig = charts.generic_missing_bar(prof_missing)
            kartu(fig, key="ov_missing"); chart_map["missing_bar"] = fig
        with c2:
            cats = schema.get("categorical_cols", [])
            if cats:
                fig = charts.generic_top_category(filtered, cats[0], None, "count", 15)
                kartu(fig, key="ov_topcat"); chart_map["top_category"] = fig
            else:
                st.info("Tidak ada kolom kategorikal.")
        # tambahan
        c3, c4 = st.columns(2)
        with c3:
            fig = charts.generic_missing_heatmap(filtered)
            kartu(fig, key="ov_missheat"); chart_map["missing_heatmap"] = fig
        with c4:
            nums = schema.get("numeric_cols", [])
            if nums:
                fig = charts.generic_outlier_box(filtered, nums)
                kartu(fig, key="ov_outlier"); chart_map["outlier_box"] = fig
        kotak_insight(insights.generic_overview(filtered, schema))

# ---------------- TREN ----------------
with tab_tren:
    if is_netflix:
        freq = st.radio("Frekuensi", ["M", "Y"], horizontal=True, format_func=lambda x: "Bulanan" if x == "M" else "Tahunan", key="nf_freq")
        fig = charts.netflix_additions_timeline(filtered, freq)
        kartu(fig, key="tren_timeline"); chart_map["netflix_timeline"] = fig
        st.caption("Jumlah judul yang ditambahkan ke Netflix pada periode terpilih.")
        # tambahan
        c1, c2 = st.columns(2)
        with c1:
            fig = charts.netflix_release_hist(filtered)
            kartu(fig, key="tren_relhist"); chart_map["netflix_release_hist"] = fig
        with c2:
            fig = charts.netflix_cumulative_additions(filtered)
            kartu(fig, key="tren_cum2"); chart_map["netflix_cumulative2"] = fig
    else:
        pdcol = schema.get("primary_date")
        if not pdcol:
            st.info("Tidak ada kolom tanggal terdeteksi.")
        else:
            nums = schema.get("numeric_cols", [])
            value_col = st.selectbox("Kolom nilai (opsional)", ["(jumlah baris)"] + nums, key="g_tren_val")
            freq = st.selectbox("Frekuensi", ["D", "W", "M", "Q", "Y"], key="g_tren_freq")
            vc = None if value_col == "(jumlah baris)" else value_col
            fig = charts.generic_time_series(filtered, pdcol, vc, freq)
            kartu(fig, key="g_timeline"); chart_map["generic_timeline"] = fig
            # tambahan
            if vc:
                fig2 = charts.generic_rolling(filtered, pdcol, vc, 7)
                kartu(fig2, key="g_rolling"); chart_map["generic_rolling"] = fig2
            if len(nums) >= 2:
                sel_vals = st.multiselect("Multi-metrik", nums, default=nums[:3], key="g_multi")
                if sel_vals:
                    fig3 = charts.generic_multi_timeseries(filtered, pdcol, sel_vals, freq)
                    kartu(fig3, key="g_multi_ts"); chart_map["generic_multi_ts"] = fig3
            if vc:
                fig4 = charts.generic_autocorr(filtered, pdcol, vc, 30)
                kartu(fig4, key="g_autocorr"); chart_map["generic_autocorr"] = fig4

# ---------------- KATEGORI ----------------
with tab_kat:
    if is_netflix:
        c1, c2 = st.columns(2)
        with c1:
            n = st.slider("Top genre", 5, 20, 12, key="nf_topg")
            fig = charts.netflix_top_list(filtered, "listed_in_list", n, "Top genre")
            kartu(fig, key="kat_genre"); chart_map["nf_genre"] = fig
        with c2:
            n = st.slider("Top negara", 5, 20, 12, key="nf_topc")
            fig = charts.netflix_top_list(filtered, "country_list", n, "Top negara")
            kartu(fig, key="kat_country"); chart_map["nf_country"] = fig
        c3, c4 = st.columns(2)
        with c3:
            n = st.slider("Top sutradara", 5, 20, 12, key="nf_topd")
            fig = charts.netflix_top_directors(filtered, n)
            kartu(fig, key="kat_director"); chart_map["nf_director"] = fig
        with c4:
            rc = filtered["rating"].value_counts().head(15).sort_values() if "rating" in filtered.columns else pd.Series(dtype=int)
            if not rc.empty:
                fig = go.Figure()
                fig.add_bar(x=rc.values, y=rc.index, orientation="h", marker_color=WARNA["aksen"])
                fig.update_layout(**LAYOUT_PLOT, title="Top rating", height=420)
                kartu(fig, key="kat_rating"); chart_map["nf_rating"] = fig
        # tambahan
        st.subheader("Visualisasi tambahan")
        c5, c6 = st.columns(2)
        with c5:
            fig = charts.netflix_treemap_genre(filtered)
            kartu(fig, key="kat_treemap"); chart_map["nf_treemap"] = fig
        with c6:
            fig = charts.netflix_sunburst_type_genre(filtered)
            kartu(fig, key="kat_sunburst"); chart_map["nf_sunburst"] = fig
        c7, c8 = st.columns(2)
        with c7:
            fig = charts.netflix_top_cast(filtered, 15)
            kartu(fig, key="kat_cast"); chart_map["nf_cast"] = fig
        with c8:
            fig = charts.netflix_genre_cooccurrence(filtered, 12)
            kartu(fig, key="kat_cooc"); chart_map["nf_cooc"] = fig
        fig = charts.netflix_country_choropleth(filtered)
        kartu(fig, key="kat_choro"); chart_map["nf_choro"] = fig
    else:
        cats = schema.get("categorical_cols", [])
        nums = schema.get("numeric_cols", [])
        if not cats:
            st.info("Tidak ada kolom kategorikal.")
        else:
            cat_col = st.selectbox("Kolom kategori", cats, key="g_kat_col")
            measure = st.selectbox("Ukuran", ["(jumlah)"] + nums, key="g_kat_meas")
            agg = st.selectbox("Agregasi", ["count", "sum", "mean"], key="g_kat_agg")
            top_n = st.slider("Top N", 5, 30, 15, key="g_kat_n")
            mc = None if measure == "(jumlah)" else measure
            fig = charts.generic_top_category(filtered, cat_col, mc, agg, top_n)
            kartu(fig, key="g_topcat"); chart_map["generic_top_cat"] = fig
            # tambahan
            st.subheader("Visualisasi tambahan")
            c1, c2 = st.columns(2)
            with c1:
                fig = charts.generic_top_values(filtered, cat_col, top_n)
                kartu(fig, key="g_topvals"); chart_map["g_topvals"] = fig
            with c2:
                if len(cats) >= 2:
                    fig = charts.generic_treemap(filtered, cats, mc)
                    kartu(fig, key="g_treemap"); chart_map["g_treemap"] = fig
            if len(cats) >= 2:
                fig = charts.generic_sunburst(filtered, cats)
                kartu(fig, key="g_sunburst"); chart_map["g_sunburst"] = fig
            fig = charts.generic_choropleth(filtered)
            kartu(fig, key="g_choro"); chart_map["g_choro"] = fig

# ---------------- DISTRIBUSI ----------------
with tab_dist:
    if is_netflix:
        c1, c2 = st.columns(2)
        with c1:
            fig = charts.netflix_duration_hist(filtered)
            kartu(fig, key="dist_durhist"); chart_map["nf_durhist"] = fig
        with c2:
            fig = charts.netflix_duration_box(filtered)
            kartu(fig, key="dist_durbox"); chart_map["nf_durbox"] = fig
        c3, c4 = st.columns(2)
        with c3:
            fig = charts.netflix_duration_violin(filtered)
            kartu(fig, key="dist_durviolin"); chart_map["nf_durviolin"] = fig
        with c4:
            fig = charts.netflix_release_hist(filtered)
            kartu(fig, key="dist_relhist"); chart_map["nf_relhist"] = fig
        c5, c6 = st.columns(2)
        with c5:
            fig = charts.netflix_seasons_bar(filtered)
            kartu(fig, key="dist_seasons"); chart_map["nf_seasons"] = fig
        with c6:
            fig = charts.netflix_rating_pie(filtered)
            kartu(fig, key="dist_ratingpie"); chart_map["nf_ratingpie"] = fig
        fig = charts.netflix_rating_heatmap(filtered)
        kartu(fig, key="dist_heatmap"); chart_map["nf_heatmap"] = fig
    else:
        nums = schema.get("numeric_cols", [])
        cats = schema.get("categorical_cols", [])
        if not nums:
            st.info("Tidak ada kolom numerik.")
        else:
            num_col = st.selectbox("Kolom numerik", nums, key="g_dist_col")
            fig = charts.generic_distribution(filtered, num_col)
            kartu(fig, key="g_dist"); chart_map["generic_dist"] = fig
            # tambahan
            c1, c2 = st.columns(2)
            with c1:
                if cats:
                    cat_col = st.selectbox("Kategori (box/violin)", cats, key="g_dist_cat")
                    fig2 = charts.generic_box_by_category(filtered, num_col, cat_col)
                    kartu(fig2, key="g_boxcat"); chart_map["g_boxcat"] = fig2
            with c2:
                if cats:
                    fig3 = charts.generic_violin_by_category(filtered, num_col, cat_col)
                    kartu(fig3, key="g_violincat"); chart_map["g_violincat"] = fig3
        if nums:
            fig4 = charts.generic_distribution_all(filtered, nums)
            kartu(fig4, key="g_distall"); chart_map["g_distall"] = fig4
            fig5 = charts.generic_outlier_box(filtered, nums)
            kartu(fig5, key="g_outlier2"); chart_map["g_outlier2"] = fig5

# ---------------- RELASI ----------------
with tab_rel:
    if is_netflix:
        fig = charts.netflix_release_vs_added(filtered)
        kartu(fig, key="rel_scatter"); chart_map["nf_rel"] = fig
        fig2 = charts.netflix_rating_heatmap(filtered)
        kartu(fig2, key="rel_heatmap"); chart_map["nf_heatmap2"] = fig2
        # tambahan
        fig3 = charts.netflix_genre_cooccurrence(filtered, 12)
        kartu(fig3, key="rel_cooc2"); chart_map["nf_cooc2"] = fig3
    else:
        nums = schema.get("numeric_cols", [])
        cats = schema.get("categorical_cols", [])
        if len(nums) < 2:
            st.info("Butuh minimal 2 kolom numerik.")
        else:
            x = st.selectbox("X", nums, key="g_rel_x")
            y = st.selectbox("Y", nums, index=1 if len(nums) > 1 else 0, key="g_rel_y")
            color = st.selectbox("Warna (opsional)", ["(none)"] + cats, key="g_rel_color")
            cc = None if color == "(none)" else color
            fig = charts.generic_scatter(filtered, x, y, cc)
            kartu(fig, key="g_scatter"); chart_map["generic_scatter"] = fig
        # tambahan
        if len(nums) >= 2:
            fig2 = charts.generic_scatter_matrix(filtered, nums)
            kartu(fig2, key="g_scattermatrix"); chart_map["g_scattermatrix"] = fig2
        fig3 = charts.generic_correlation_heatmap(filtered, nums)
        kartu(fig3, key="g_corr"); chart_map["generic_corr"] = fig3
        if cats and nums:
            cat_col = st.selectbox("Kategori untuk box", cats, key="g_rel_boxcat")
            num_col = st.selectbox("Numerik untuk box", nums, key="g_rel_boxnum")
            fig4 = charts.generic_box_by_category(filtered, num_col, cat_col)
            kartu(fig4, key="g_boxrel"); chart_map["g_boxrel"] = fig4
            fig5 = charts.generic_violin_by_category(filtered, num_col, cat_col)
            kartu(fig5, key="g_violinrel"); chart_map["g_violinrel"] = fig5

# ---------------- DATA ----------------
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
    # pivot table generik
    if not is_netflix:
        st.subheader("Pivot table (generik)")
        cats = schema.get("categorical_cols", [])
        nums = schema.get("numeric_cols", [])
        if cats and nums:
            idx = st.selectbox("Index", cats, key="pivot_idx")
            val = st.selectbox("Values", nums, key="pivot_val")
            agg = st.selectbox("Agregasi", ["sum", "mean", "count", "min", "max"], key="pivot_agg")
            try:
                pv = filtered.pivot_table(index=idx, values=val, aggfunc=agg, fill_value=0)
                st.dataframe(pv, width="stretch")
            except Exception as e:
                st.info(f"Pivot tidak dapat dihitung: {e}")

# ---------------- INSIGHT ----------------
with tab_insight:
    if is_netflix:
        kotak_insight(insights.netflix_insights_filter(filtered))
    else:
        kotak_insight(insights.generic_insights(filtered, schema))
    st.caption("Insight dihitung dari data hasil filter.")

# ---------------- EKSPOR ----------------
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
        isi_insight = insights.netflix_insights_filter(filtered) if is_netflix else insights.generic_insights(filtered, schema)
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
    state = {"source": st.session_state.get("source_name"), "rows": len(filtered), "is_netflix": is_netflix}
    st.download_button("Unduh state JSON", export.state_to_json_bytes(state), file_name="state.json", mime="application/json", width="stretch")
    if not export.PNG_OK:
        st.caption("PNG membutuhkan paket kaleido. Chart tetap bisa diunduh sebagai HTML.")
    if not export.XLSX_OK:
        st.caption("Excel membutuhkan paket openpyxl.")
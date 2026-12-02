# Dashboard Netflix Titles

Dashboard Streamlit bertema Netflix untuk analisis dataset 
etflix_titles.csv dengan filter interaktif, visualisasi lengkap, dan interpretasi dinamis di bawah setiap chart.

## Cara menjalankan

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Buka `http://localhost:8501`. Tekan F5 di VS Code (konfigurasi `.vscode/launch.json`).

## Struktur proyek

```
app.py            # tata letak, filter, tab, ekspor
src/config.py     # warna, tema, plot config
src/data.py       # loader multi-format, pembersihan, filter, agregasi
src/schema.py     # inferensi tipe kolom & deteksi skema Netflix
src/charts.py     # grafik Netflix + generik
src/insights.py   # insight otomatis
src/export.py     # ekspor CSV/Excel/HTML/PNG/ZIP/JSON
src/formatting.py # format angka gaya Indonesia
data/             # dataset bawaan (Netflix)
```

## Fitur

- Fokus pada dataset data/netflix_titles.csv.
- Filter interaktif (tipe, tahun, rating, negara, genre, tanggal ditambahkan, pencarian).
- Visualisasi lengkap dengan interpretasi dinamis di bawah setiap chart.
- Tema gelap/terang, navigasi tab ala Netflix, panel filter dapat dilipat.
- Ekspor data (CSV/Excel), chart (HTML/PNG on-demand/ZIP), insight, state filter (JSON).

## Catatan

- PNG membutuhkan `kaleido` (sudah di requirements).
- Excel membutuhkan `openpyxl` (sudah di requirements).

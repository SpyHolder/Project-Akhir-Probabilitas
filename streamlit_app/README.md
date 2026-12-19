# Dashboard Web Streamlit — Analisis Kinerja `pelni.co.id` (`INF12107`)

Aplikasi web minimalis berbasis **Streamlit + Plotly** untuk menampilkan seluruh hasil analisis **Kelompok Riker** secara interaktif, lengkap dengan grafik interaktif, penjelasan bahasa sederhana, serta **rumus LaTeX dan tahapan penyelesaian langkah demi langkah**.

---

## Fitur & Struktur Side Navbar (`st.navigation`)

Navigasi utama terletak di sisi kiri menggunakan `st.navigation` bawaan Streamlit dengan ikon Material:

1. **Beranda** — 4 kartu KPI utama, rangkuman temuan dalam 30 detik, identitas Kelompok Riker, arti kolom data, dan tombol unduh `dataset_cleaned.csv` & `ringkasan_hasil.json`.
2. **Data & Ringkasan *(P12)*** — Ringkasan pembersihan data (`540 → 512`), tabel statistik deskriptif lengkap, grafik peringkat halaman paling lambat, perbandingan `jam_sibuk` vs `jam_transisi`, dan penjelajah tabel data.
3. **Grafik & Pola / EDA *(P13)*** — Sub-tab *Bentuk Distribusi* (Histogram skala penuh & zoom), *Outlier & Per Halaman* (Boxplot + 46 outlier IQR), dan *Pola Hubungan* (Scatter Plot interaktif dengan tooltip).
4. **Probabilitas & Uji *(P14)*** — Dilengkapi **rumus matematika + langkah perhitungan angka nyata** dalam 5 sub-tab:
   - *Uji Distribusi (KS)* — PDF Shifted Lognormal vs Lognormal `loc=0`, Normal, Eksponensial.
   - *Simulasi Monte Carlo* — 10.000 iterasi (`seed = 42`) & kurva ECDF.
   - *Peluang Error (Binomial)* — Pemodelan peluang kena timeout/HTTP 429 pada 20 akses berturut-turut.
   - *Rentang CI 95%* — Distribusi-*t*, Bootstrap Median, & Wilson Score.
   - *Uji Hipotesis (`α = 0,05`)* — *One-Sample t-test*, *Wilcoxon*, *Welch t-test*, dan *Mann-Whitney U*.
5. **Korelasi & Regresi *(P15)*** — Korelasi Pearson vs Spearman + Heatmap berdampingan, interpretasi rumus `Y = -491,86 + 69,40X`, analisis sensitivitas dampak outlier (`R² = 4,10% → 27,91%`), dan diagnostik residual.
6. **Kesimpulan** — Kesimpulan utama, 3 saran perbaikan teknis untuk PT PELNI, dan 7 Daftar Pustaka.

---

## Cara Menjalankan di Lokal

Pastikan Python `>= 3.10` sudah terpasang, lalu jalankan dari folder `streamlit_app/`:

```bash
# 1. Pasang library yang dibutuhkan
pip install -r requirements.txt

# 2. Jalankan aplikasi web
python -m streamlit run app.py
```

- **Pengguna Windows:** cukup klik ganda file [`jalankan_web.bat`](./jalankan_web.bat).
- Secara default aplikasi otomatis membaca dataset di `../PROJECT_PROBSTAT_RIKER/01_DATASET/dataset_original.csv`.

---

## Struktur File

```text
streamlit_app/
├── .gitignore
├── .streamlit/
│   └── config.toml        # Tema terang minimalis Streamlit
├── app.py                 # Kode utama aplikasi web
├── jalankan_web.bat       # Skrip peluncur 1-klik (Windows)
├── requirements.txt       # Dependensi Python (streamlit, plotly, numpy, pandas, scipy)
└── README.md              # Dokumentasi ini
```

---

## Deploy ke Streamlit Community Cloud
1. Push folder `Repo Project` ke GitHub.
2. Buka [share.streamlit.io](https://share.streamlit.io/) → **New app** → pilih repository GitHub Anda.
3. Isi **Main file path** dengan `streamlit_app/app.py`, lalu klik **Deploy**.

# Analisis Kinerja Website PT PELNI (`pelni.co.id`) — Project Probabilitas & Statistika (`INF12107`)

Repository ini berisi seluruh luaran proyek penelitian berbasis data (*Data-Driven Research*) untuk mata kuliah **Probabilitas dan Statistika (`INF12107`)** — **Subtema 2: Website Performance Analysis**.

> **Judul Penelitian:**  
> *Analisis Kinerja Website PT PELNI (`pelni.co.id`) Berdasarkan Jumlah HTTP Request, Ukuran Transfer Data, dan Response Time Menggunakan Pendekatan Probabilitas dan Statistika*

---

## Anggota Tim — Kelompok Riker (Teknik Informatika, Semester V)

| No | Nama Mahasiswa | Peran | NIM |
|---:|---|---|---|
| 1 | **Siti Muharramah** | Ketua | `2401020116` |
| 2 | **Muhammad Agus Farhan Talib** | Anggota | `2401020111` |
| 3 | **Ridho Ramadani E** | Anggota | `2401020121` |
| 4 | **Mohd Ikhsan Sadillah** | Anggota | `2401020133` |

---

## Struktur Repository

```text
Repo Project/
├── .gitignore                          # Aturan file yang diabaikan Git (root)
├── README.md                           # Dokumentasi utama repository (file ini)
├── analisis_probstat_colab.ipynb       # Notebook Google Colab lengkap + penguatan audit (Pertemuan 12–15)
│
├── PROJECT_PROBSTAT_RIKER/             # Paket luaran resmi sesuai Bagian I Panduan INF12107
│   ├── .gitignore
│   ├── README.md                       # Dokumentasi Markdown untuk tampilan GitHub
│   ├── README.txt                      # Dokumentasi teks wajib sesuai format pengumpulan
│   ├── 01_DATASET/                     # dataset_original.csv (540 baris) & dataset_cleaned.csv (512 baris)
│   ├── 02_NOTEBOOK/                    # analisis_probstat.ipynb (reproducible)
│   ├── 03_ARTIKEL/                     # draft_artikel_ilmiah.docx
│   ├── 04_LAPORAN/                     # laporan_project.pdf
│   └── 05_PRESENTASI/                  # presentasi_kemajuan.pdf & presentasi_akhir.pdf
│
└── streamlit_app/                      # Aplikasi Web Dashboard Interaktif (Streamlit + Plotly)
    ├── .gitignore
    ├── .streamlit/config.toml          # Konfigurasi tema minimalis
    ├── app.py                          # Aplikasi utama (Side Navbar + rumus & tahapan hitung)
    ├── jalankan_web.bat                # Peluncur cepat 1-klik untuk Windows
    ├── requirements.txt                # Daftar dependensi Python
    └── README.md                       # Dokumentasi khusus aplikasi Streamlit
```

Lihat dokumentasi detail masing-masing sub-project:
- **[`PROJECT_PROBSTAT_RIKER/README.md`](./PROJECT_PROBSTAT_RIKER/README.md)** — Paket pengumpulan lengkap (Dataset, Notebook, Artikel, Laporan, Presentasi).
- **[`streamlit_app/README.md`](./streamlit_app/README.md)** — Dashboard web interaktif berbasis Streamlit & Plotly.

---

## Ringkasan Temuan Utama (`https://www.pelni.co.id/`)

Data dikumpulkan melalui observasi *client-side* pada **8 halaman internal valid** `pelni.co.id` menggunakan **W3C Navigation & Resource Timing API** (`540` observasi mentah → `512` observasi valid `HTTP 200` setelah menyaring `23` timeout dan `5` respons `HTTP 429`).

| Aspek Analisis | Temuan Utama (`N = 512`) |
|---|---|
| **Statistik Deskriptif** | Mean *response time* = **`2.302,25 ms`** (2,30 detik), Median = **`1.781,55 ms`** (1,78 detik), Std Dev = `2.163,11 ms`. |
| **Kontributor Dominan** | Rata-rata **TTFB server (`1.374,24 ms`)** menyumbang **`59,69%`** dari rata-rata total waktu muat. |
| **EDA & Outlier** | Distribusi sangat menceng kanan (`skewness = 6,4111`) dengan **`46` outlier IQR (`8,98%`)** yang seluruhnya terjadi pada `jam_sibuk`. Beranda (`/`) memiliki payload `~4,1 MB` (~2× halaman lain). |
| **Distribusi & Monte Carlo** | **Shifted Lognormal (3-param)** lolos uji Kolmogorov-Smirnov (`KS = 0,0483`; `p = 0,1769`). Peluang `response time > 3.000 ms` adalah **`9,96%`** (empiris) vs **`13,02%`** (simulasi `10.000×`, `seed = 42`). |
| **Estimasi & Uji Hipotesis (`α = 0,05`)** | CI 95% Mean = **`[2.114,44; 2.490,06] ms`**. Rata-rata signifikan melampaui `2.000 ms` (*one-sample t-test*, `p = 8,31e-04`), berbeda signifikan antara `jam_sibuk` vs `jam_transisi` (`p = 6,00e-05`), dan antara halaman `> 37` vs `≤ 37` request (`p = 1,60e-34`). |
| **Korelasi & Regresi Linear** | `total_requests` berkorelasi positif signifikan (Pearson `r = 0,2026`, Spearman `ρ = 0,4942`). Model `Y = -491,86 + 69,40X` memiliki `R² = 4,10%` pada data penuh, dan melonjak ke **`R² = 27,91%`** ketika 46 outlier disisihkan (`N = 466`). |

---

## Cara Menjalankan

### 1. Menjalankan Notebook di Google Colab
1. Buka [Google Colab](https://colab.research.google.com/) dan unggah [`analisis_probstat_colab.ipynb`](./analisis_probstat_colab.ipynb) (atau buka langsung dari tab **GitHub** di Colab setelah repository ini di-push).
2. Pilih **`Runtime` → `Run all`**.
3. Jika diminta file dataset pada **Sel 2**, unggah [`PROJECT_PROBSTAT_RIKER/01_DATASET/dataset_original.csv`](./PROJECT_PROBSTAT_RIKER/01_DATASET/dataset_original.csv).

### 2. Menjalankan Website Dashboard Streamlit (Lokal)
```bash
# 1. Masuk ke folder aplikasi Streamlit
cd streamlit_app

# 2. Pasang dependensi (cukup sekali)
pip install -r requirements.txt

# 3. Jalankan aplikasi web
python -m streamlit run app.py
```
Untuk pengguna Windows, cukup klik ganda [`streamlit_app/jalankan_web.bat`](./streamlit_app/jalankan_web.bat).

### 3. Deploy Gratis ke Streamlit Community Cloud
Setelah repository ini diunggah ke GitHub:
1. Buka [share.streamlit.io](https://share.streamlit.io/) dan hubungkan ke repository GitHub ini.
2. Atur **Main file path** menjadi `streamlit_app/app.py`.
3. Klik **Deploy** — aplikasi otomatis membaca dataset di `PROJECT_PROBSTAT_RIKER/01_DATASET/dataset_original.csv`.

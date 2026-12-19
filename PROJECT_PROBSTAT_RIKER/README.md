# `PROJECT_PROBSTAT_RIKER` — Paket Luaran Resmi INF12107

Folder ini disusun mengikuti struktur pengumpulan resmi **Bagian I** pada *Panduan Project Probabilitas dan Statistika (`INF12107`)*. File teks wajib [`README.txt`](./README.txt) tetap dipertahankan sesuai ketentuan pengumpulan.

## Identitas Kelompok
- **Kelompok:** Riker (Program Studi Teknik Informatika, Semester V)
- **Anggota:**
  1. **Siti Muharramah** (*Ketua*) — `2401020116`
  2. **Muhammad Agus Farhan Talib** — `2401020111`
  3. **Ridho Ramadani E** — `2401020121`
  4. **Mohd Ikhsan Sadillah** — `2401020133`
- **Subtema:** Subtema 2 — *Website Performance Analysis* (`https://www.pelni.co.id/`)

---

## Struktur Folder Pengumpulan

```text
PROJECT_PROBSTAT_RIKER/
├── 01_DATASET/
│   ├── dataset_original.csv       # 540 observasi mentah (W3C Navigation & Resource Timing API)
│   └── dataset_cleaned.csv        # 512 observasi valid berstatus HTTP 200
├── 02_NOTEBOOK/
│   └── analisis_probstat.ipynb    # Notebook Python reproducible (Pertemuan 12–15)
├── 03_ARTIKEL/
│   └── draft_artikel_ilmiah.docx  # Draft manuskrip artikel ilmiah
├── 04_LAPORAN/
│   └── laporan_project.pdf        # Laporan akhir project (format Bagian H)
├── 05_PRESENTASI/
│   ├── presentasi_kemajuan.pdf    # Slide presentasi kemajuan (Pertemuan 14)
│   └── presentasi_akhir.pdf       # Slide presentasi akhir (Pertemuan 15)
├── README.txt                     # Dokumentasi teks wajib pengumpulan
└── README.md                      # Dokumentasi Markdown untuk GitHub
```

---

## Ringkasan Tahapan Analisis di Notebook

1. **Pertemuan 12 — Data Cleaning & Statistika Deskriptif:** Menyaring `23` timeout (`error_flag == 1`) dan `5` respons `HTTP 429` dari `540` observasi mentah menjadi `512` baris valid (`0` duplikat), lalu menghitung statistik deskriptif lengkap.
2. **Pertemuan 13 — EDA & Visualisasi:** Histogram (`skewness = 6,4111`), Boxplot + deteksi `46` outlier metode IQR (`8,98%`), dan Scatter Plot hubungan variabel numerik.
3. **Pertemuan 14 — Probabilitas & Inferensi:** Uji kecocokan distribusi Kolmogorov-Smirnov, simulasi Monte Carlo `10.000` iterasi (`seed = 42`), Confidence Interval 95%, *One-sample t-test*, *Welch t-test*, dan *Mann-Whitney U* (`α = 0,05`).
4. **Pertemuan 15 — Korelasi & Regresi Linear Sederhana:** Korelasi Pearson (`total_requests` & `transfer_size_kb` terhadap `response_time_ms`), model regresi linear sederhana `Y = -491,86 + 69,40X` (`R² = 0,0410`), dan diagnostik residual.

---

## Cara Menjalankan Notebook

### Opsi A — Google Colab
1. Unggah [`02_NOTEBOOK/analisis_probstat.ipynb`](./02_NOTEBOOK/analisis_probstat.ipynb) dan [`01_DATASET/dataset_original.csv`](./01_DATASET/dataset_original.csv) ke Google Colab.
2. Pilih **`Runtime` → `Run all`**.

### Opsi B — Jupyter Notebook Lokal
```bash
pip install jupyter numpy pandas matplotlib scipy
jupyter notebook 02_NOTEBOOK/analisis_probstat.ipynb
```

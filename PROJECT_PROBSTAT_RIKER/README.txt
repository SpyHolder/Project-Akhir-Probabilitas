PROJECT PROBABILITAS DAN STATISTIKA (INF12107)
================================================
Tema       : Website Performance Analysis
Kelompok   : Riker
Anggota    : 1. Siti Muharramah (Ketua) - 2401020116
             2. Muhammad Agus Farhan Talib - 2401020111
             3. Ridho Ramadani E - 2401020121
             4. Mohd Ikhsan Sadillah - 2401020133
Judul      : Analisis Kinerja Website PT PELNI (pelni.co.id) Berdasarkan Jumlah
             HTTP Request, Ukuran Transfer Data, dan Response Time Menggunakan
             Pendekatan Probabilitas dan Statistika

1. SUMBER DATA & ALUR PENGUMPULAN
---------------------------------
- Sumber primer : Observasi langsung client-side pada 8 halaman internal valid
  https://www.pelni.co.id/ (/, /tentang-kami, /reservasi-tiket, /jasa-logistik,
  /layanan, /galeri, /berita, /tata-kelola-pt-pelni).
- Metode ukur   : W3C Navigation & Resource Timing API melalui Chromium headless
  (Selenium WebDriver) secara sekuensial dan terkendali (jeda 5–15 detik).
- File dataset  :
  * 01_DATASET/dataset_original.csv : Data mentah hasil observasi (540 baris).
  * 01_DATASET/dataset_cleaned.csv  : Data bersih valid HTTP 200 (512 baris).

2. LOGIKA & TAHAPAN ANALISIS (NOTEBOOK)
---------------------------------------
1) Data Cleaning (Pertemuan 12):
   Menyaring error_flag == 0 dan http_status < 400 (membuang 23 timeout dan
   5 respons HTTP 429), konversi numerik, dan penghapusan duplikasi -> 512 baris.
2) Statistika Deskriptif (Pertemuan 12):
   N, Mean, Median, Modus, Min, Kuartil (Q1, Q3), Max, Varians, Standar Deviasi.
3) EDA & Visualisasi (Pertemuan 13):
   Histogram (skewness = 6,4111), Boxplot + deteksi outlier IQR (46 outlier),
   dan Scatter Plot hubungan variabel numerik.
4) Probabilitas & Inferensi (Pertemuan 14):
   Uji Kolmogorov-Smirnov (Normal, Lognormal, Eksponensial -> terbaik Lognormal),
   simulasi Monte Carlo 10.000 iterasi (seed = 42), Confidence Interval 95%,
   One-sample t-test (vs 2.000 ms), serta Welch t-test & Mann-Whitney U
   (halaman > 37 vs <= 37 request) pada alpha = 0,05.
5) Korelasi & Regresi (Pertemuan 15):
   Korelasi Pearson (total_requests & transfer_size_kb vs response_time_ms),
   Regresi Linear Sederhana (Y = -491,86 + 69,40X; R^2 = 0,0410), dan residual.

3. KEBUTUHAN LIBRARY PYTHON
---------------------------
- Python >= 3.10
- numpy, pandas, matplotlib, scipy
- selenium, requests (hanya jika menjalankan ulang skrip pengumpulan data)

4. PETUNJUK MENJALANKAN NOTEBOOK
--------------------------------
Opsi A - Google Colab:
  1. Upload 02_NOTEBOOK/analisis_probstat.ipynb dan 01_DATASET/dataset_original.csv
     ke Google Colab (atau simpan di Google Drive dengan struktur folder sama).
  2. Jalankan seluruh sel secara berurutan (Runtime -> Run all).
  3. Notebook otomatis menghasilkan dataset_cleaned.csv beserta seluruh output
     angka dan grafik yang sama dengan laporan.

Opsi B - Jupyter Notebook Lokal:
  1. Aktifkan virtual environment yang memiliki jupyter, numpy, pandas, matplotlib, scipy.
  2. Jalankan: jupyter notebook 02_NOTEBOOK/analisis_probstat.ipynb
  3. Jalankan seluruh sel (Cell -> Run All).

5. STRUKTUR FOLDER PENGUMPULAN
------------------------------
PROJECT_PROBSTAT_RIKER/
├── 01_DATASET/
│   ├── dataset_original.csv
│   └── dataset_cleaned.csv
├── 02_NOTEBOOK/
│   └── analisis_probstat.ipynb
├── 03_ARTIKEL/
│   └── draft_artikel_ilmiah.docx
├── 04_LAPORAN/
│   └── laporan_project.pdf
├── 05_PRESENTASI/
│   ├── presentasi_kemajuan.pdf
│   └── presentasi_akhir.pdf
└── README.txt

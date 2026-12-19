from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats
import streamlit as st

# ==============================================================================
# KONFIGURASI HALAMAN & GAYA MINIMALIS
# ==============================================================================
st.set_page_config(
    page_title="Analisis Kinerja pelni.co.id — Kelompok Riker",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

MINIMAL_CSS = """
<style>
  .block-container {
    max-width: 1120px;
    padding-top: 2rem;
    padding-bottom: 3rem;
  }
  /* Sidebar bersih & lega */
  section[data-testid="stSidebar"] {
    background-color: #f8fafc;
    border-right: 1px solid #e5e7eb;
  }
  .sidebar-meta {
    margin-top: 0.5rem;
    padding: 0.85rem 0.95rem;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    font-size: 0.82rem;
    color: #4b5563;
    line-height: 1.55;
  }
  .sidebar-meta strong {
    color: #111827;
  }
  /* Header halaman sederhana */
  .page-kicker {
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #2563eb;
    margin-bottom: 0.25rem;
  }
  .page-title {
    font-size: 1.75rem;
    font-weight: 700;
    color: #111827;
    margin: 0 0 0.4rem 0;
    line-height: 1.25;
  }
  .page-lead {
    font-size: 0.98rem;
    color: #4b5563;
    margin: 0 0 1.35rem 0;
    line-height: 1.55;
  }
  /* Kartu catatan ringan */
  .note-card {
    background: #f8fafc;
    border: 1px solid #e5e7eb;
    border-left: 3px solid #2563eb;
    border-radius: 10px;
    padding: 1rem 1.2rem;
    margin: 0.8rem 0 1.2rem 0;
    font-size: 0.94rem;
    color: #1f2937;
    line-height: 1.65;
  }
  .step-card {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    padding: 1.1rem 1.25rem;
    margin: 0.75rem 0 1.15rem 0;
    font-size: 0.93rem;
    color: #1f2937;
    line-height: 1.65;
  }
  .step-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: #111827;
    margin-bottom: 0.45rem;
  }
  /* Kartu KPI bersih */
  div[data-testid="stMetric"] {
    background: #f8fafc;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    padding: 0.95rem 1.05rem;
  }
  div[data-testid="stMetricValue"] {
    font-size: 1.65rem;
    color: #111827;
  }
</style>
"""
st.markdown(MINIMAL_CSS, unsafe_allow_html=True)

# Parameter penelitian sesuai Panduan INF12107
RANDOM_SEED = 42
ALPHA = 0.05
TARGET_MEAN_MS = 2000.0
SLA_MS = 3000.0
N_SIM = 10000

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV_CANDIDATES = [
    os.path.join(BASE_DIR, "..", "PROJECT_PROBSTAT_RIKER", "01_DATASET", "dataset_original.csv"),
    os.path.join(BASE_DIR, "dataset_original.csv"),
    os.path.join(BASE_DIR, "..", "FULL_WORKSPACE_RIKER_DEV", "PROJECT_PROBSTAT_RIKER", "01_DATASET", "dataset_original.csv"),
]

NUM_COLS = ["total_requests", "transfer_size_kb", "ttfb_ms", "dom_load_ms", "response_time_ms"]
PERIOD_COLORS = {"jam_sibuk": "#2563eb", "jam_transisi": "#f97316", "jam_sepi": "#16a34a"}


# ==============================================================================
# UTILITAS & PERHITUNGAN DATA (CACHED)
# ==============================================================================
def fmt_id(val: float, dec: int = 2) -> str:
    return f"{val:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_p(p: float) -> str:
    if pd.isna(p):
        return "-"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.6f}"


def interpret_corr(r: float) -> str:
    abs_r = abs(r)
    arah = "positif" if r >= 0 else "negatif"
    if abs_r < 0.20:
        kuat = "sangat lemah"
    elif abs_r < 0.40:
        kuat = "lemah"
    elif abs_r < 0.60:
        kuat = "sedang"
    elif abs_r < 0.80:
        kuat = "kuat"
    else:
        kuat = "sangat kuat"
    return f"{arah}, {kuat}"


def page_header(kicker: str, title: str, lead: str) -> None:
    st.markdown(
        f"""
        <div class="page-kicker">{kicker}</div>
        <h1 class="page-title">{title}</h1>
        <p class="page-lead">{lead}</p>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_and_analyze() -> dict:
    csv_path = ""
    for p in DEFAULT_CSV_CANDIDATES:
        norm = os.path.abspath(p)
        if os.path.exists(norm):
            csv_path = norm
            break
    if not csv_path:
        raise FileNotFoundError("File dataset_original.csv tidak ditemukan.")

    df_raw = pd.read_csv(csv_path)
    df = df_raw.copy()
    n_raw = len(df)
    n_timeout = int((df["error_flag"] == 1).sum())
    df = df[df["error_flag"] == 0]
    df["http_status"] = pd.to_numeric(df["http_status"], errors="coerce")
    n_http_err = int((df["http_status"].isna() | (df["http_status"] >= 400)).sum())
    df = df[df["http_status"] < 400]

    for col in NUM_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    before_num = len(df)
    df = df.dropna(subset=["total_requests", "transfer_size_kb", "response_time_ms"])
    df = df[(df["total_requests"] > 0) & (df["transfer_size_kb"] > 0) & (df["response_time_ms"] > 0)]
    n_invalid = before_num - len(df)

    before_dup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    n_dup = before_dup - len(df)

    w3c_ok = (
        int((df["ttfb_ms"] > df["dom_load_ms"]).sum()) == 0
        and int((df["dom_load_ms"] > df["response_time_ms"]).sum()) == 0
    )

    rt = df["response_time_ms"]
    data_rt = rt.values
    n_clean = len(df)
    mean_rt = float(rt.mean())
    med_rt = float(rt.median())
    std_rt = float(rt.std(ddof=1))
    se_rt = float(stats.sem(data_rt))
    t_crit_95 = float(stats.t.ppf(0.975, df=n_clean - 1))
    me_95 = t_crit_95 * se_rt
    ci_low, ci_high = mean_rt - me_95, mean_rt + me_95

    q1_rt, q3_rt = float(rt.quantile(0.25)), float(rt.quantile(0.75))
    iqr_rt = q3_rt - q1_rt
    low_iqr, up_iqr = q1_rt - 1.5 * iqr_rt, q3_rt + 1.5 * iqr_rt
    df_outliers = df[(rt < low_iqr) | (rt > up_iqr)].copy()

    # Distribusi & KS
    mu_norm, std_norm = stats.norm.fit(data_rt)
    ks_norm = stats.kstest(data_rt, stats.norm(loc=mu_norm, scale=std_norm).cdf)

    loc_exp, scale_exp = stats.expon.fit(data_rt, floc=0)
    ks_exp = stats.kstest(data_rt, stats.expon(loc=loc_exp, scale=scale_exp).cdf)

    shape_ln0, loc_ln0, scale_ln0 = stats.lognorm.fit(data_rt, floc=0)
    ks_ln0 = stats.kstest(data_rt, stats.lognorm(shape_ln0, loc=loc_ln0, scale=scale_ln0).cdf)

    shape_ln3, loc_ln3, scale_ln3 = stats.lognorm.fit(data_rt)
    ks_ln3 = stats.kstest(data_rt, stats.lognorm(shape_ln3, loc=loc_ln3, scale=scale_ln3).cdf)

    # Monte Carlo 10.000x
    sim_ln0 = stats.lognorm.rvs(shape_ln0, loc=loc_ln0, scale=scale_ln0, size=N_SIM, random_state=RANDOM_SEED)
    sim_ln3 = stats.lognorm.rvs(shape_ln3, loc=loc_ln3, scale=scale_ln3, size=N_SIM, random_state=RANDOM_SEED)

    # Bootstrap Median CI
    rng = np.random.default_rng(RANDOM_SEED)
    boot_meds = np.median(rng.choice(data_rt, size=(5000, n_clean), replace=True), axis=1)
    med_ci = (float(np.percentile(boot_meds, 2.5)), float(np.percentile(boot_meds, 97.5)))

    # Uji Hipotesis
    t_stat_1, p_two_1 = stats.ttest_1samp(data_rt, popmean=TARGET_MEAN_MS)
    p_one_right = float(p_two_1 / 2 if t_stat_1 > 0 else 1.0 - p_two_1 / 2)
    w_stat_1, p_wilcox_1 = stats.wilcoxon(data_rt - TARGET_MEAN_MS)

    g_sib = df[df["traffic_period"] == "jam_sibuk"]["response_time_ms"]
    g_trn = df[df["traffic_period"] == "jam_transisi"]["response_time_ms"]
    t_per, p_t_per = stats.ttest_ind(g_sib, g_trn, equal_var=False)
    u_per, p_u_per = stats.mannwhitneyu(g_sib, g_trn, alternative="two-sided")

    med_req = float(df["total_requests"].median())
    g_hi = df[df["total_requests"] > med_req]["response_time_ms"]
    g_lo = df[df["total_requests"] <= med_req]["response_time_ms"]
    t_req, p_t_req = stats.ttest_ind(g_hi, g_lo, equal_var=False)
    u_req, p_u_req = stats.mannwhitneyu(g_hi, g_lo, alternative="two-sided")

    # Regresi utama
    reg_main = stats.linregress(df["total_requests"].values, data_rt)
    df_no_out = df[df["response_time_ms"] <= up_iqr]
    reg_no_out = stats.linregress(df_no_out["total_requests"].values, df_no_out["response_time_ms"].values)
    reg_log = stats.linregress(df["total_requests"].values, np.log(data_rt))

    return {
        "df_raw": df_raw,
        "df": df,
        "df_outliers": df_outliers,
        "df_no_out": df_no_out,
        "n_raw": n_raw,
        "n_timeout": n_timeout,
        "n_http_err": n_http_err,
        "n_invalid": n_invalid,
        "n_dup": n_dup,
        "n_clean": n_clean,
        "w3c_ok": w3c_ok,
        "mean_rt": mean_rt,
        "med_rt": med_rt,
        "std_rt": std_rt,
        "se_rt": se_rt,
        "t_crit_95": t_crit_95,
        "me_95": me_95,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "med_ci": med_ci,
        "skew_rt": float(rt.skew()),
        "kurt_rt": float(rt.kurt()),
        "q1_rt": q1_rt,
        "q3_rt": q3_rt,
        "iqr_rt": iqr_rt,
        "low_iqr": low_iqr,
        "up_iqr": up_iqr,
        "ttfb_share": float((df["ttfb_ms"].mean() / mean_rt) * 100.0),
        "dist": {
            "norm": (mu_norm, std_norm, ks_norm),
            "expon": (loc_exp, scale_exp, ks_exp),
            "ln0": (shape_ln0, loc_ln0, scale_ln0, ks_ln0),
            "ln3": (shape_ln3, loc_ln3, scale_ln3, ks_ln3),
        },
        "sim_ln0": sim_ln0,
        "sim_ln3": sim_ln3,
        "prob_emp_3s": float(np.mean(data_rt > SLA_MS)),
        "prob_ln0_3s": float(np.mean(sim_ln0 > SLA_MS)),
        "prob_ln3_3s": float(np.mean(sim_ln3 > SLA_MS)),
        "k_emp_3s": int(np.sum(data_rt > SLA_MS)),
        "k_ln3_3s": int(np.sum(sim_ln3 > SLA_MS)),
        "k_ln0_3s": int(np.sum(sim_ln0 > SLA_MS)),
        "hyp": {
            "t1": float(t_stat_1), "p1": p_one_right, "w1": float(w_stat_1), "pw1": float(p_wilcox_1),
            "g_sib": g_sib, "g_trn": g_trn, "t_per": float(t_per), "p_t_per": float(p_t_per), "u_per": float(u_per), "p_u_per": float(p_u_per),
            "med_req": med_req, "g_hi": g_hi, "g_lo": g_lo, "t_req": float(t_req), "p_t_req": float(p_t_req), "u_req": float(u_req), "p_u_req": float(p_u_req),
        },
        "reg_main": reg_main,
        "reg_no_out": reg_no_out,
        "reg_log": reg_log,
    }


DATA = load_and_analyze()


def descriptive_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in NUM_COLS:
        s = df[col].dropna()
        q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
        rows.append(
            {
                "Variabel": col,
                "N": int(s.count()),
                "Mean": round(float(s.mean()), 2),
                "Median": round(float(s.median()), 2),
                "Modus": round(float(s.mode().iloc[0]), 2),
                "Min": round(float(s.min()), 2),
                "Q1": round(q1, 2),
                "Q3": round(q3, 2),
                "Max": round(float(s.max()), 2),
                "Varians": round(float(s.var(ddof=1)), 2),
                "Std Dev": round(float(s.std(ddof=1)), 2),
            }
        )
    return pd.DataFrame(rows)


# ==============================================================================
# HALAMAN 1: BERANDA
# ==============================================================================
def page_beranda() -> None:
    page_header(
        "Project Probabilitas & Statistika (INF12107)",
        "Seberapa Cepat Website PT PELNI (pelni.co.id)?",
        "Penelitian ini mengukur langsung 8 halaman resmi pelni.co.id untuk melihat kecepatan buka halaman, penyebab lambatnya, dan seberapa sering pengguna menemui waktu tunggu lebih dari 3 detik.",
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rata-rata Waktu Muat", f"{fmt_id(DATA['mean_rt']/1000, 2)} detik", f"Nilai tengahnya {fmt_id(DATA['med_rt']/1000, 2)} detik")
    c2.metric("Habis di Server (TTFB)", f"{fmt_id(DATA['ttfb_share'], 1)}%", f"Rata-rata {fmt_id(DATA['df']['ttfb_ms'].mean(), 0)} ms")
    c3.metric("Kunjungan > 3 Detik", f"{fmt_id(DATA['prob_emp_3s']*100, 2)}%", f"{DATA['k_emp_3s']} dari {DATA['n_clean']} akses")
    c4.metric("Data Valid Dianalisis", f"{DATA['n_clean']} data", f"dari {DATA['n_raw']} percobaan")

    st.markdown("### Inti Hasil dalam 30 Detik")
    st.markdown(
        f"""
        <div class="note-card">
          • <strong>Sehari-hari cukup cepat, tapi kadang lemot mendadak:</strong> Separuh kunjungan selesai di bawah <strong>1,78 detik</strong>, tetapi ada <strong>{len(DATA['df_outliers'])} kejadian lonjakan ekstrem</strong> (sampai 23 detik!) yang bikin rata-rata naik ke <strong>2,30 detik</strong>.<br>
          • <strong>Masalah terbesar ada di server, bukan cuma gambar besar:</strong> Hampir <strong>60%</strong> total waktu muat habis hanya untuk menunggu jawaban pertama dari server (TTFB).<br>
          • <strong>Jam sibuk siang hari jauh lebih tidak stabil:</strong> Seluruh 46 lonjakan lambat terjadi pada <code>jam_sibuk</code> (14:00–16:59 WIB). Masuk jam 5 sore (<code>jam_transisi</code>), waktu muat jauh lebih stabil dan cepat.<br>
          • <strong>Halaman beranda (<code>/</code>) paling berat:</strong> Ukurannya sekitar <strong>4,1 MB</strong> (~54 file/request), hampir 2 kali lipat ukuran 7 halaman lainnya.
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns([1.2, 1.0])
    with col_a:
        st.markdown("#### Anggota Kelompok Riker")
        team_df = pd.DataFrame(
            [
                ["Siti Muharramah (Ketua)", "2401020116"],
                ["Muhammad Agus Farhan Talib", "2401020111"],
                ["Ridho Ramadani E", "2401020121"],
                ["Mohd Ikhsan Sadillah", "2401020133"],
            ],
            columns=["Nama Mahasiswa", "NIM"],
        )
        st.dataframe(team_df, width="stretch", hide_index=True)

    with col_b:
        st.markdown("#### Unduh Data Hasil Analisis")
        st.caption("File bersih siap pakai untuk dicek ulang atau dibuka di Excel / Colab.")
        st.download_button(
            "Unduh dataset_cleaned.csv (512 baris)",
            data=DATA["df"].to_csv(index=False).encode("utf-8"),
            file_name="dataset_cleaned.csv",
            mime="text/csv",
            width="stretch",
        )
        summary_json = {
            "n_raw": DATA["n_raw"],
            "n_clean": DATA["n_clean"],
            "mean_rt_ms": round(DATA["mean_rt"], 2),
            "median_rt_ms": round(DATA["med_rt"], 2),
            "ttfb_share_pct": round(DATA["ttfb_share"], 2),
            "n_outliers": len(DATA["df_outliers"]),
            "prob_emp_gt_3s_pct": round(DATA["prob_emp_3s"] * 100, 2),
            "prob_mc_shifted_gt_3s_pct": round(DATA["prob_ln3_3s"] * 100, 2),
            "ci95_mean": [round(DATA["ci_low"], 2), round(DATA["ci_high"], 2)],
            "reg_r2_pct": round(float(DATA["reg_main"].rvalue ** 2 * 100), 2),
        }
        st.download_button(
            "Unduh ringkasan_hasil.json",
            data=json.dumps(summary_json, indent=2, ensure_ascii=False).encode("utf-8"),
            file_name="ringkasan_hasil_pelni.json",
            mime="application/json",
            width="stretch",
        )

    with st.expander("Lihat arti tiap kolom data (bahasa sederhana)"):
        st.markdown(
            """
            - **`total_requests`**: Berapa banyak file (gambar, CSS, JS, dll.) yang diminta browser untuk membuka 1 halaman.
            - **`transfer_size_kb`**: Total berat/ukuran file yang diunduh (dalam KB).
            - **`ttfb_ms`**: *Time to First Byte* — berapa lama browser menunggu jawaban pertama dari server.
            - **`dom_load_ms`**: Waktu sampai kerangka dasar halaman selesai disusun browser.
            - **`response_time_ms`**: Total waktu tunggu sampai seluruh halaman terbuka tuntas (variabel utama yang diteliti).
            """
        )


# ==============================================================================
# HALAMAN 2: DATA & RINGKASAN (PERTEMUAN 12)
# ==============================================================================
def page_data() -> None:
    page_header(
        "Pertemuan 12 • Pembersihan Data & Statistik Dasar",
        "Data & Ringkasan Angka",
        "Sebelum dihitung, data mentah disaring dulu dari percobaan yang gagal (timeout dan batas server HTTP 429) agar angka yang keluar benar-benar mencerminkan halaman yang berhasil dibuka.",
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("Data Mentah Direkam", f"{DATA['n_raw']} baris", "10 Des 2026 • 14:02–17:18 WIB")
    m2.metric("Data Error Dibuang", f"{DATA['n_timeout'] + DATA['n_http_err']} baris", f"{DATA['n_timeout']} timeout + {DATA['n_http_err']} HTTP 429")
    m3.metric("Data Bersih Siap Hitung", f"{DATA['n_clean']} baris", "0 duplikat • urutan waktu valid")

    st.markdown("### Ringkasan Statistik Seluruh Variabel")
    st.dataframe(descriptive_table(DATA["df"]), width="stretch", hide_index=True)

    st.markdown(
        f"""
        <div class="note-card">
          <strong>Cara baca singkatnya:</strong> Rata-rata waktu muat (<strong>{fmt_id(DATA['mean_rt'])} ms</strong>) jauh lebih tinggi
          dari nilai tengahnya (<strong>{fmt_id(DATA['med_rt'])} ms</strong>). Ini tanda khas adanya beberapa kali akses yang tiba-tiba sangat lambat
          hingga <strong>{fmt_id(float(DATA['df']['response_time_ms'].max()))} ms</strong>.
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([1.35, 1.0])
    with col1:
        st.markdown("### Halaman Mana yang Paling Lambat?")
        page_df = (
            DATA["df"]
            .groupby("page_path")
            .agg(
                Jumlah=("response_time_ms", "count"),
                Rata_Request=("total_requests", "mean"),
                Ukuran_KB=("transfer_size_kb", "mean"),
                Median_ms=("response_time_ms", "median"),
                Mean_ms=("response_time_ms", "mean"),
            )
            .round(1)
            .sort_values("Median_ms", ascending=True)
            .reset_index()
        )
        fig = px.bar(
            page_df,
            x="Median_ms",
            y="page_path",
            orientation="h",
            color="Ukuran_KB",
            color_continuous_scale="Blues",
            text="Median_ms",
            labels={"Median_ms": "Median Waktu Muat (ms)", "page_path": "", "Ukuran_KB": "Ukuran (KB)"},
        )
        fig.update_traces(texttemplate="%{text:.0f} ms", textposition="outside")
        fig.update_layout(height=360, margin=dict(l=10, r=45, t=15, b=10), plot_bgcolor="#ffffff")
        st.plotly_chart(fig, width="stretch")

    with col2:
        st.markdown("### Perbandingan Jam Sibuk vs Jam Transisi")
        per_df = (
            DATA["df"]
            .groupby("traffic_period")["response_time_ms"]
            .agg(Jumlah="count", Mean="mean", Median="median", Max="max")
            .round(1)
            .reset_index()
        )
        st.dataframe(per_df, width="stretch", hide_index=True)
        st.caption(
            "Pada `jam_transisi` (17:00–17:18 WIB), waktu muat paling lama cuma **2.607 ms** — tidak pernah terjadi lonjakan parah seperti di `jam_sibuk`."
        )

    with st.expander("Lihat isi dataset mentah & bersih"):
        t1, t2 = st.tabs([f"Data Bersih ({DATA['n_clean']})", f"Data Mentah ({DATA['n_raw']})"])
        with t1:
            st.dataframe(DATA["df"], width="stretch")
        with t2:
            st.dataframe(DATA["df_raw"], width="stretch")


# ==============================================================================
# HALAMAN 3: GRAFIK & POLA / EDA (PERTEMUAN 13)
# ==============================================================================
def page_eda() -> None:
    page_header(
        "Pertemuan 13 • Exploratory Data Analysis (EDA)",
        "Grafik & Pola Data",
        "Melihat bentuk sebaran data secara visual supaya kita tahu kapan website terasa normal, kapan terjadi lonjakan ekstrem (outlier), dan bagaimana hubungan ukuran halaman dengan waktu muat.",
    )

    rt = DATA["df"]["response_time_ms"]
    t_hist, t_box, t_scat = st.tabs(["1. Bentuk Distribusi", "2. Outlier & Per Halaman", "3. Pola Hubungan (Scatter)"])

    with t_hist:
        fig_h = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=(
                f"Seluruh Data (Menceng Kanan, Skew = {DATA['skew_rt']:.2f})",
                "Diperbesar pada Data Normal (≤ 5.000 ms • 95,9% data)",
            ),
        )
        fig_h.add_trace(go.Histogram(x=rt, nbinsx=45, marker_color="#2563eb", opacity=0.82), row=1, col=1)
        fig_h.add_trace(go.Histogram(x=rt[rt <= 5000], nbinsx=30, marker_color="#3b82f6", opacity=0.85), row=1, col=2)
        for col_i in (1, 2):
            fig_h.add_vline(x=DATA["mean_rt"], line_dash="dash", line_color="#dc2626", annotation_text=f"Mean {DATA['mean_rt']:.0f}", row=1, col=col_i)
            fig_h.add_vline(x=DATA["med_rt"], line_dash="dashdot", line_color="#16a34a", annotation_text=f"Median {DATA['med_rt']:.0f}", annotation_position="top left", row=1, col=col_i)
        fig_h.update_xaxes(title_text="Waktu Muat (ms)")
        fig_h.update_yaxes(title_text="Jumlah Akses")
        fig_h.update_layout(height=410, showlegend=False, plot_bgcolor="#ffffff", margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig_h, width="stretch")

        st.markdown(
            """
            <div class="note-card">
              <strong>Artinya:</strong> Mayoritas halaman sebenarnya terbuka di rentang <strong>1.300–2.200 ms</strong> (gunung tinggi di kiri),
              tetapi ada ekor tipis yang memanjang jauh ke kanan karena beberapa kali halaman melambat drastis.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with t_box:
        fig_b = make_subplots(rows=1, cols=3, subplot_titles=("Jumlah Request", "Ukuran Transfer (KB)", "Waktu Muat (ms)"))
        for i, (col_name, clr) in enumerate([("total_requests", "#2563eb"), ("transfer_size_kb", "#f97316"), ("response_time_ms", "#16a34a")], start=1):
            fig_b.add_trace(go.Box(y=DATA["df"][col_name], marker_color=clr, name=col_name), row=1, col=i)
        fig_b.update_layout(height=360, showlegend=False, plot_bgcolor="#ffffff", margin=dict(l=20, r=20, t=40, b=15))
        st.plotly_chart(fig_b, width="stretch")

        st.markdown(
            f"""
            <div class="note-card">
              <strong>Temuan Outlier (Aturan IQR):</strong> Batas normal atas adalah <code>Q3 + 1,5 × IQR = {fmt_id(DATA['up_iqr'])} ms</code>.
              Ada <strong>{len(DATA['df_outliers'])} data ({fmt_id(len(DATA['df_outliers'])/DATA['n_clean']*100)}%)</strong> yang melewati batas ini,
              dan <strong>semuanya terjadi di jam sibuk</strong>. Data ini tetap disimpan karena benar-benar terjadi di dunia nyata.
            </div>
            """,
            unsafe_allow_html=True,
        )

        page_ord = DATA["df"].groupby("page_path")["response_time_ms"].median().sort_values().index.tolist()
        fig_p = px.box(
            DATA["df"],
            x="response_time_ms",
            y="page_path",
            category_orders={"page_path": page_ord},
            color="traffic_period",
            color_discrete_map=PERIOD_COLORS,
            labels={"response_time_ms": "Waktu Muat (ms)", "page_path": "", "traffic_period": "Periode"},
            title="Perbandingan Sebaran Tiap Halaman (Zoom ≤ 7.000 ms)",
        )
        fig_p.update_xaxes(range=[0, 7000])
        fig_p.add_vline(x=TARGET_MEAN_MS, line_dash="dash", line_color="#16a34a")
        fig_p.update_layout(height=390, plot_bgcolor="#ffffff", margin=dict(l=10, r=15, t=45, b=10))
        st.plotly_chart(fig_p, width="stretch")

        with st.expander(f"Lihat 10 data paling lambat (dari {len(DATA['df_outliers'])} outlier)"):
            cols_o = ["observation_id", "timestamp_wib", "traffic_period", "page_path", "total_requests", "ttfb_ms", "response_time_ms"]
            st.dataframe(DATA["df_outliers"].nlargest(10, "response_time_ms")[cols_o], width="stretch", hide_index=True)

    with t_scat:
        x_pick = st.selectbox(
            "Pilih faktor yang ingin dibandingkan dengan Waktu Muat:",
            options=["total_requests", "transfer_size_kb", "ttfb_ms"],
            format_func=lambda c: {
                "total_requests": "Jumlah HTTP Request (total_requests)",
                "transfer_size_kb": "Ukuran Transfer Data (transfer_size_kb)",
                "ttfb_ms": "Waktu Tunggu Awal Server (ttfb_ms)",
            }[c],
        )
        fig_s = px.scatter(
            DATA["df"],
            x=x_pick,
            y="response_time_ms",
            color="traffic_period",
            color_discrete_map=PERIOD_COLORS,
            hover_data=["page_path", "total_requests", "transfer_size_kb", "ttfb_ms", "response_time_ms"],
            opacity=0.75,
            labels={x_pick: x_pick, "response_time_ms": "Waktu Muat (ms)", "traffic_period": "Periode"},
        )
        fig_s.update_traces(marker=dict(size=7.5, line=dict(width=0.5, color="white")))
        fig_s.update_layout(height=420, plot_bgcolor="#ffffff", margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_s, width="stretch")
        st.caption("Arahkan kursor ke titik mana saja untuk melihat detail halaman dan waktunya. Titik oranye (`jam_transisi`) selalu terkumpul rapi di bawah.")


# ==============================================================================
# HALAMAN 4: PROBABILITAS & UJI HIPOTESIS (DENGAN RUMUS & LANGKAH PENYELESAIAN)
# ==============================================================================
def page_probabilitas() -> None:
    page_header(
        "Pertemuan 14 • Probabilitas, Simulasi & Inferensi",
        "Probabilitas, Rumus & Tahapan Hitung",
        "Setiap bagian di bawah dilengkapi rumus yang digunakan serta langkah penyelesaiannya menggunakan angka asli dari 512 data pelni.co.id.",
    )

    t1, t2, t3, t4, t5 = st.tabs(
        [
            "1. Uji Distribusi (KS)",
            "2. Simulasi Monte Carlo",
            "3. Peluang Error (Binomial)",
            "4. Rentang CI 95%",
            "5. Uji Hipotesis",
        ]
    )

    d_norm = DATA["dist"]["norm"]
    d_exp = DATA["dist"]["expon"]
    d_ln0 = DATA["dist"]["ln0"]
    d_ln3 = DATA["dist"]["ln3"]
    data_rt = DATA["df"]["response_time_ms"].values

    # ---- TAB 1: UJI DISTRIBUSI & KS ----
    with t1:
        st.markdown("#### Rumus yang Dipakai")
        c_f1, c_f2 = st.columns(2)
        with c_f1:
            st.caption("1) Kurva **Shifted Lognormal (3-parameter)** untuk waktu muat ($x > \\gamma$):")
            st.latex(r"f(x) = \frac{1}{(x - \gamma)\,\sigma\sqrt{2\pi}} \exp\!\left(-\frac{[\ln(x - \gamma) - \mu]^2}{2\sigma^2}\right)")
        with c_f2:
            st.caption("2) **Uji Kolmogorov-Smirnov (KS)** mengukur jarak terbesar antara data asli vs kurva rumus:")
            st.latex(r"D = \max_{x}\;\left|F_n(x) - F(x)\right|")

        st.markdown(
            f"""
            <div class="step-card">
              <div class="step-title">Tahapan Penyelesaiannya</div>
              <strong>Langkah 1 — Cari parameter tiap kurva dari 512 data:</strong><br>
              Untuk <em>Shifted Lognormal</em> diperoleh geseran dasar <code>γ (loc) = {fmt_id(d_ln3[1])} ms</code> (waktu minimal jaringan+server),
              <code>σ (shape) = {d_ln3[0]:.4f}</code>, dan <code>scale = {fmt_id(d_ln3[2])} ms</code>.<br>
              <strong>Langkah 2 — Hitung jarak terbesar <code>D</code> (KS Statistic):</strong><br>
              Bandingkan kurva kumulatif data asli <code>F_n(x)</code> dengan 4 kandidat rumus (Shifted Lognormal, Lognormal <code>loc=0</code>, Normal, Eksponensial).<br>
              <strong>Langkah 3 — Ambil keputusan (<code>α = 0,05</code>):</strong><br>
              Kurva dianggap cocok jika <code>p-value ≥ 0,05</code>. Hasilnya, <strong>hanya Shifted Lognormal yang lolos</strong>
              (<code>KS = {d_ln3[3].statistic:.4f}</code>, <code>p = {fmt_p(d_ln3[3].pvalue)}</code>). Lognormal <code>loc=0</code> ditolak (<code>p = {fmt_p(d_ln0[3].pvalue)}</code>)
              karena memaksa waktu mulai dari 0 ms padahal minimum aslinya 1.299 ms.
            </div>
            """,
            unsafe_allow_html=True,
        )

        dist_tbl = pd.DataFrame(
            [
                ["Shifted Lognormal (3-param)", round(float(d_ln3[3].statistic), 4), fmt_p(float(d_ln3[3].pvalue)), "Cocok (Lolos KS)"],
                ["Lognormal (2-param, loc=0)", round(float(d_ln0[3].statistic), 4), fmt_p(float(d_ln0[3].pvalue)), "Tidak lolos (p < 0,05)"],
                ["Normal", round(float(d_norm[2].statistic), 4), fmt_p(float(d_norm[2].pvalue)), "Tidak lolos"],
                ["Eksponensial (loc=0)", round(float(d_exp[2].statistic), 4), fmt_p(float(d_exp[2].pvalue)), "Tidak lolos"],
            ],
            columns=["Model Distribusi", "KS Statistic (D)", "p-value", "Kesimpulan"],
        )
        st.dataframe(dist_tbl, width="stretch", hide_index=True)

        xg = np.linspace(float(data_rt.min()), 5500.0, 320)
        fig_pdf = go.Figure()
        fig_pdf.add_trace(go.Histogram(x=data_rt[data_rt <= 5500], histnorm="probability density", nbinsx=34, marker_color="#cbd5e1", name="Data Asli"))
        fig_pdf.add_trace(go.Scatter(x=xg, y=stats.lognorm.pdf(xg, d_ln3[0], d_ln3[1], d_ln3[2]), mode="lines", line=dict(color="#16a34a", width=2.8), name="Shifted Lognormal (Cocok)"))
        fig_pdf.add_trace(go.Scatter(x=xg, y=stats.lognorm.pdf(xg, d_ln0[0], d_ln0[1], d_ln0[2]), mode="lines", line=dict(color="#2563eb", width=2.0, dash="dash"), name="Lognormal loc=0"))
        fig_pdf.add_trace(go.Scatter(x=xg, y=stats.norm.pdf(xg, d_norm[0], d_norm[1]), mode="lines", line=dict(color="#dc2626", width=1.8, dash="dot"), name="Normal"))
        fig_pdf.update_layout(
            title="Perbandingan Kurva Rumus vs Data Asli (Zoom 1.000–5.500 ms)",
            xaxis_title="Waktu Muat (ms)",
            yaxis_title="Kepadatan (Density)",
            height=380,
            plot_bgcolor="#ffffff",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_pdf, width="stretch")

    # ---- TAB 2: SIMULASI MONTE CARLO ----
    with t2:
        st.markdown("#### Rumus yang Dipakai")
        st.latex(r"\hat{P}(\text{Response Time} > 3000) = \frac{1}{N_{\text{sim}}} \sum_{i=1}^{N_{\text{sim}}} \mathbb{I}(Y_i > 3000), \qquad N_{\text{sim}} = 10.000")

        st.markdown(
            f"""
            <div class="step-card">
              <div class="step-title">Tahapan Penyelesaiannya</div>
              <strong>Langkah 1 — Tentukan ambang lambat (SLA):</strong> Dipilih batas <strong>3.000 ms (3 detik)</strong>.<br>
              <strong>Langkah 2 — Hitung peluang dari data asli (empiris):</strong> Dari 512 data, ada <strong>{DATA['k_emp_3s']} akses</strong> yang &gt; 3.000 ms → <code>{DATA['k_emp_3s']} / 512 = {fmt_id(DATA['prob_emp_3s']*100)}%</code>.<br>
              <strong>Langkah 3 — Simulasikan 10.000 kunjungan di komputer (<code>seed = 42</code>):</strong> Bangkitkan 10.000 angka acak mengikuti kurva <em>Shifted Lognormal</em>.<br>
              <strong>Langkah 4 — Hitung persentasenya:</strong> Didapat <strong>{DATA['k_ln3_3s']:,} dari 10.000</strong> simulasi melewati 3.000 ms → <strong>{fmt_id(DATA['prob_ln3_3s']*100)}%</strong>
              (jauh lebih dekat ke data asli <strong>9,96%</strong> dibanding Lognormal <code>loc=0</code> yang meleset ke <strong>{fmt_id(DATA['prob_ln0_3s']*100)}%</strong>).
            </div>
            """,
            unsafe_allow_html=True,
        )

        mc_rows = []
        for thr in [2000.0, 3000.0, 5000.0]:
            mc_rows.append(
                [
                    f"> {thr:,.0f} ms",
                    f"{fmt_id(float(np.mean(data_rt > thr)*100))}%",
                    f"{fmt_id(float(np.mean(DATA['sim_ln3'] > thr)*100))}%",
                    f"{fmt_id(float(np.mean(DATA['sim_ln0'] > thr)*100))}%",
                ]
            )
        st.dataframe(
            pd.DataFrame(mc_rows, columns=["Batas Waktu", "Data Asli (Empiris)", "Simulasi Shifted Lognormal", "Simulasi Lognormal loc=0"]),
            width="stretch",
            hide_index=True,
        )

        x_emp = np.sort(data_rt)
        y_emp = np.arange(1, len(x_emp) + 1) / len(x_emp)
        x_s3 = np.sort(DATA["sim_ln3"])[::20]
        y_s3 = np.linspace(0, 1, len(x_s3))
        x_s0 = np.sort(DATA["sim_ln0"])[::20]
        y_s0 = np.linspace(0, 1, len(x_s0))

        fig_ecdf = go.Figure()
        fig_ecdf.add_trace(go.Scatter(x=x_emp, y=y_emp, mode="lines", line=dict(color="#111827", width=2.6), name="Data Asli (N=512)"))
        fig_ecdf.add_trace(go.Scatter(x=x_s3, y=y_s3, mode="lines", line=dict(color="#16a34a", width=2.2, dash="dash"), name="Simulasi Shifted Lognormal"))
        fig_ecdf.add_trace(go.Scatter(x=x_s0, y=y_s0, mode="lines", line=dict(color="#2563eb", width=1.8, dash="dot"), name="Simulasi Lognormal loc=0"))
        fig_ecdf.add_vline(x=SLA_MS, line_dash="dashdot", line_color="#dc2626", annotation_text="Batas 3.000 ms")
        fig_ecdf.update_xaxes(range=[1000, 6500], title="Waktu Muat (ms)")
        fig_ecdf.update_yaxes(title="Peluang Kumulatif P(X ≤ x)")
        fig_ecdf.update_layout(height=360, plot_bgcolor="#ffffff", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fig_ecdf, width="stretch")

    # ---- TAB 3: DISTRIBUSI BINOMIAL ----
    with t3:
        n_fail = DATA["n_raw"] - DATA["n_clean"]
        p_fail = n_fail / DATA["n_raw"]
        n_trial = 20
        p0_fail = float((1 - p_fail) ** n_trial)
        p_ge1 = 1.0 - p0_fail

        st.markdown("#### Rumus yang Dipakai (Distribusi Binomial)")
        st.latex(r"P(X = k) = \binom{n}{k} p^k (1 - p)^{n-k} \qquad \Longrightarrow \qquad P(X \ge 1) = 1 - P(X = 0) = 1 - (1 - p)^n")

        st.markdown(
            f"""
            <div class="step-card">
              <div class="step-title">Tahapan Penyelesaiannya (Jika Pengguna Membuka 20 Halaman Berturut-turut)</div>
              <strong>Langkah 1 — Hitung peluang gagal 1 kali akses (<code>p</code>):</strong><br>
              Dari 540 percobaan mentah, ada <strong>{n_fail} kali gagal</strong> (23 timeout + 5 HTTP 429) → <code>p = {n_fail} / 540 = {p_fail:.4f}</code> (<strong>{fmt_id(p_fail*100)}%</strong>).<br>
              <strong>Langkah 2 — Hitung peluang 20 kali akses lancar semua (<code>k = 0</code>):</strong><br>
              <code>P(X = 0) = (1 - {p_fail:.4f})²⁰ = ({1-p_fail:.4f})²⁰ = {p0_fail:.4f}</code> (<strong>{fmt_id(p0_fail*100)}%</strong>).<br>
              <strong>Langkah 3 — Hitung peluang kena error minimal 1 kali (<code>k ≥ 1</code>):</strong><br>
              <code>P(X ≥ 1) = 1 - {p0_fail:.4f} = {p_ge1:.4f}</code> → <strong>{fmt_id(p_ge1*100)}%</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )

        ks = np.arange(0, 7)
        pmfs = stats.binom.pmf(ks, n=n_trial, p=p_fail) * 100
        fig_bin = px.bar(
            x=ks,
            y=pmfs,
            text=[f"{v:.1f}%" for v in pmfs],
            labels={"x": "Berapa Kali Kena Error dalam 20 Akses (k)", "y": "Peluang (%)"},
            color_discrete_sequence=["#2563eb"],
        )
        fig_bin.update_traces(textposition="outside")
        fig_bin.update_layout(height=340, plot_bgcolor="#ffffff", margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_bin, width="stretch")

    # ---- TAB 4: CONFIDENCE INTERVAL 95% ----
    with t4:
        st.markdown("#### Rumus yang Dipakai (Confidence Interval 95% Rata-rata)")
        st.latex(r"\text{CI}_{95\%} = \bar{x} \;\pm\; t_{\alpha/2,\; n-1} \cdot \frac{s}{\sqrt{n}}")

        st.markdown(
            f"""
            <div class="step-card">
              <div class="step-title">Tahapan Penyelesaiannya</div>
              <strong>Langkah 1 — Siapkan angka dasar dari sampel:</strong>
              <code>n = {DATA['n_clean']}</code>, rata-rata <code>x̄ = {fmt_id(DATA['mean_rt'])} ms</code>, standar deviasi <code>s = {fmt_id(DATA['std_rt'])} ms</code>.<br>
              <strong>Langkah 2 — Hitung <em>Standard Error</em> (SE):</strong>
              <code>SE = s / √n = {fmt_id(DATA['std_rt'])} / √512 = {fmt_id(DATA['se_rt'])} ms</code>.<br>
              <strong>Langkah 3 — Cari nilai kritis <code>t</code> untuk keyakinan 95% (<code>df = 511</code>):</strong>
              <code>t = {DATA['t_crit_95']:.4f}</code> → Margin Error = <code>{DATA['t_crit_95']:.4f} × {fmt_id(DATA['se_rt'])} = {fmt_id(DATA['me_95'])} ms</code>.<br>
              <strong>Langkah 4 — Tentukan batas bawah &amp; atas:</strong>
              <code>{fmt_id(DATA['mean_rt'])} ± {fmt_id(DATA['me_95'])}</code> → <strong>[{fmt_id(DATA['ci_low'])}; {fmt_id(DATA['ci_high'])}] ms</strong>.<br>
              <em>Artinya: kita 95% yakin rata-rata asli waktu muat pelni.co.id berada di rentang 2,11 hingga 2,49 detik (di atas target 2 detik).</em>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Wilson CI proporsi
        p_hat = DATA["prob_emp_3s"]
        z95 = float(stats.norm.ppf(0.975))
        dn = 1 + z95**2 / DATA["n_clean"]
        ctr = (p_hat + z95**2 / (2 * DATA["n_clean"])) / dn
        hlf = (z95 * np.sqrt((p_hat * (1 - p_hat) + z95**2 / (4 * DATA["n_clean"])) / DATA["n_clean"])) / dn

        est_tbl = pd.DataFrame(
            [
                ["Rata-rata (Mean)", f"{fmt_id(DATA['mean_rt'])} ms", f"{fmt_id(DATA['ci_low'])} – {fmt_id(DATA['ci_high'])} ms", "Distribusi-t"],
                ["Nilai Tengah (Median)", f"{fmt_id(DATA['med_rt'])} ms", f"{fmt_id(DATA['med_ci'][0])} – {fmt_id(DATA['med_ci'][1])} ms", "Bootstrap 5.000×"],
                ["Persentase > 3.000 ms", f"{fmt_id(p_hat*100)}%", f"{fmt_id((ctr-hlf)*100)}% – {fmt_id((ctr+hlf)*100)}%", "Wilson Score"],
            ],
            columns=["Yang Diestimasi", "Nilai Sampel", "Rentang Keyakinan 95%", "Metode"],
        )
        st.dataframe(est_tbl, width="stretch", hide_index=True)

    # ---- TAB 5: UJI HIPOTESIS ----
    with t5:
        h = DATA["hyp"]
        st.markdown(
            """
            <div class="note-card">
              <strong>Aturan main mudahnya (<code>α = 0,05</code>):</strong>
              Kalau <code>p-value &lt; 0,05</code> → <strong>Tolak H0</strong> (perbedaan/kenaikan terbukti nyata secara statistik, bukan kebetulan).
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### A. Uji 1 — Apakah Rata-rata Melebihi Target 2.000 ms?")
        st.latex(r"H_0: \mu \le 2000 \quad \text{vs} \quad H_1: \mu > 2000 \qquad\qquad t = \frac{\bar{x} - \mu_0}{s / \sqrt{n}}")
        st.markdown(
            f"""
            <div class="step-card">
              <strong>Langkah hitung:</strong><br>
              1. Masukkan angka ke rumus: <code>t = ({fmt_id(DATA['mean_rt'])} - 2.000) / {fmt_id(DATA['se_rt'])} = {h['t1']:.4f}</code>.<br>
              2. Didapat <code>p-value = {fmt_p(h['p1'])}</code> (jauh lebih kecil dari <code>0,05</code>).<br>
              3. <strong>Keputusan: Tolak H0.</strong> Rata-rata waktu muat terbukti secara statistik melebihi 2 detik.<br>
              <em>Catatan tambahan (Uji Wilcoxon):</em> Untuk <strong>nilai tengah (median = 1.781,55 ms)</strong> justru berada di bawah 2 detik (<code>p = {fmt_p(h['pw1'])}</code>). Jadi rata-rata melewati 2 detik gara-gara lonjakan lemot sesekali.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### B. Uji 2A & 2B — Perbandingan Dua Kelompok (Welch t-test & Mann-Whitney U)")
        st.latex(r"t_{\text{Welch}} = \frac{\bar{x}_1 - \bar{x}_2}{\sqrt{\frac{s_1^2}{n_1} + \frac{s_2^2}{n_2}}}")
        st.markdown(
            f"""
            <div class="step-card">
              <strong>Kenapa pakai 2 uji sekaligus (Welch + Mann-Whitney U)?</strong><br>
              Welch membandingkan rata-rata dua kelompok tanpa mewajibkan varians sama, sedangkan <strong>Mann-Whitney U</strong> membandingkan urutan/peringkat data sehingga <strong>kebal terhadap 46 outlier</strong>.<br><br>
              <strong>• Uji 2A (Jam Sibuk vs Jam Transisi):</strong><br>
              Mean <code>{fmt_id(h['g_sib'].mean())} ms</code> vs <code>{fmt_id(h['g_trn'].mean())} ms</code> → Welch <code>t = {h['t_per']:.4f}</code> (<code>p = {fmt_p(h['p_t_per'])}</code>),
              Mann-Whitney <code>U = {fmt_id(h['u_per'], 1)}</code> (<code>p = {fmt_p(h['p_u_per'])}</code>) → <strong>Tolak H0 (Jam sibuk nyata lebih lambat!)</strong>.<br><br>
              <strong>• Uji 2B (Halaman &gt; 37 Request vs ≤ 37 Request):</strong><br>
              Median <code>{fmt_id(h['g_hi'].median())} ms</code> vs <code>{fmt_id(h['g_lo'].median())} ms</code> → Welch <code>t = {h['t_req']:.4f}</code> (<code>p = {fmt_p(h['p_t_req'])}</code>),
              Mann-Whitney <code>U = {fmt_id(h['u_req'], 1)}</code> (<code>p = {fmt_p(h['p_u_req'])}</code>) → <strong>Tolak H0 (Halaman banyak request nyata lebih lambat!)</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )

        df_grp = DATA["df"].assign(
            grup=np.where(
                DATA["df"]["total_requests"] > h["med_req"],
                f"Banyak Request (> 37 • n={len(h['g_hi'])})",
                f"Sedikit Request (≤ 37 • n={len(h['g_lo'])})",
            )
        )
        fig_u = px.box(
            df_grp,
            x="grup",
            y="response_time_ms",
            color="grup",
            color_discrete_sequence=["#2563eb", "#f97316"],
            labels={"grup": "", "response_time_ms": "Waktu Muat (ms)"},
            title="Visualisasi Uji 2B: Halaman Sedikit Request vs Banyak Request (Zoom ≤ 8.000 ms)",
        )
        fig_u.update_yaxes(range=[0, 8000])
        fig_u.add_hline(y=TARGET_MEAN_MS, line_dash="dash", line_color="#16a34a", annotation_text="Target 2.000 ms")
        fig_u.update_layout(height=360, showlegend=False, plot_bgcolor="#ffffff")
        st.plotly_chart(fig_u, width="stretch")


# ==============================================================================
# HALAMAN 5: KORELASI & REGRESI (PERTEMUAN 15)
# ==============================================================================
def page_regresi() -> None:
    page_header(
        "Pertemuan 15 • Hubungan & Prediksi",
        "Korelasi & Regresi Linear",
        "Melihat seberapa kuat hubungan antara jumlah request dan ukuran file terhadap waktu muat, lalu membangun rumus garis prediksi sederhana.",
    )

    t_cor, t_reg, t_sens = st.tabs(["1. Korelasi & Heatmap", "2. Rumus Regresi (Y = a + bX)", "3. Cek Error & Dampak Outlier"])
    df = DATA["df"]
    rt = df["response_time_ms"]

    with t_cor:
        rows = []
        for x_col in ["total_requests", "transfer_size_kb", "ttfb_ms", "dom_load_ms"]:
            rp, pp = stats.pearsonr(df[x_col], rt)
            rs, ps = stats.spearmanr(df[x_col], rt)
            rows.append([x_col, round(float(rp), 4), fmt_p(float(pp)), interpret_corr(float(rp)), round(float(rs), 4), interpret_corr(float(rs))])
        st.dataframe(
            pd.DataFrame(rows, columns=["Variabel X", "Pearson r", "p-value", "Arti Pearson", "Spearman ρ", "Arti Spearman"]),
            width="stretch",
            hide_index=True,
        )

        st.markdown(
            """
            <div class="note-card">
              <strong>Kenapa Pearson terlihat "lemah" (0,20) tapi Spearman "sedang–kuat" (0,49–0,80)?</strong><br>
              Pearson mudah terganggu oleh beberapa angka lonjakan ekstrem (23 detik), sedangkan Spearman menilai urutan data sehingga
              lebih jujur menunjukkan bahwa makin banyak request dan makin lambat TTFB, waktu muat makin lama.
            </div>
            """,
            unsafe_allow_html=True,
        )

        hc1, hc2 = st.columns(2)
        with hc1:
            fig_hp = px.imshow(df[NUM_COLS].corr(method="pearson").round(2), text_auto=True, zmin=-1, zmax=1, color_continuous_scale="RdBu_r", title="Heatmap Pearson")
            fig_hp.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_hp, width="stretch")
        with hc2:
            fig_hs = px.imshow(df[NUM_COLS].corr(method="spearman").round(2), text_auto=True, zmin=-1, zmax=1, color_continuous_scale="RdBu_r", title="Heatmap Spearman")
            fig_hs.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_hs, width="stretch")

    with t_reg:
        rm = DATA["reg_main"]
        a_m, b_m, r2_m = float(rm.intercept), float(rm.slope), float(rm.rvalue ** 2)

        st.latex(rf"Y = {a_m:.2f} + {b_m:.2f}\,X \qquad (R^2 = {r2_m:.4f} = {r2_m*100:.2f}\%,\; p = {fmt_p(float(rm.pvalue))})")

        st.markdown(
            f"""
            <div class="step-card">
              <div class="step-title">Cara Membaca Rumus Ini</div>
              • <strong>Kemiringan (<code>b = +{fmt_id(b_m)}</code>):</strong> Setiap halaman bertambah <strong>1 HTTP request</strong>, waktu muatnya rata-rata naik <strong>{fmt_id(b_m)} ms</strong> (signifikan).<br>
              • <strong>Konstanta (<code>a = {fmt_id(a_m)}</code>):</strong> Angka minus muncul hanya karena garis ditarik ke <code>X = 0</code> (padahal halaman asli selalu punya 30–56 request). Saat <code>X = 30</code>, prediksinya wajar: <strong>{fmt_id(a_m + b_m*30)} ms</strong>.<br>
              • <strong>Daya Jelaskan (<code>R² = {fmt_id(r2_m*100)}%</code>):</strong> Jumlah request saja baru menjelaskan 4,10% variasi waktu muat, karena hampir 60% waktu ditentukan oleh server (TTFB) dan gangguan jaringan sesekali.
            </div>
            """,
            unsafe_allow_html=True,
        )

        Xv = df["total_requests"].values
        x_line = np.linspace(float(Xv.min()), float(Xv.max()), 100)
        y_line = a_m + b_m * x_line
        fig_r = go.Figure()
        fig_r.add_trace(go.Scatter(x=Xv, y=rt.values, mode="markers", marker=dict(color="#2563eb", size=7, opacity=0.65), name="Data Asli (512)"))
        fig_r.add_trace(go.Scatter(x=x_line, y=y_line, mode="lines", line=dict(color="#dc2626", width=2.6), name=f"Y = {a_m:.2f} + {b_m:.2f}X"))
        fig_r.update_layout(
            xaxis_title="Jumlah HTTP Request (X)",
            yaxis_title="Waktu Muat (ms) (Y)",
            height=400,
            plot_bgcolor="#ffffff",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_r, width="stretch")

    with t_sens:
        rm = DATA["reg_main"]
        rn = DATA["reg_no_out"]
        rl = DATA["reg_log"]

        st.markdown(
            f"""
            <div class="note-card">
              <strong>Kenapa R² tadi kecil (4,10%)? Ini buktinya:</strong><br>
              Begitu <strong>46 outlier lonjakan ekstrem</strong> disisihkan (sisa 466 data normal), garis regresi langsung jauh lebih pas dan
              <strong>R² melompat hampir 7× lipat menjadi {fmt_id(float(rn.rvalue**2*100))}%</strong> dengan rumus yang lebih masuk akal (<code>Y = 440,00 + 34,93X</code>).
            </div>
            """,
            unsafe_allow_html=True,
        )

        sens_tbl = pd.DataFrame(
            [
                ["1. Data Penuh (Wajib, N = 512)", f"Y = {rm.intercept:.2f} + {rm.slope:.2f}X", round(float(rm.rvalue), 4), f"{rm.rvalue**2*100:.2f}%", fmt_p(float(rm.pvalue))],
                ["2. Tanpa 46 Outlier (N = 466)", f"Y = {rn.intercept:.2f} + {rn.slope:.2f}X", round(float(rn.rvalue), 4), f"{rn.rvalue**2*100:.2f}%", fmt_p(float(rn.pvalue))],
                ["3. Skala Logaritma ln(Y) (N = 512)", f"ln(Y) = {rl.intercept:.4f} + {rl.slope:.4f}X", round(float(rl.rvalue), 4), f"{rl.rvalue**2*100:.2f}%", fmt_p(float(rl.pvalue))],
            ],
            columns=["Skenario", "Rumus", "Korelasi r", "R²", "p-value"],
        )
        st.dataframe(sens_tbl, width="stretch", hide_index=True)

        # Plot perbandingan garis OLS penuh vs tanpa outlier
        x_no = DATA["df_no_out"]["total_requests"].values
        y_no = DATA["df_no_out"]["response_time_ms"].values
        x_ln = np.linspace(30, 56, 100)
        fig_cmp = go.Figure()
        fig_cmp.add_trace(go.Scatter(x=x_no, y=y_no, mode="markers", marker=dict(color="#60a5fa", size=6.5, opacity=0.7), name="Data Normal (466)"))
        fig_cmp.add_trace(go.Scatter(x=x_ln, y=rn.intercept + rn.slope * x_ln, mode="lines", line=dict(color="#16a34a", width=2.8), name="Tanpa Outlier (R² = 27,91%)"))
        fig_cmp.add_trace(go.Scatter(x=x_ln, y=rm.intercept + rm.slope * x_ln, mode="lines", line=dict(color="#dc2626", width=2.2, dash="dash"), name="Data Penuh (R² = 4,10%)"))
        fig_cmp.update_yaxes(range=[1000, 3600], title="Waktu Muat (ms)")
        fig_cmp.update_xaxes(title="Jumlah HTTP Request (X)")
        fig_cmp.update_layout(height=380, plot_bgcolor="#ffffff", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fig_cmp, width="stretch")

        with st.expander("Lihat plot diagnostik residual (Predicted vs Residual & Q-Q Plot)"):
            res = rt.values - (rm.intercept + rm.slope * df["total_requests"].values)
            w_res, p_res = stats.shapiro(res)
            qq_x, qq_y = stats.probplot(res, dist="norm")[0]
            fig_d = make_subplots(rows=1, cols=2, subplot_titles=("Sebaran Error (Residual)", f"Q-Q Plot (Shapiro p = {fmt_p(float(p_res))})"))
            fig_d.add_trace(go.Scatter(x=rm.intercept + rm.slope * df["total_requests"].values, y=res, mode="markers", marker=dict(color="#6366f1", size=5.5, opacity=0.65)), row=1, col=1)
            fig_d.add_hline(y=0, line_dash="dash", line_color="#dc2626", row=1, col=1)
            fig_d.add_trace(go.Scatter(x=qq_x, y=qq_y, mode="markers", marker=dict(color="#4f46e5", size=5)), row=1, col=2)
            s_q, i_q = np.polyfit(qq_x, qq_y, 1)
            fig_d.add_trace(go.Scatter(x=qq_x, y=s_q * qq_x + i_q, mode="lines", line=dict(color="#dc2626", width=2)), row=1, col=2)
            fig_d.update_layout(height=340, showlegend=False, plot_bgcolor="#ffffff")
            st.plotly_chart(fig_d, width="stretch")


# ==============================================================================
# HALAMAN 6: KESIMPULAN & REFERENSI
# ==============================================================================
def page_kesimpulan() -> None:
    page_header(
        "Penutup • Ringkasan & Saran",
        "Kesimpulan & Rekomendasi",
        "Jawaban singkat dari keseluruhan penelitian beserta saran perbaikan praktis untuk pengelola website PT PELNI.",
    )

    col1, col2 = st.columns([1.25, 1.0])
    with col1:
        st.markdown("#### Kesimpulan Utama")
        st.markdown(
            """
            1. **Rata-rata waktu muat adalah 2,30 detik** (`2.302,25 ms`) — secara statistik melebihi target 2 detik (`p = 0,000831`), walaupun separuh kunjungan sebenarnya selesai di bawah `1,78 detik`.
            2. **Respons awal server (TTFB) jadi pemicu terbesar**, menyumbang hampir **60%** dari total waktu tunggu pengguna.
            3. **Pola waktu muat mengikuti Shifted Lognormal** (`KS = 0,0483; p = 0,1769`, lolos uji KS), dengan peluang kunjungan lambat > 3 detik sekitar **9,96%** (simulasi **13,02%**).
            4. **Jam sibuk dan halaman banyak request nyata lebih lambat** (keduanya terbukti sangat signifikan secara statistik).
            5. **Jumlah request berpengaruh positif terhadap waktu muat** (`+69,40 ms` per request), namun karena 46 lonjakan ekstrem `R²` global hanya `4,10%` (melonjak jadi `27,91%` pada data normal tanpa outlier).
            """
        )

        st.markdown("#### 3 Saran Perbaikan Teknis")
        st.markdown(
            """
            - **Percepat respons server (TTFB):** Pasang *caching* halaman dan CDN untuk memangkas porsi 59,7% waktu tunggu server.
            - **Ringankan halaman beranda (`/`):** Kompres gambar ke WebP dan gunakan *lazy loading* agar berat halaman turun dari ~4,1 MB.
            - **Penelitian lanjutan:** Tambah data malam hari (`jam_sepi`) dan gunakan regresi berganda pada skala logaritma.
            """
        )

    with col2:
        st.markdown("#### Daftar Pustaka")
        for ref in [
            "[1] Wang, X. S., et al. (2013). *Demystifying Page Load Performance with WProf*. Proc. USENIX NSDI.",
            "[2] Smart, D., et al. (2024). *Page Weight*, The 2024 Web Almanac, ch. 16, HTTP Archive.",
            "[3] W3C (2024). *Navigation Timing Level 2 & Resource Timing*.",
            "[4] McKinney, W. (2010). *Data Structures for Statistical Computing in Python*. SciPy Conf.",
            "[5] Virtanen, P., et al. (2020). *SciPy 1.0*. Nature Methods, 17, 261–272.",
            "[6] Harris, C. R., et al. (2020). *Array programming with NumPy*. Nature, 585, 357–362.",
            "[7] Hunter, J. D. (2007). *Matplotlib: A 2D Graphics Environment*. CiSE, 9(3), 90–95.",
        ]:
            st.markdown(ref)


# ==============================================================================
# NAVIGASI SIDE NAVBAR ASLI STREAMLIT (st.navigation + Material Icons)
# ==============================================================================
nav = st.navigation(
    {
        "Ringkasan": [
            st.Page(page_beranda, title="Beranda", icon=":material/home:", url_path="beranda", default=True),
        ],
        "Analisis (P12 – P15)": [
            st.Page(page_data, title="Data & Ringkasan", icon=":material/dataset:", url_path="data"),
            st.Page(page_eda, title="Grafik & Pola (EDA)", icon=":material/bar_chart:", url_path="eda"),
            st.Page(page_probabilitas, title="Probabilitas & Uji", icon=":material/calculate:", url_path="probabilitas"),
            st.Page(page_regresi, title="Korelasi & Regresi", icon=":material/show_chart:", url_path="regresi"),
        ],
        "Penutup": [
            st.Page(page_kesimpulan, title="Kesimpulan", icon=":material/check_circle:", url_path="kesimpulan"),
        ],
    },
    position="sidebar",
)

with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-meta">
          <strong>Kelompok Riker</strong> • INF12107<br>
          Objek: <code>pelni.co.id</code><br>
          Data valid: <code>{DATA['n_clean']}</code> / <code>{DATA['n_raw']}</code><br>
          Signifikansi: <code>α = 0,05</code>
        </div>
        """,
        unsafe_allow_html=True,
    )

nav.run()

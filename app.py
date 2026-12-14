import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Dashboard KPI Synthea EHR",
    page_icon="📊",
    layout="wide",
)

@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    return df

st.title("Dashboard Evaluasi Biaya Kunjungan & Prediksi Data Mining (Synthea EHR)")
st.caption("Integrasi Pertanyaan Manager & KPI Developer | Nilai Existing vs Target | Skala Data Uji")

# Sidebar
st.sidebar.header("Pengaturan & Filter Data")
uploaded_file = st.sidebar.file_uploader("Upload CSV (opsional)", type=["csv"])

try:
    if uploaded_file is not None:
        df_raw = load_data(uploaded_file)
    else:
        df_raw = load_data("hasil_prediksi_powerbi.csv")
except Exception as e:
    st.error(f"Gagal memuat file CSV: {e}")
    st.stop()

df = df_raw.copy()

# Filter opsional jika kolom tersedia
if "rf_predicted" in df.columns:
    opsi_pred = sorted(df["rf_predicted"].dropna().unique().tolist())
    pilih_pred = st.sidebar.multiselect("Filter Kategori Prediksi (rf_predicted)", opsi_pred, default=opsi_pred)
    if pilih_pred:
        df = df[df["rf_predicted"].isin(pilih_pred)]

if "GENDER" in df.columns:
    opsi_gender = ["Semua"] + sorted(df["GENDER"].dropna().unique().tolist())
    pilih_gender = st.sidebar.selectbox("Filter Gender", opsi_gender)
    if pilih_gender != "Semua":
        df = df[df["GENDER"] == pilih_gender]

st.sidebar.divider()
target_tinggi = st.sidebar.slider("Target Proporsi Biaya Tinggi (%)", min_value=10.0, max_value=60.0, value=33.0, step=0.5) / 100.0

# Hitung KPI utama
total_kunjungan = len(df)
if "rf_predicted" in df.columns and total_kunjungan > 0:
    tinggi_count = int((df["rf_predicted"].astype(str).str.strip().str.lower() == "tinggi").sum())
    proporsi_tinggi = tinggi_count / total_kunjungan
else:
    tinggi_count = 0
    proporsi_tinggi = 0.0

selisih_pp = (proporsi_tinggi - target_tinggi) * 100

# Baris Kartu KPI
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Kunjungan Uji", f"{total_kunjungan:,}".replace(",", "."), "Dataset hasil_prediksi_powerbi")
k2.metric("Proporsi Biaya Tinggi", f"{proporsi_tinggi * 100:.2f}%", f"{tinggi_count:,}".replace(",", ".") + " kunjungan")
k3.metric("Target Biaya Tinggi", f"{target_tinggi * 100:.2f}%", "Batas acuan KPI")
k4.metric("Selisih vs Target", f"{selisih_pp:+.2f} pp", "Mendekati/melewati batas" if selisih_pp > 0 else "Di bawah batas target", delta_color="inverse")

tab1, tab2, tab3 = st.tabs(["📊 Ringkasan & Visualisasi", "🧭 Manager vs Developer", "📄 Cuplikan Data"])

with tab1:
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Distribusi Prediksi Kategori Biaya (rf_predicted)")
        if "rf_predicted" in df.columns and total_kunjungan > 0:
            dist_df = (
                df["rf_predicted"]
                .value_counts(dropna=False)
                .reset_index()
            )
            dist_df.columns = ["Kategori Prediksi", "Jumlah Kunjungan"]
            dist_df["Persentase (%)"] = (dist_df["Jumlah Kunjungan"] / total_kunjungan * 100).round(2)

            fig_bar = px.bar(
                dist_df,
                x="Kategori Prediksi",
                y="Jumlah Kunjungan",
                color="Kategori Prediksi",
                text="Jumlah Kunjungan",
            )
            fig_bar.update_traces(textposition="outside")
            fig_bar.update_layout(showlegend=False, xaxis_title="Kategori Prediksi", yaxis_title="Jumlah Kunjungan")
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("Kolom `rf_predicted` tidak ditemukan pada data.")

    with col_right:
        st.subheader("Perbandingan Nilai Existing vs Target (Biaya Tinggi)")
        fig_comp = go.Figure()
        fig_comp.add_trace(go.Bar(
            name="Nilai Existing",
            x=["Proporsi Biaya Tinggi"],
            y=[round(proporsi_tinggi * 100, 2)],
            text=[f"{proporsi_tinggi * 100:.2f}%"],
            textposition="outside",
        ))
        fig_comp.add_trace(go.Bar(
            name="Target KPI",
            x=["Proporsi Biaya Tinggi"],
            y=[round(target_tinggi * 100, 2)],
            text=[f"{target_tinggi * 100:.2f}%"],
            textposition="outside",
        ))
        fig_comp.update_layout(
            barmode="group",
            yaxis_title="Persentase (%)",
            yaxis=dict(range=[0, max(50, proporsi_tinggi * 100 + 12, target_tinggi * 100 + 12)]),
        )
        st.plotly_chart(fig_comp, use_container_width=True)

with tab2:
    st.subheader("Pemetaan Pertanyaan Manager, KPI Developer & Implementasi Teknis")
    mapping_df = pd.DataFrame([
        {
            "Aspek": "Proporsi Biaya Tinggi",
            "Pertanyaan Manager": "Apakah porsi kasus biaya tinggi melebihi batas target?",
            "Target / KPI Developer": "Proporsi <= 33,00% (Existing: 33,03% pada 5.579 kunjungan)",
            "Implementasi Data & Visual": "Hitung dari kolom rf_predicted == 'Tinggi' / total kunjungan uji, lalu tampilkan pada Card & grafik perbandingan existing vs target.",
        },
        {
            "Aspek": "Keseimbangan Kelas Prediksi",
            "Pertanyaan Manager": "Apakah sebaran kategori prediksi biaya terdistribusi merata?",
            "Target / KPI Developer": "Sebaran Rendah, Sedang, dan Tinggi terpantau jelas tanpa dominasi ekstrem",
            "Implementasi Data & Visual": "Grafik batang distribusi rf_predicted dengan filter interaktif di sidebar.",
        },
        {
            "Aspek": "Arsitektur & Pemrosesan",
            "Pertanyaan Manager": "Bagaimana alur data dari model ke dashboard berjalan rapi?",
            "Target / KPI Developer": "Model dilatih di Python/Colab, hasil prediksi diintegrasikan ke tabel fakta & dashboard",
            "Implementasi Data & Visual": "Membaca hasil_prediksi_powerbi.csv sebagai sumber evaluasi KPI agar dashboard tetap ringan dan responsif.",
        },
    ])
    st.dataframe(mapping_df, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Cuplikan Dataset Evaluasi")
    st.dataframe(df.head(50), use_container_width=True)

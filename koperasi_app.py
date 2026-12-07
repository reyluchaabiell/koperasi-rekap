"""
Rekap Harian Ongkos Kirim Koperasi
Jalankan dengan:  streamlit run koperasi_app.py
"""
from datetime import date

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Konfigurasi & logika bisnis
# ---------------------------------------------------------------------------
BERAT_MAKS = 10  # berat >= 10 kg ditolak
TARIF_DASAR = 10000
TARIF_PER_KG = 3000
BATAS_BERAT_DASAR = 2
DISKON_ANGGOTA = 0.10

DATA_CONTOH = [
    ("anggota", 2), ("umum", 5), ("anggota", 0), ("umum", 11),
    ("anggota", 3), ("umum", 1), ("anggota", 5),
]


def ongkos_kirim_koperasi(anggota: str, berat: float) -> float:
    """Hitung ongkos kirim; anggota mendapat diskon 10%."""
    if berat <= BATAS_BERAT_DASAR:
        ongkir = TARIF_DASAR
    else:
        ongkir = TARIF_DASAR + (berat - BATAS_BERAT_DASAR) * TARIF_PER_KG
    if anggota.lower() == "anggota":
        ongkir *= 1 - DISKON_ANGGOTA
    return ongkir


def berat_valid(berat: float) -> bool:
    return 0 < berat <= BERAT_MAKS


def rupiah(nilai: float) -> str:
    """Format angka ke gaya Indonesia: Rp1.234.567,00"""
    teks = f"{nilai:,.2f}"
    return "Rp" + teks.replace(",", "X").replace(".", ",").replace("X", ".")


def buat_entri(anggota: str, berat: float, nomor: int) -> dict:
    """Buat satu baris data (diterima atau ditolak)."""
    if not berat_valid(berat):
        return {"No": nomor, "Jenis": anggota, "Berat (kg)": berat,
                "Status": "Ditolak", "Ongkir": 0.0}
    return {"No": nomor, "Jenis": anggota, "Berat (kg)": berat,
            "Status": "Diterima", "Ongkir": ongkos_kirim_koperasi(anggota, berat)}


def hitung_ringkasan(data: list[dict]) -> dict:
    diterima = [d for d in data if d["Status"] == "Diterima"]
    total = sum(d["Ongkir"] for d in diterima)
    return {
        "tanggal": date.today().strftime("%d-%m-%Y"),
        "total_pendapatan": total,
        "jumlah_diterima": len(diterima),
        "jumlah_ditolak": len(data) - len(diterima),
        "jumlah_total": len(data),
        "rata_rata": total / len(diterima) if diterima else 0.0,
        "total_berat": sum(d["Berat (kg)"] for d in diterima),
        "pendapatan_anggota": sum(d["Ongkir"] for d in diterima if d["Jenis"] == "anggota"),
        "pendapatan_umum": sum(d["Ongkir"] for d in diterima if d["Jenis"] == "umum"),
        "kiriman_anggota": sum(1 for d in diterima if d["Jenis"] == "anggota"),
        "kiriman_umum": sum(1 for d in diterima if d["Jenis"] == "umum"),
    }


# ---------------------------------------------------------------------------
# State sementara (disimpan di variabel session, tanpa database)
# ---------------------------------------------------------------------------
def init_state():
    st.session_state.setdefault("data_harian", [])    # semua input hari ini
    st.session_state.setdefault("ringkasan", None)    # hasil setelah closing
    st.session_state.setdefault("hari_ditutup", False)


def tambah_data(anggota: str, berat: float):
    data = st.session_state.data_harian
    data.append(buat_entri(anggota, berat, len(data) + 1))


def hapus_data_terakhir():
    if st.session_state.data_harian:
        st.session_state.data_harian.pop()


def submit_data_harian():
    st.session_state.ringkasan = hitung_ringkasan(st.session_state.data_harian)
    st.session_state.hari_ditutup = True


def mulai_hari_baru():
    st.session_state.data_harian = []
    st.session_state.ringkasan = None
    st.session_state.hari_ditutup = False


def muat_data_contoh():
    st.session_state.data_harian = [
        buat_entri(a, b, i + 1) for i, (a, b) in enumerate(DATA_CONTOH)
    ]


# ---------------------------------------------------------------------------
# Tampilan
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Rekap Koperasi", page_icon="📦", layout="centered")

st.markdown(
    """
    <style>
        .block-container {max-width: 760px; padding-top: 2rem;}
        h1 {font-weight: 700; letter-spacing: -0.5px;}
        div[data-testid="stMetric"] {
            background: rgba(128, 128, 128, 0.12);
            border: 1px solid rgba(128, 128, 128, 0.30);
            padding: 14px 16px; border-radius: 12px;
        }
        div[data-testid="stMetricValue"] {font-size: 1.4rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

init_state()
ditutup = st.session_state.hari_ditutup
data = st.session_state.data_harian

st.title("📦 Rekap Harian Koperasi")
st.caption(f"Ongkos kirim · {date.today().strftime('%d %B %Y')}")

# --- Form input ---
st.subheader("Input Pengiriman")
with st.form("form_input", clear_on_submit=False, border=True):
    c1, c2 = st.columns(2)
    jenis = c1.selectbox("Jenis pelanggan", ["anggota", "umum"],
                         format_func=str.capitalize, disabled=ditutup)
    berat = c2.number_input("Berat (kg)", min_value=0.0, step=0.5, value=1.0,
                            disabled=ditutup)
    tambah = st.form_submit_button("➕ Tambah Data", use_container_width=True,
                                   disabled=ditutup)

if tambah:
    tambah_data(jenis, berat)
    if berat_valid(berat):
        st.toast(f"Data ke-{len(data)} diterima.", icon="✅")
    else:
        st.toast(f"Berat {berat} kg tidak valid. Data ditolak.", icon="⚠️")

# --- Tabel data hari ini ---
st.subheader("Data Hari Ini")
if data:
    df = pd.DataFrame(data)
    tampil = df.copy()
    tampil["Jenis"] = tampil["Jenis"].str.capitalize()
    tampil["Ongkir"] = tampil["Ongkir"].apply(lambda x: rupiah(x) if x else "-")
    st.dataframe(tampil, hide_index=True, use_container_width=True)

    a, b = st.columns(2)
    a.button("↩️ Hapus data terakhir", on_click=hapus_data_terakhir,
             disabled=ditutup, use_container_width=True)
    b.button("📋 Muat data contoh", on_click=muat_data_contoh,
             disabled=ditutup, use_container_width=True)
else:
    st.info("Belum ada data. Tambahkan pengiriman lewat form di atas.")
    st.button("📋 Muat data contoh", on_click=muat_data_contoh,
              use_container_width=True)

st.divider()

# --- Tombol closing harian ---
if not ditutup:
    st.button("✅ Submit Daily Data", type="primary", use_container_width=True,
              on_click=submit_data_harian, disabled=not data,
              help="Tutup hari ini dan buat ringkasan harian.")
    if not data:
        st.caption("Tambahkan minimal satu data sebelum closing.")

# --- Ringkasan harian ---
if st.session_state.ringkasan:
    r = st.session_state.ringkasan
    st.success(f"Closing harian selesai · {r['tanggal']}")
    st.subheader("Ringkasan Harian")

    m1, m2 = st.columns(2)
    m1.metric("Total Pendapatan", rupiah(r["total_pendapatan"]))
    m2.metric("Rata-rata / Kiriman", rupiah(r["rata_rata"]))

    m3, m4, m5 = st.columns(3)
    m3.metric("Diterima", r["jumlah_diterima"])
    m4.metric("Ditolak", r["jumlah_ditolak"])
    m5.metric("Total Berat", f"{r['total_berat']:g} kg")

    st.markdown("**Rincian per jenis pelanggan**")
    st.table(pd.DataFrame({
        "Jenis": ["Anggota", "Umum"],
        "Jumlah Kiriman": [r["kiriman_anggota"], r["kiriman_umum"]],
        "Pendapatan": [rupiah(r["pendapatan_anggota"]), rupiah(r["pendapatan_umum"])],
    }))

    st.button("🔄 Mulai Hari Baru", on_click=mulai_hari_baru,
              use_container_width=True)

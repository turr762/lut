import io
import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

MODEL_ID = "gemini-3.5-flash-lite"

st.set_page_config(
    page_title="NutriTrack - AI Calorie Tracker",
    page_icon="🥗",
    layout="centered",
)

# Ambil API Key dari .streamlit/secrets.toml
api_key = st.secrets.get("GEMINI_API_KEY", "")

# Inisialisasi state profil pengguna
if "profile" not in st.session_state:
    st.session_state.profile = {
        "nama": "",
        "umur": None,
        "tinggi_cm": None,
        "berat_kg": None,
        "tujuan": "Memahami kandungan nutrisi",
    }

# Sidebar untuk Edit Profil Pengguna
with st.sidebar:
    st.header("Profil Pengguna")
    with st.form("form_profil"):
        nama = st.text_input(
            "Nama",
            value=st.session_state.profile["nama"],
            placeholder="Nama kamu",
        )
        umur = st.number_input(
            "Umur (tahun)",
            min_value=1,
            max_value=120,
            value=st.session_state.profile["umur"] if st.session_state.profile["umur"] else 18,
            step=1,
        )
        tinggi = st.number_input(
            "Tinggi Badan (cm)",
            min_value=50,
            max_value=250,
            value=st.session_state.profile["tinggi_cm"] if st.session_state.profile["tinggi_cm"] else 162,
            step=1,
        )
        berat = st.number_input(
            "Berat Badan (kg)",
            min_value=10.0,
            max_value=300.0,
            value=float(st.session_state.profile["berat_kg"]) if st.session_state.profile["berat_kg"] else 43.0,
            step=0.5,
        )
        tujuan_options = [
            "Memahami kandungan nutrisi",
            "Menjaga berat badan",
            "Menambah massa otot / berat badan",
            "Mengatur pola makan seimbang",
        ]
        current_tujuan = st.session_state.profile["tujuan"]
        tujuan_idx = tujuan_options.index(current_tujuan) if current_tujuan in tujuan_options else 0
        tujuan = st.selectbox("Tujuan Penggunaan", options=tujuan_options, index=tujuan_idx)

        if st.form_submit_button("Simpan Profil", type="primary", use_container_width=True):
            st.session_state.profile = {
                "nama": nama.strip(),
                "umur": int(umur),
                "tinggi_cm": int(tinggi),
                "berat_kg": float(berat),
                "tujuan": tujuan,
            }
            st.success("Profil tersimpan!")

# Header & Ringkasan Profil
st.title("NutriTrack")
st.caption("AI FOOD SCANNER • Kenali kandungan makananmu, pahami nutrisinya.")

prof = st.session_state.profile
sapaan = prof["nama"] if prof["nama"] else "Pengguna"
st.subheader(f"Halo, {sapaan}! 👋")

col1, col2, col3 = st.columns(3)
col1.metric("Umur", f"{prof['umur']} tahun" if prof["umur"] else "-")
col2.metric("Tinggi Badan", f"{prof['tinggi_cm']} cm" if prof["tinggi_cm"] else "-")
col3.metric("Berat Badan", f"{prof['berat_kg']} kg" if prof["berat_kg"] else "-")
st.info(f"**Tujuan penggunaan:** {prof['tujuan']}")

st.divider()
st.subheader("Scan Makananmu")
st.write("Foto makananmu dan biarkan AI menganalisis nutrisinya.")

# Input Foto (Pilih Foto atau Kamera)
sumber_foto = st.radio("Sumber gambar", ["Pilih Foto", "Kamera"], horizontal=True)
uploaded_file = None
if sumber_foto == "Pilih Foto":
    uploaded_file = st.file_uploader(
        "Masukkan Foto Makanan (JPG, PNG, WEBP)",
        type=["jpg", "jpeg", "png", "webp"],
    )
else:
    uploaded_file = st.camera_input("Ambil foto makanan")

nama_makanan = st.text_input(
    "Nama Makanan (Opsional)",
    placeholder="Contoh: Nasi goreng, burger...",
    help="Tidak perlu mengetahui nama makanan. AI akan mencoba mengenalinya langsung dari foto.",
)

porsi = st.selectbox(
    "Jumlah Porsi",
    options=["0.5 Porsi", "1 Porsi", "1.5 Porsi", "2 Porsi", "3 Porsi"],
    index=1,
)

if st.button("Analisis dengan Gemini AI", type="primary", use_container_width=True):
    if not api_key:
        st.error("`GEMINI_API_KEY` belum diisi di file `.streamlit/secrets.toml`.")
        st.stop()

    if uploaded_file is None and not nama_makanan.strip():
        st.warning("Unggah/ambil foto makanan atau tulis nama makanan terlebih dahulu.")
        st.stop()

    try:
        client = genai.Client(api_key=api_key)
        contents = []

        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Foto Makanan", use_container_width=True)
            img_bytes = io.BytesIO()
            img_format = image.format if image.format in ["JPEG", "PNG", "WEBP"] else "JPEG"
            image.save(img_bytes, format=img_format)
            mime_type = f"image/{img_format.lower()}"
            contents.append(types.Part.from_bytes(data=img_bytes.getvalue(), mime_type=mime_type))

        konteks_profil = (
            f"Profil pengguna: nama={prof['nama'] or 'Pengguna'}, umur={prof['umur'] or 'tidak diatur'}, "
            f"tinggi={prof['tinggi_cm'] or 'tidak diatur'} cm, berat={prof['berat_kg'] or 'tidak diatur'} kg, "
            f"tujuan={prof['tujuan']}."
        )
        detail_makanan = (
            f"Nama makanan dari pengguna: {nama_makanan.strip()}."
            if nama_makanan.strip()
            else "Nama makanan tidak disebutkan, kenali dari gambar."
        )

        prompt = (
            f"{konteks_profil}\n"
            f"{detail_makanan}\n"
            f"Jumlah porsi yang dikonsumsi: {porsi}.\n\n"
            "Analisis makanan ini dalam bahasa Indonesia yang jelas dan terstruktur:\n"
            "1. Identifikasi makanan & estimasi berat/takaran untuk porsi tersebut.\n"
            "2. Estimasi kalori total (kkal) dan makronutrien (karbohidrat, protein, lemak) dalam bentuk tabel.\n"
            "3. Catatan gizi singkat sesuai tujuan penggunaan profil (ingatkan bahwa ini adalah estimasi kasar)."
        )
        contents.append(prompt)

        with st.spinner(f"Menganalisis menggunakan {MODEL_ID}..."):
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=contents,
            )

        st.markdown("### Hasil Analisis Nutrisi")
        st.markdown(response.text)

    except Exception as e:
        st.error(f"Terjadi kesalahan saat memanggil Gemini API: {e}")
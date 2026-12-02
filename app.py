import streamlit as st
import pandas as pd
import segno
from fpdf import FPDF
import io
import zipfile
import os

# --- KONFIGURACJA ---
st.set_page_config(page_title="QR Generator - Mycie program Biznes", page_icon="🛡️", layout="centered")

TOP_TEXT = "Mycie program Biznes"
BOTTOM_TEXT = "Pamiętaj, aby zeskanować aplikację BPme."

def generate_pdf(qr_code_data, has_fonts):
    pdf = FPDF(unit="mm", format=(100, 100))
    pdf.set_auto_page_break(False, margin=0)
    
    if has_fonts:
        pdf.add_font("DejaVu", "", "DejaVuSans.ttf", uni=True)
        pdf.add_font("DejaVu", "B", "DejaVuSans-Bold.ttf", uni=True)
        font_main, font_bold = "DejaVu", "DejaVu"
    else:
        font_main, font_bold = "Helvetica", "Helvetica"

    pdf.add_page()
    
    # Nagłówek nad kodem QR
    pdf.set_font(font_bold, "B", 16)
    pdf.set_y(13)
    header_txt = TOP_TEXT if has_fonts else "Mycie program Biznes"
    pdf.cell(0, 10, txt=header_txt, ln=True, align='C')
    
    # QR Code
    qr = segno.make_qr(str(qr_code_data))
    img_buffer = io.BytesIO()
    qr.save(img_buffer, kind='png', scale=10, border=2)
    img_buffer.seek(0)
    pdf.image(img_buffer, x=23.5, y=26, w=53)
    
    # Footer pod kodem QR
    pdf.set_font(font_main, "", 9.5)
    pdf.set_y(83)
    if has_fonts:
        pdf.cell(0, 5, txt="Pamiętaj, aby zeskanować", ln=True, align='C')
        pdf.cell(0, 5, txt="aplikację BPme.", ln=True, align='C')
    else:
        pdf.cell(0, 5, txt="Pamietaj, aby zeskanowac", ln=True, align='C')
        pdf.cell(0, 5, txt="aplikacje BPme.", ln=True, align='C')
    
    return pdf.output()

# --- LOGIKA APLIKACJI ---

st.title("🚀 QR Generator – Mycie program Biznes")
st.markdown("---")

has_fonts = os.path.exists("DejaVuSans.ttf") and os.path.exists("DejaVuSans-Bold.ttf")

uploaded_file = st.file_uploader("Wgraj plik TXT lub CSV z kodami", type=["txt", "csv"])

if uploaded_file:
    @st.cache_data
    def process_file(file_bytes):
        content = file_bytes.decode("utf-8-sig").splitlines()
        lines = [line.strip() for line in content if line.strip()]
        if not lines:
            return [], False
        
        first_line = lines[0]
        # Jeśli pierwsza linia nie jest samymi cyframi, traktujemy ją jako nagłówek (np. TELESALES_CW_COUPONS)
        has_header = not first_line.isdigit()
        codes = lines[1:] if has_header else lines
        return codes, has_header

    all_kody, has_header = process_file(uploaded_file.getvalue())
    total = len(all_kody)
    
    if total == 0:
        st.warning("Wgrany plik nie zawiera żadnych kodów.")
    else:
        st.success(f"Wczytano **{total}** kodów (Etykieta: **{TOP_TEXT}**)")

        batch_size = 2000
        num_batches = (total + batch_size - 1) // batch_size

        selected_batch = st.selectbox(
            "Wybierz partię:", 
            range(num_batches), 
            format_func=lambda x: f"Partia {x+1}: rekordy {x*batch_size + 1} - {min((x+1)*batch_size, total)}"
        )

        s_idx = selected_batch * batch_size
        e_idx = min((selected_batch + 1) * batch_size, total)
        current_batch = all_kody[s_idx:e_idx]

        c1, c2 = st.columns(2)
        c1.metric("Od numeru", current_batch[0])
        c2.metric("Do numeru", current_batch[-1])

        if st.button(f"🔥 Przygotuj Partię {selected_batch + 1}", use_container_width=True):
            zip_buffer = io.BytesIO()
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for i, kod in enumerate(current_batch):
                    # Numeracja plików: row_number_KOD.pdf
                    row_number = s_idx + i + (2 if has_header else 1)
                    
                    pdf_data = generate_pdf(kod, has_fonts)
                    zf.writestr(f"{row_number}_{kod}.pdf", pdf_data)
                    
                    if i % 20 == 0 or (i + 1) == len(current_batch):
                        p = (i + 1) / len(current_batch)
                        progress_bar.progress(p)
                        status_text.text(f"Generowanie: {int(p*100)}%")
            
            st.session_state['ready_zip'] = zip_buffer.getvalue()
            st.session_state['last_batch'] = selected_batch + 1

        if 'ready_zip' in st.session_state and st.session_state.get('last_batch') == selected_batch + 1:
            st.divider()
            st.download_button(
                label=f"✅ POBIERZ PACZKĘ {st.session_state['last_batch']}",
                data=st.session_state['ready_zip'],
                file_name=f"kody_qr_mycie_biznes_partia_{st.session_state['last_batch']}.zip",
                mime="application/zip",
                use_container_width=True
            )

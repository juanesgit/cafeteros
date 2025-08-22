import streamlit as st
import pandas as pd
import sqlite3
from PIL import Image
import io
import base64

# --- Configuración ---
logo = Image.open("logo.jpg") # Carga la imagen del logo
st.set_page_config(page_title="RecolecBot", page_icon=logo, layout="centered")

# --- Conexión a base de datos ---
conn = sqlite3.connect("fincas.db")
cursor = conn.cursor()

# Crear tabla si no existe
cursor.execute("""
CREATE TABLE IF NOT EXISTS fincas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT,
    hectareas REAL,
    cafe_sembrado REAL,
    municipio TEXT,
    departamento TEXT,
    recolectores INTEGER,
    tiempo TEXT,
    observaciones TEXT,
    imagen BLOB,
    telefono TEXT
)
""")
conn.commit()

# --- Función para guardar imagen como blob ---
def image_to_blob(image_file):
    if image_file:
        return image_file.read()
    return None

# --- Función para mostrar imagen desde blob ---
def blob_to_image(blob):
    if blob:
        return Image.open(io.BytesIO(blob))
    return None

# --- Función para generar enlace de WhatsApp ---
def generar_enlace_whatsapp(telefono, nombre_finca, municipio, departamento):
    if not telefono:
        return None
    
    # Limpiar el número de teléfono (quitar espacios, guiones, etc.)
    telefono_limpio = ''.join(filter(str.isdigit, telefono))
    
    # Agregar código de país si no lo tiene (asumiendo Colombia +57)
    if not telefono_limpio.startswith('57') and len(telefono_limpio) == 10:
        telefono_limpio = '57' + telefono_limpio
    
    # Mensaje predefinido
    mensaje = f"Hola! Vi tu finca '{nombre_finca}' en {municipio}, {departamento} en RecolecBot. Me interesa trabajar como recolector de café. ¿Podríamos conversar?"
    
    # Codificar el mensaje para URL
    import urllib.parse
    mensaje_codificado = urllib.parse.quote(mensaje)
    
    return f"https://wa.me/{telefono_limpio}?text={mensaje_codificado}"

# --- Interfaz principal ---

# Convertir logo a base64 para embeber en HTML
def get_image_base64(image_file):
    buffered = io.BytesIO()
    image_file.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

logo_base64 = get_image_base64(logo)

st.markdown(f"""
<div style="display: flex; align-items: center; margin-bottom: 20px;">
    <img src="data:image/png;base64,{logo_base64}" width="100">
    <div style="margin-left: 20px;">
        <h1 style="margin: 0; font-size: 2.5em;">RecolecBot</h1>
        <p style="margin: 0; font-size: 1.2em; color: #666;">Gestión de Cosechas de Café ☕</p>
    </div>
</div>
""", unsafe_allow_html=True)


rol = st.radio("¿Eres propietario de finca o recolector de café?", ["Propietario", "Recolector"], horizontal=True, label_visibility="collapsed")

# --- Módulo Propietario ---
if rol == "Propietario":
    with st.container(border=True):
        st.subheader("📝 Registro de Finca")
        nombre = st.text_input("Nombre de la finca")
        col1, col2 = st.columns(2)
        with col1:
            hectareas = st.number_input("Tamaño (hectáreas)", min_value=0.1)
            municipio = st.text_input("Municipio")
            recolectores = st.number_input("¿Cuántos recolectores necesita?", min_value=1)
        with col2:
            cafe = st.number_input("Cantidad de café sembrado (kg)", min_value=0.0)
            departamento = st.text_input("Departamento")
            tiempo = st.text_input("¿Tiempo estimado de cosecha?")
        
        telefono = st.text_input("📱 Número de WhatsApp", placeholder="Ej: 3001234567 o +57 300 123 4567")
        observaciones = st.text_area("Observaciones adicionales")
        imagen = st.file_uploader("Subir imagen de la finca", type=["jpg", "jpeg", "png"])

        if st.button("Registrar finca", use_container_width=True, type="primary"):
            if nombre and municipio and departamento:  # Validación básica
                imagen_blob = image_to_blob(imagen)
                cursor.execute("""
                    INSERT INTO fincas (nombre, hectareas, cafe_sembrado, municipio, departamento,
                    recolectores, tiempo, observaciones, imagen, telefono)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (nombre, hectareas, cafe, municipio, departamento, recolectores, tiempo, observaciones, imagen_blob, telefono))
                conn.commit()
                st.success("✅ ¡Finca registrada con éxito!")
            else:
                st.error("❌ Por favor, complete los campos obligatorios (nombre, municipio y departamento)")

# --- Módulo Recolector ---
else:
    with st.container(border=True):
        st.subheader("🔍 Buscar fincas por ubicación")
        filtro_mpio = st.text_input("Ingrese su municipio o departamento", label_visibility="collapsed", placeholder="Buscar por municipio o departamento...")

    if filtro_mpio:
        query = """
        SELECT nombre, municipio, departamento, recolectores, tiempo, observaciones, imagen, telefono
        FROM fincas
        WHERE LOWER(municipio) LIKE LOWER(?) OR LOWER(departamento) LIKE LOWER(?)
        """
        cursor.execute(query, (f"%{filtro_mpio}%", f"%{filtro_mpio}%"))
        resultados = cursor.fetchall()

        if resultados:
            st.write(f"{len(resultados)} fincas encontradas:")
            for finca in resultados:
                with st.container(border=True):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"### 🏡 {finca[0]}")
                        st.write(f"**Ubicación:** {finca[1]}, {finca[2]}")
                        st.write(f"**Necesitan:** {finca[3]} recolectores")
                        st.write(f"**Tiempo estimado:** {finca[4]}")
                        if finca[5]:
                            st.caption(f"Observaciones: {finca[5]}")
                        
                        # Botón de contacto por WhatsApp
                        if finca[7]:  # Si tiene teléfono
                            enlace_whatsapp = generar_enlace_whatsapp(finca[7], finca[0], finca[1], finca[2])
                            if enlace_whatsapp:
                                st.markdown(f'<a href="{enlace_whatsapp}" target="_blank"><button style="background-color: #25D366; color: white; border: none; padding: 8px 16px; border-radius: 5px; cursor: pointer; font-weight: bold;">📱 Contactar por WhatsApp</button></a>', unsafe_allow_html=True)
                        else:
                            st.caption("📱 Sin número de contacto disponible")
                            
                    if finca[6]:
                        with col2:
                            st.image(blob_to_image(finca[6]))
        else:
            st.warning("No se encontraron fincas en esa ubicación.")

# Cerrar conexión al finalizar
conn.close()
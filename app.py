"""
YouTube a MP3 — app local.
Pega uno o varios links de YouTube (videos o playlists) y los convierte a MP3.
"""

import os
import platform
import shutil
import subprocess
import time
from pathlib import Path

import streamlit as st
import yt_dlp

st.set_page_config(page_title="YouTube a MP3", page_icon="🎵", layout="centered")

CARPETA_POR_DEFECTO = Path.home() / "Downloads" / "YouTube MP3"


# ---------- utilidades ----------
def falta_programa():
    """Devuelve la lista de programas externos que faltan."""
    faltan = []
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        faltan.append("ffmpeg")
    if not shutil.which("deno"):
        faltan.append("deno")
    return faltan


def abrir_carpeta(ruta: Path):
    sistema = platform.system()
    if sistema == "Darwin":
        subprocess.run(["open", str(ruta)])
    elif sistema == "Windows":
        os.startfile(str(ruta))  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", str(ruta)])


def mp3_recientes(carpeta: Path, desde: float):
    return sorted(
        (p for p in carpeta.glob("*.mp3") if p.stat().st_mtime >= desde - 1),
        key=lambda p: p.stat().st_mtime,
    )


def convertir(link: str, carpeta: Path, calidad: str, portada: bool,
              playlist: bool, barra, estado):
    def progreso(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            nombre = Path(d.get("filename", "")).stem[:60]
            if total:
                barra.progress(min(d["downloaded_bytes"] / total, 1.0),
                               text=f"Descargando: {nombre}")
        elif d["status"] == "finished":
            estado.caption("Convirtiendo a MP3…")

    postprocesos = [
        {"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
         "preferredquality": calidad},
        {"key": "FFmpegMetadata", "add_metadata": True},
    ]
    opciones = {
        "format": "bestaudio/best",
        "outtmpl": str(carpeta / "%(title)s.%(ext)s"),
        "windowsfilenames": True,
        "noplaylist": not playlist,
        "ignoreerrors": playlist,  # en playlists, salta los videos que fallen
        "progress_hooks": [progreso],
        "quiet": True,
        "no_warnings": True,
    }
    if portada:
        opciones["writethumbnail"] = True
        postprocesos.insert(0, {"key": "FFmpegThumbnailsConvertor",
                                "format": "jpg", "when": "before_dl"})
        postprocesos.append({"key": "EmbedThumbnail"})
    opciones["postprocessors"] = postprocesos

    with yt_dlp.YoutubeDL(opciones) as ydl:
        ydl.download([link])


# ---------- interfaz ----------
st.title("🎵 YouTube a MP3")
st.caption("Pega uno o varios links (uno por línea). También sirven playlists.")

faltan = falta_programa()
if faltan:
    st.warning(
        "Falta instalar: **" + ", ".join(faltan) + "**. "
        "Cierra la app y ábrela de nuevo con el archivo *Iniciar*, que los instala. "
        "Si los acabas de instalar, cierra la ventana negra y vuelve a abrirla."
    )

links_texto = st.text_area("Links de YouTube", height=140,
                           placeholder="https://www.youtube.com/watch?v=...")

col1, col2 = st.columns(2)
with col1:
    calidad = st.selectbox(
        "Calidad", ["320", "192", "128"], index=1,
        format_func=lambda x: {"320": "Alta (320 kbps)",
                               "192": "Normal (192 kbps)",
                               "128": "Liviana (128 kbps)"}[x])
with col2:
    carpeta_txt = st.text_input("Guardar en", str(CARPETA_POR_DEFECTO))

c1, c2 = st.columns(2)
portada = c1.checkbox("Poner la miniatura como carátula", value=True)
playlist = c2.checkbox("Si es playlist, bajarla completa", value=False)

if "resultados" not in st.session_state:
    st.session_state.resultados = []

if st.button("Convertir", type="primary", use_container_width=True,
             disabled=bool(faltan)):
    links = [l.strip() for l in links_texto.splitlines() if l.strip()]
    if not links:
        st.error("Pega al menos un link.")
    else:
        carpeta = Path(carpeta_txt).expanduser()
        carpeta.mkdir(parents=True, exist_ok=True)
        inicio = time.time()
        errores = []
        for i, link in enumerate(links, 1):
            st.write(f"**{i}/{len(links)}** · {link}")
            barra = st.progress(0.0, text="Preparando…")
            estado = st.empty()
            try:
                convertir(link, carpeta, calidad, portada, playlist, barra, estado)
                barra.progress(1.0, text="Listo ✅")
                estado.empty()
            except Exception as e:  # noqa: BLE001
                barra.empty()
                estado.error(f"No se pudo convertir: {e}")
                errores.append(link)
        st.session_state.resultados = [str(p) for p in mp3_recientes(carpeta, inicio)]
        st.session_state.carpeta = str(carpeta)
        if errores:
            st.warning(f"{len(errores)} link(s) fallaron. Si fallan todos, "
                       "cierra y vuelve a abrir la app: el archivo Iniciar "
                       "actualiza el descargador, y YouTube lo cambia seguido.")

if st.session_state.resultados:
    st.divider()
    st.subheader(f"Archivos listos ({len(st.session_state.resultados)})")
    if st.button("📂 Abrir carpeta"):
        abrir_carpeta(Path(st.session_state.carpeta))
    for ruta in st.session_state.resultados:
        p = Path(ruta)
        if p.exists():
            st.download_button(f"⬇️ {p.name}", data=p.read_bytes(),
                               file_name=p.name, mime="audio/mpeg",
                               key=ruta, use_container_width=True)

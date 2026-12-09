"""
YouTube a MP3.
Pega uno o varios links de YouTube (videos o playlists) y los convierte a MP3.

Funciona de dos formas:
- En tu computador: guarda los MP3 en una carpeta.
- En la nube (Streamlit Community Cloud): pide contraseña y entrega los MP3
  como descarga en el navegador. Se activa sola al correr en Streamlit Cloud.
  Si se agrega el secreto APP_PASSWORD, además pide contraseña.
"""

import hmac
import io
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import streamlit as st
import yt_dlp

# El paquete "deno" de pip deja el programa junto a Python; lo agregamos al PATH
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")

st.set_page_config(page_title="YouTube a MP3", page_icon="🎵", layout="centered")


def secreto(nombre):
    try:
        return st.secrets.get(nombre)
    except Exception:  # noqa: BLE001  (no hay archivo de secretos: modo local)
        return None


CLAVE = secreto("APP_PASSWORD")  # opcional: si existe, la página pide contraseña
# Streamlit Community Cloud monta el repositorio en /mount/src
MODO_NUBE = bool(CLAVE) or Path("/mount/src").exists() or bool(secreto("MODO_NUBE"))
COOKIES = secreto("YOUTUBE_COOKIES")  # opcional, por si YouTube bloquea el servidor
MAX_PLAYLIST_NUBE = 25
CARPETA_POR_DEFECTO = Path.home() / "Downloads" / "YouTube MP3"


# ---------- contraseña (solo en la nube) ----------
if CLAVE and not st.session_state.get("autenticado"):
    st.title("🎵 YouTube a MP3")
    clave = st.text_input("Contraseña", type="password")
    if clave:
        if hmac.compare_digest(clave, str(CLAVE)):
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta.")
    st.stop()


# ---------- utilidades ----------
def falta_programa():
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


def archivo_cookies():
    if not COOKIES:
        return None
    ruta = Path(tempfile.gettempdir()) / "yt_cookies.txt"
    if not ruta.exists():
        ruta.write_text(str(COOKIES))
    return str(ruta)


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
        "ignoreerrors": playlist,
        "progress_hooks": [progreso],
        "quiet": True,
        "no_warnings": True,
    }
    if MODO_NUBE and playlist:
        opciones["playlistend"] = MAX_PLAYLIST_NUBE
    cookies = archivo_cookies()
    if cookies:
        opciones["cookiefile"] = cookies
    if portada:
        opciones["writethumbnail"] = True
        postprocesos.insert(0, {"key": "FFmpegThumbnailsConvertor",
                                "format": "jpg", "when": "before_dl"})
        postprocesos.append({"key": "EmbedThumbnail"})
    opciones["postprocessors"] = postprocesos

    with yt_dlp.YoutubeDL(opciones) as ydl:
        ydl.download([link])


def carpeta_de_trabajo() -> Path:
    if MODO_NUBE:
        if "carpeta_temp" not in st.session_state:
            st.session_state.carpeta_temp = tempfile.mkdtemp(prefix="ytmp3_")
        return Path(st.session_state.carpeta_temp)
    return Path(st.session_state.get("carpeta_txt", str(CARPETA_POR_DEFECTO))).expanduser()


# ---------- interfaz ----------
st.title("🎵 YouTube a MP3")
st.caption("Pega uno o varios links (uno por línea). También sirven playlists.")

faltan = falta_programa()
if faltan:
    if MODO_NUBE:
        st.error("Falta instalar en el servidor: **" + ", ".join(faltan) + "**.")
    else:
        st.warning(
            "Falta instalar: **" + ", ".join(faltan) + "**. "
            "Cierra la app y ábrela de nuevo con el archivo *Iniciar*, que los instala."
        )

links_texto = st.text_area("Links de YouTube", height=140,
                           placeholder="https://www.youtube.com/watch?v=...")

calidad = st.selectbox(
    "Calidad", ["320", "192", "128"], index=1,
    format_func=lambda x: {"320": "Alta (320 kbps)",
                           "192": "Normal (192 kbps)",
                           "128": "Liviana (128 kbps)"}[x])
if not MODO_NUBE:
    st.text_input("Guardar en", str(CARPETA_POR_DEFECTO), key="carpeta_txt")

c1, c2 = st.columns(2)
portada = c1.checkbox("Poner la miniatura como carátula", value=True)
etiqueta_playlist = ("Si es playlist, bajarla completa"
                     + (f" (máx. {MAX_PLAYLIST_NUBE})" if MODO_NUBE else ""))
playlist = c2.checkbox(etiqueta_playlist, value=False)

if "resultados" not in st.session_state:
    st.session_state.resultados = []

if st.button("Convertir", type="primary", use_container_width=True,
             disabled=bool(faltan)):
    links = [l.strip() for l in links_texto.splitlines() if l.strip()]
    if not links:
        st.error("Pega al menos un link.")
    else:
        carpeta = carpeta_de_trabajo()
        if MODO_NUBE:  # en la nube, cada conversión empieza limpia
            for viejo in carpeta.glob("*"):
                viejo.unlink(missing_ok=True)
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
                texto = str(e)
                if "Sign in to confirm" in texto or "bot" in texto.lower():
                    texto = ("YouTube bloqueó la descarga desde este servidor "
                             "(pide confirmar que no eres un robot).")
                estado.error(f"No se pudo convertir: {texto}")
                errores.append(link)
        st.session_state.resultados = [str(p) for p in mp3_recientes(carpeta, inicio)]
        st.session_state.carpeta = str(carpeta)
        if errores and not MODO_NUBE:
            st.warning(f"{len(errores)} link(s) fallaron. Si fallan todos, "
                       "cierra y vuelve a abrir la app: el archivo Iniciar "
                       "actualiza el descargador, y YouTube lo cambia seguido.")

archivos = [Path(r) for r in st.session_state.resultados if Path(r).exists()]
if archivos:
    st.divider()
    st.subheader(f"Archivos listos ({len(archivos)})")
    if not MODO_NUBE and st.button("📂 Abrir carpeta"):
        abrir_carpeta(Path(st.session_state.carpeta))
    if len(archivos) > 1:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as z:
            for p in archivos:
                z.write(p, arcname=p.name)
        st.download_button("⬇️ Descargar todos (.zip)", data=buffer.getvalue(),
                           file_name="youtube-mp3.zip", mime="application/zip",
                           type="primary", use_container_width=True)
    for p in archivos:
        st.download_button(f"⬇️ {p.name}", data=p.read_bytes(),
                           file_name=p.name, mime="audio/mpeg",
                           key=str(p), use_container_width=True)

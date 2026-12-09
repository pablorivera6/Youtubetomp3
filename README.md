# YouTube a MP3

App local para convertir links de YouTube (videos o playlists) en MP3. Corre en tu computador y se abre en el navegador.

- Pega uno o varios links, uno por línea.
- Calidad: 128, 192 o 320 kbps.
- Pone la miniatura del video como carátula y guarda título y artista en el archivo.
- Los MP3 quedan en **Descargas > YouTube MP3** (se puede cambiar).

## Instalar y abrir

### Mac
Necesitas [Homebrew](https://brew.sh). Abre la Terminal y pega:

```bash
git clone https://github.com/pablorivera6/Youtubetomp3.git ~/Youtubetomp3 && cd ~/Youtubetomp3 && ./"Iniciar (Mac).command"
```

Las siguientes veces basta con:

```bash
cd ~/Youtubetomp3 && git pull && ./"Iniciar (Mac).command"
```

### Windows
Necesitas [Python](https://www.python.org/downloads/) (marca "Add Python to PATH" al instalar). Descarga el repositorio (botón verde **Code > Download ZIP**), descomprímelo y haz doble clic en `Iniciar (Windows).bat`.

La primera vez instala lo necesario (ffmpeg, deno y las librerías de Python) y tarda unos minutos.

## Versión en la nube
La misma app corre en Streamlit Community Cloud. Para activarla ahí:
- `packages.txt` instala ffmpeg en el servidor y `deno` viene en `requirements.txt`.
- En la configuración de la app (Settings > Secrets) agrega:

```toml
APP_PASSWORD = "tu-contraseña"
```

Con eso la página pide contraseña y entrega los MP3 como descarga en el navegador. En la nube las playlists se limitan a 25 videos.

## Si deja de funcionar
YouTube cambia su sistema seguido. Vuelve a abrir la app con el archivo *Iniciar*: cada vez que arranca actualiza el componente que descarga (yt-dlp).

## Cómo está hecha
- `app.py`: interfaz en Streamlit + descarga con yt-dlp.
- `ffmpeg`: convierte el audio a MP3.
- `deno`: motor de JavaScript que YouTube exige para descargar.

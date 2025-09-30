import streamlit as st
from pathlib import Path
import shutil
import subprocess
import sys
import re
import importlib.util


def clean_youtube_url(url: str) -> str:
    """Extrai só o parâmetro v= e devolve a URL limpa."""
    m = re.search(r"v=([a-zA-Z0-9_-]{11})", url)
    if m:
        video_id = m.group(1)
        return f"https://www.youtube.com/watch?v={video_id}"
    return url

def clean_youtube_url(url: str) -> str:
    m = re.search(r"v=([a-zA-Z0-9_-]{11})", url)
    if m:
        return f"https://www.youtube.com/watch?v={m.group(1)}"
    return url
    
# ----------------- Config UI -----------------
st.set_page_config(page_title="YouTube Take", page_icon="🎬", layout="centered")

st.title("🎬 YouTube Take")
st.write("Cole o link do YouTube, escolha o formato e clique em **Download**.")

# ----------------- Helpers -----------------
def locate_yt_dlp_cmd():
    """Retorna comando base yt-dlp ou None se não encontrado."""
    for name in ("yt-dlp", "yt_dlp"):
        if shutil.which(name):
            return [name]
    if importlib.util.find_spec("yt_dlp"):
        return [sys.executable, "-m", "yt_dlp"]
    return None

def ffmpeg_exists():
    return shutil.which("ffmpeg") is not None

def get_output_template():
    out_dir = Path("downloads")
    out_dir.mkdir(parents=True, exist_ok=True)
    return str(out_dir / "%(title)s.%(ext)s")

# ----------------- Checagens iniciais -----------------
yt_cmd_base = locate_yt_dlp_cmd()
if not yt_cmd_base:
    st.error("❌ yt-dlp não encontrado. Instale com: `pip install -U yt-dlp`.")
    st.stop()

# ----------------- Form -----------------
with st.form("yt_form"):
    url = st.text_input("Link do YouTube", placeholder="https://www.youtube.com/watch?v=...")
    audio_only = st.checkbox("Baixar apenas áudio (MP3)", value=True)
    submit = st.form_submit_button("⬇️ Download")

# ----------------- Processo -----------------
if submit:
    if not url:
        st.warning("Cole um link válido.")
        st.stop()

    url = clean_youtube_url(url)

    out_template = get_output_template()

    if audio_only and not ffmpeg_exists():
        st.warning("⚠️ ffmpeg não encontrado. A conversão para MP3 pode falhar.")

    if audio_only:
        cmd = (
            yt_cmd_base
            + [
                "--no-playlist",
                "-x",
                "--audio-format",
                "mp3",
                "--audio-quality",
                "0",
                "--restrict-filenames",
                "-o",
                out_template,
                url,
            ]
        )
    else:
        cmd = (
            yt_cmd_base
            + [
                "--no-playlist",
                "-f",
                "best",
                "--restrict-filenames",
                "-o",
                out_template,
                url,
            ]
        )

    st.info("🔄 Baixando... isso pode levar alguns minutos.")
    progress = st.progress(0)
    status = st.empty()

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1,
    )

    found_dest = None
    for raw_line in proc.stdout:
        line = raw_line.strip()

        # Captura progresso tipo "[download]   7.8% of ~12.34MiB"
        m = re.search(r"(\d+(?:\.\d+)?)%", line)
        if m:
            pct = float(m.group(1))
            progress.progress(int(pct))
            status.text(f"Progresso: {pct:.1f}%")

        # Captura o arquivo destino
        m2 = re.search(r"Destination:\s*(.+)$", line)
        if m2:
            found_dest = Path(m2.group(1).strip())

    proc.wait()

    if proc.returncode != 0:
        st.error("❌ Erro durante o download. Veja se o link é válido.")
    else:
        progress.progress(100)
        st.success("✅ Download finalizado!")

        if found_dest and found_dest.exists():
            with open(found_dest, "rb") as f:
                mime = "audio/mpeg" if audio_only else "video/mp4"
                st.download_button(
                    label="📥 Baixar mídia",
                    data=f,
                    file_name=found_dest.name,
                    mime=mime,
                )
        else:
            st.error("Não consegui localizar o arquivo baixado.")

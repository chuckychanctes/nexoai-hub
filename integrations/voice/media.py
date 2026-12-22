import shutil
from pathlib import Path
from uuid import UUID

ALLOWED_AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
ALLOWED_VIDEO_EXT = {".mp4", ".webm", ".mov", ".mkv"}
ALLOWED_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
MAX_MEDIA_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

_ALLOWED_BY_KIND = {
    "audio": ALLOWED_AUDIO_EXT,
    "video": ALLOWED_VIDEO_EXT,
    "image": ALLOWED_IMAGE_EXT,
}


def is_ffmpeg_available() -> bool:
    """Indica si el binario ffmpeg esta disponible en el sistema."""
    return shutil.which("ffmpeg") is not None


def validate_media_filename(filename: str, kind: str) -> str:
    """Valida nombre de archivo evitando path traversal y extensiones no permitidas."""
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError("Nombre de archivo invalido")

    ext = Path(filename).suffix.lower()
    allowed = _ALLOWED_BY_KIND.get(kind, set())
    if ext not in allowed:
        raise ValueError(f"Extension no permitida para {kind}: {ext}")

    return filename


def resolve_project_media_dir(base_dir: Path, project_id: UUID) -> Path:
    """Devuelve el directorio aislado de medios para un proyecto."""
    return base_dir / "data" / "media" / str(project_id)


def build_ffmpeg_compose_command(
    image_path: str,
    audio_path: str,
    output_path: str,
    *,
    vertical: bool = False,
) -> list[str]:
    """Construye un comando FFmpeg seguro (lista de argumentos, sin shell=True)."""
    resolution = "720:1280" if vertical else "1280:720"
    vf = (
        f"scale={resolution}:force_original_aspect_ratio=decrease,"
        f"pad={resolution}:(ow-iw)/2:(oh-ih)/2"
    )
    return [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        image_path,
        "-i",
        audio_path,
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-vf",
        vf,
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-pix_fmt",
        "yuv420p",
        "-shortest",
        output_path,
    ]


def _format_srt_timestamp(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def generate_srt_subtitles(segments: list[dict]) -> str:
    """Genera contenido de subtitulos en formato SRT a partir de segmentos."""
    blocks: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        start = _format_srt_timestamp(float(seg["start"]))
        end = _format_srt_timestamp(float(seg["end"]))
        text = str(seg["text"]).strip()
        blocks.append(f"{idx}\n{start} --> {end}\n{text}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")

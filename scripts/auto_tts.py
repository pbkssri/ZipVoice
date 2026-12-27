import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS_DIR = ROOT / "topics"
OUT_DIR = ROOT / "rendered_audio"
TEMPLATE_DIR = ROOT / "voice_template"
PROMPT_WAV = TEMPLATE_DIR / "prompt.wav"
PROMPT_TEXT_FILE = TEMPLATE_DIR / "prompt.txt"
MODEL_NAME = os.environ.get("ZIPVOICE_MODEL", "zipvoice_distill")
FORCE_RENDER = os.environ.get("FORCE_RENDER", "false").lower() == "true"
MAX_CHARS = 240


def chunk_text(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    sentences = re.split(r"(?<=[.!?।])\s+", text)
    chunks, current = [], ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(current) + len(sent) + 1 <= max_chars:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current)
            if len(sent) <= max_chars:
                current = sent
            else:
                words = sent.split()
                buf = ""
                for w in words:
                    if len(buf) + len(w) + 1 <= max_chars:
                        buf = f"{buf} {w}".strip()
                    else:
                        if buf:
                            chunks.append(buf)
                        buf = w
                current = buf
    if current:
        chunks.append(current)
    return chunks


def render_topic(txt_path: Path, prompt_text: str) -> None:
    out_mp3 = OUT_DIR / f"{txt_path.stem}.mp3"
    if out_mp3.exists() and not FORCE_RENDER:
        print(f"Skipping {txt_path.name} ({out_mp3.name} already exists).")
        return

    raw_text = txt_path.read_text(encoding="utf-8").strip()
    chunks = chunk_text(raw_text)
    if not chunks:
        print(f"Skipping empty file: {txt_path.name}")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        wav_files = []
        for idx, chunk in enumerate(chunks):
            wav_path = tmp_dir / f"chunk_{idx:03d}.wav"
            cmd = [
                sys.executable,
                "-m",
                "zipvoice.bin.infer_zipvoice",
                "--model-name",
                MODEL_NAME,
                "--prompt-wav",
                str(PROMPT_WAV),
                "--prompt-text",
                prompt_text,
                "--text",
                chunk,
                "--res-wav-path",
                str(wav_path),
            ]
            print(f"[{txt_path.name}] Chunk {idx + 1}/{len(chunks)}: {chunk[:60]}...")
            subprocess.run(cmd, check=True)
            wav_files.append(wav_path)

        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{w.as_posix()}'" for w in wav_files),
            encoding="utf-8",
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-codec:a",
                "libmp3lame",
                "-qscale:a",
                "2",
                str(out_mp3),
            ],
            check=True,
        )
    print(f"Rendered -> {out_mp3}")


def main() -> int:
    if not PROMPT_WAV.exists() or not PROMPT_TEXT_FILE.exists():
        print(
            "ERROR: Missing voice template. Upload both "
            "voice_template/prompt.wav and voice_template/prompt.txt."
        )
        return 1

    prompt_text = PROMPT_TEXT_FILE.read_text(encoding="utf-8").strip()
    if not prompt_text:
        print("ERROR: voice_template/prompt.txt is empty.")
        return 1

    TOPICS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    txt_files = sorted(TOPICS_DIR.rglob("*.txt"))
    if not txt_files:
        print("No .txt files found in topics/.")
        return 0

    for txt_file in txt_files:
        render_topic(txt_file, prompt_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

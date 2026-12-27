# Voice Template

Upload these two files here to clone your target voice:

- `prompt.wav` — Clean single-speaker reference audio (ideally 24 kHz mono WAV, minimal pauses).
- `prompt.txt` — Exact verbatim transcript of `prompt.wav`.

Once both files are present, uploading any `.txt` file to `topics/` triggers `.github/workflows/auto_tts.yml` and commits the cloned `.mp3` into `rendered_audio/`.

# Kokoro PDF Narrator — Docker CLI Guide

Convert PDF and EPUB files into audiobooks using Kokoro TTS, fully containerized.
No Python install required — just Docker.

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- For GPU: NVIDIA GPU + [nvidia-container-toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)

---

## Project Structure

```
Kokoro-main/
├── Dockerfile          # CPU image (ARM64 + x86_64)
├── Dockerfile.gpu      # GPU image (NVIDIA CUDA 12.4, x86_64 only)
├── docker-compose.yml  # Optional: run CPU or GPU service by name
├── cli.py              # Headless CLI wrapper (our addition)
├── input/              # ← Put your PDF/EPUB files here
└── audiobooks/         # ← Generated audio files appear here
```

---

## Quick Start

### 1. Build the image

**CPU (works on Intel, AMD, Apple Silicon):**
```bash
docker build -t kokoro-narrator:cpu .
```

**GPU (NVIDIA only, Linux/Windows with CUDA 12.4):**
```bash
docker build -f Dockerfile.gpu -t kokoro-narrator:gpu .
```

> First build takes 5–10 minutes. Subsequent builds are instant (cached).

---

### 2. Add your file

```bash
cp /path/to/your/book.pdf input/
```

---

### 3. Generate an audiobook

**CPU:**
```bash
docker run --rm \
  -v "$(pwd)/input:/app/input" \
  -v "$(pwd)/audiobooks:/app/audiobooks" \
  kokoro-narrator:cpu \
  python cli.py \
    --input /app/input/book.pdf \
    --voice af_heart \
    --output /app/audiobooks
```

**GPU:**
```bash
docker run --rm --gpus all \
  -v "$(pwd)/input:/app/input" \
  -v "$(pwd)/audiobooks:/app/audiobooks" \
  kokoro-narrator:gpu \
  python cli.py \
    --input /app/input/book.pdf \
    --voice af_heart \
    --output /app/audiobooks
```

Your audio file will appear in `audiobooks/audio/` when done.

---

## CLI Options

| Option | Default | Description |
|---|---|---|
| `--input` | required | Path to PDF or EPUB file inside container |
| `--output` | `/app/audiobooks` | Output directory for audio files |
| `--voice` | `af_heart` | Voice to use for narration |
| `--speed` | `1.0` | Speech speed multiplier (e.g. `0.8` slower, `1.2` faster) |
| `--mode` | `whole` | `whole` = one audio file, `chapters` = split by TOC |
| `--format` | `wav` | Output format: `wav` or `mp3` |
| `--list-voices` | — | Print all available voices and exit |

### Examples

**List all voices:**
```bash
docker run --rm kokoro-narrator:cpu python cli.py --input dummy --list-voices
```

**Use a British male voice, split by chapters, output MP3:**
```bash
docker run --rm \
  -v "$(pwd)/input:/app/input" \
  -v "$(pwd)/audiobooks:/app/audiobooks" \
  kokoro-narrator:cpu \
  python cli.py \
    --input /app/input/book.epub \
    --voice bm_george \
    --mode chapters \
    --format mp3 \
    --output /app/audiobooks
```

**Slower narration speed:**
```bash
docker run --rm \
  -v "$(pwd)/input:/app/input" \
  -v "$(pwd)/audiobooks:/app/audiobooks" \
  kokoro-narrator:cpu \
  python cli.py \
    --input /app/input/book.pdf \
    --voice am_liam \
    --speed 0.9 \
    --output /app/audiobooks
```

---

## Available Voices

| Code | Gender | Accent |
|---|---|---|
| `af_heart`, `af_sky`, `af_bella`, `af_sarah` ... | Female | American |
| `am_liam`, `am_adam`, `am_michael` ... | Male | American |
| `bf_alice`, `bf_emma`, `bf_lily` ... | Female | British |
| `bm_george`, `bm_daniel`, `bm_lewis` ... | Male | British |
| `jf_alpha`, `jm_kumo` ... | Female/Male | Japanese |
| `zf_xiaoxiao`, `zm_yunxi` ... | Female/Male | Chinese |
| `ef_dora`, `em_alex` ... | Female/Male | Spanish |
| `ff_siwis` | Female | French |

Run `--list-voices` for the full list.

---

## Using docker-compose

Edit the `command:` line in `docker-compose.yml`, then:

```bash
# CPU
docker compose run kokoro-cpu python cli.py --input /app/input/book.pdf --voice af_heart --output /app/audiobooks

# GPU
docker compose run kokoro-gpu python cli.py --input /app/input/book.pdf --voice af_heart --output /app/audiobooks
```

---

## Persist the Model Cache

The Kokoro model (~300MB) downloads from Hugging Face on first run.
To avoid re-downloading after container restarts, mount a local cache folder:

```bash
mkdir -p hf_cache

docker run --rm \
  -v "$(pwd)/input:/app/input" \
  -v "$(pwd)/audiobooks:/app/audiobooks" \
  -v "$(pwd)/hf_cache:/root/.cache/huggingface" \
  kokoro-narrator:cpu \
  python cli.py --input /app/input/book.pdf --voice af_heart --output /app/audiobooks
```

---

## Performance

| Mode | Device | ~Speed for 100-page PDF |
|---|---|---|
| CPU | Intel/AMD/Apple Silicon | 15–40 min |
| GPU | NVIDIA (e.g. RTX 3080) | 1–3 min |

> CPU time depends heavily on text length, not page count. A CV takes ~2 min; a full novel may take hours.

---

## Troubleshooting

**Container exits with no output?**
The model is downloading silently. Run `docker stats` in another terminal to confirm activity.

**`No such file or directory` for input?**
Make sure the file is in the `input/` folder and you're using `/app/input/filename` (not your Mac path) inside the container.

**Audio sounds cut off?**
Use `--mode chapters` to split the book — very long texts may hit memory limits in `whole` mode on CPU.

**Want to rebuild from scratch?**
```bash
docker build --no-cache -t kokoro-narrator:cpu .
```
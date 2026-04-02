# ─────────────────────────────────────────────
# Kokoro PDF Narrator — CPU-only, headless
# Works on x86_64 AND ARM64 (aarch64)
# ─────────────────────────────────────────────
FROM python:3.12-slim

# ── System deps ──────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    libespeak-ng-dev \
    libsndfile1 \
    git \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ── eSpeak environment variables ─────────────
ENV PHONEMIZER_ESPEAK_PATH=/usr/bin/espeak-ng

# ── Disable GUI / Tkinter display ────────────
ENV MPLBACKEND=Agg
ENV DISPLAY=""

# ── Working directory ─────────────────────────
WORKDIR /app

# ── Clone the repo ───────────────────────────
RUN git clone https://github.com/ahmedshibat/Kokoro.git .

# ── Detect arch and set espeak lib path ──────
RUN ARCH=$(uname -m) && \
    if [ "$ARCH" = "aarch64" ]; then \
        echo "PHONEMIZER_ESPEAK_LIBRARY=/usr/lib/aarch64-linux-gnu/libespeak-ng.so.1" >> /etc/environment; \
    else \
        echo "PHONEMIZER_ESPEAK_LIBRARY=/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1" >> /etc/environment; \
    fi
ENV PHONEMIZER_ESPEAK_LIBRARY=/usr/lib/aarch64-linux-gnu/libespeak-ng.so.1

# ── Install PyTorch — plain version works on x86_64 AND ARM64 ────────────
RUN pip install --no-cache-dir \
    torch==2.6.0 \
    torchaudio==2.6.0

# ── Step 1: Install spacy and its problematic ARM64 deps first ───────────
# blis==1.2.0, spacy==3.8.4, thinc==8.3.4, murmurhash==1.0.12,
# cymem==2.0.11, preshed==3.0.9 all lack aarch64 wheels at their pinned
# versions. Let pip resolve compatible versions for ARM64 automatically.
RUN pip install --no-cache-dir \
    "spacy>=3.8.6" \
    "spacy-legacy>=3.0.12" \
    "spacy-loggers>=1.0.5" && \
    python -m spacy download en_core_web_sm

# ── Step 2: Install the rest of requirements, skipping resolved packages ──
# Filter out:
#   - torch/torchaudio/torchvision  (installed above)
#   - deepspeed / nvidia-ml-py      (CUDA-only)
#   - win32_setctime                (Windows-only)
#   - spacy and all its low-level deps (installed above, let pip keep them)
#   - en_core_web_sm                (installed via spacy download)
#   - PyQt6 / ttkbootstrap          (GUI — not needed headless)
RUN grep -vE '^\s*(torch==|torchaudio==|torchvision==|deepspeed==|win32_setctime==|nvidia-ml-py==|spacy|blis==|thinc==|murmurhash==|cymem==|preshed==|en_core_web_sm|PyQt6|ttkbootstrap)' \
        requirements.txt > /tmp/requirements_cpu.txt && \
    pip install --no-cache-dir -r /tmp/requirements_cpu.txt

# ── Copy CLI wrapper ──────────────────────────
COPY cli.py /app/cli.py

# ── Volumes for input/output ─────────────────
VOLUME ["/app/input", "/app/audiobooks"]

# ── Default command ───────────────────────────
CMD ["python", "cli.py", "--help"]
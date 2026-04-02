#!/usr/bin/env python3
"""
cli.py — Headless CLI for Kokoro PDF Narrator
Usage:
    python cli.py --input /app/input/book.pdf --voice af_heart --output /app/audiobooks
"""

import argparse
import os
import sys
import glob

def main():
    parser = argparse.ArgumentParser(description="Kokoro PDF/EPUB to Audiobook CLI")
    parser.add_argument("--input",   required=True,  help="Path to input PDF or EPUB file")
    parser.add_argument("--output",  default="/app/audiobooks", help="Output directory for audio files")
    parser.add_argument("--voice",   default="af_heart", help="Voice to use (default: af_heart)")
    parser.add_argument("--speed",   type=float, default=1.0, help="Speech speed (default: 1.0)")
    parser.add_argument("--mode",    default="whole", choices=["whole", "chapters"],
                        help="Extraction mode: 'whole' (one file) or 'chapters' (split by TOC). Default: whole")
    parser.add_argument("--format",  default="wav", choices=["wav", "mp3"], help="Output audio format")
    parser.add_argument("--list-voices", action="store_true", help="List all available voices and exit")
    args = parser.parse_args()

    # ── List voices ───────────────────────────────────────────────────────
    from generate_audiobook_kokoro import available_voices
    if args.list_voices:
        print("Available voices:")
        for v in available_voices():
            print(f"  {v}")
        sys.exit(0)

    # ── Validate input ────────────────────────────────────────────────────
    if not os.path.isfile(args.input):
        print(f"ERROR: Input file not found: {args.input}")
        sys.exit(1)

    ext = os.path.splitext(args.input)[1].lower()
    if ext not in (".pdf", ".epub"):
        print(f"ERROR: Unsupported file type '{ext}'. Only .pdf and .epub are supported.")
        sys.exit(1)

    os.makedirs(args.output, exist_ok=True)

    # ── Step 1: Extract text ──────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  STEP 1: Extracting text from {os.path.basename(args.input)}")
    print(f"{'='*60}")

    text_dir = os.path.join(args.output, "extracted_text")
    from extract import extract_book
    extract_book(
        file_path=args.input,
        use_toc=True,
        extract_mode=args.mode,
        output_dir=text_dir,
        progress_callback=lambda p: print(f"  Extraction progress: {p}%") if p and p % 20 == 0 else None
    )

    # ── Step 2: Find extracted text files ─────────────────────────────────
    txt_files = sorted(glob.glob(os.path.join(text_dir, "*.txt")))
    if not txt_files:
        print("ERROR: No text files were extracted. Cannot generate audio.")
        sys.exit(1)
    print(f"\n  Found {len(txt_files)} text file(s) to synthesize.")

    # ── Step 3: Initialize Kokoro pipeline ────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  STEP 2: Initializing Kokoro TTS (voice: {args.voice})")
    print(f"{'='*60}\n")

    import torch
    from kokoro import KPipeline
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"  Using device: {device}")
    pipeline = KPipeline(lang_code="a", device=device)  # 'a' = American English

    # ── Step 4: Generate audio for each text file ─────────────────────────
    print(f"\n{'='*60}")
    print(f"  STEP 3: Generating audio")
    print(f"{'='*60}\n")

    from generate_audiobook_kokoro import generate_audio_for_file_kokoro

    audio_dir = os.path.join(args.output, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    for i, txt_file in enumerate(txt_files, 1):
        base = os.path.splitext(os.path.basename(txt_file))[0]
        out_audio = os.path.join(audio_dir, f"{base}.{args.format}")
        print(f"\n  [{i}/{len(txt_files)}] Synthesizing: {base}")
        success = generate_audio_for_file_kokoro(
            input_path=txt_file,
            pipeline=pipeline,
            voice=args.voice,
            output_path=out_audio,
            speed=args.speed,
        )
        if success:
            print(f"  ✓ Saved: {out_audio}")
        else:
            print(f"  ✗ Failed or skipped: {base}")

    print(f"\n{'='*60}")
    print(f"  Done! Audio files saved in: {audio_dir}")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
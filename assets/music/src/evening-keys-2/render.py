#!/usr/bin/env python3
"""Deterministic single-track generator.
Writes intermediates under /Volumes/eyedisk/tmp/music-build (or $TMPDIR fallback)
and encodes the bar-exact loop to assets/music/<track>.flac with ffmpeg.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACK_ID = HERE.name
MUSIC_DIR = HERE.parent.parent
ENGINE_DIR = HERE.parent / "_engine"
sys.path.insert(0, str(ENGINE_DIR))

import synth_engine as se
import midi_export as me

def get_build_dir():
    eyedisk_tmp = Path("/Volumes/eyedisk/tmp/music-build") / TRACK_ID
    try:
        eyedisk_tmp.mkdir(parents=True, exist_ok=True)
        return eyedisk_tmp
    except OSError:
        fallback = Path(os.environ.get("TMPDIR", "/tmp")) / "swift-evo-music-build" / TRACK_ID
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback

def encode_flac(wav_path: Path, out_path: Path):
    # FLAC is lossless and adds no encoder padding, so the loop repeats without a gap.
    # AAC (.m4a) adds about 60 ms of padding that is audible at each loop seam.
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
        "-c:a", "flac", "-compression_level", "8", str(out_path)
    ], check=True)

def main():
    score = json.loads((HERE / "score.json").read_text())
    patch = json.loads((HERE / "patch.json").read_text())
    build_dir = get_build_dir()
    wav_out = build_dir / f"{TRACK_ID}.wav"
    mid_out = HERE / f"{TRACK_ID}.mid"
    m4a_out = MUSIC_DIR / f"{TRACK_ID}.flac"

    me.export_score_to_midi(score, str(mid_out))
    stereo = se.render_score(score, patch)
    se.save_wav16(str(wav_out), stereo)
    encode_flac(wav_out, m4a_out)
    print(f"[OK] Rendered {m4a_out} ({stereo.shape[0]} samples, {stereo.shape[0]/se.SR:.3f}s)")

if __name__ == "__main__":
    main()

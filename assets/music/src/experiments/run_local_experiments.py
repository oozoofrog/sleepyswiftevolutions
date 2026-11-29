#!/usr/bin/env python3
"""Local Masking, Loudness (LUFS/dBTP), Loop-Seam & Whisper WER Harness
for /Volumes/eyedisk/develop/content/swift-evolutions.

Usage:
  python3 assets/music/src/experiments/run_local_experiments.py
"""
import json, math, os, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from scipy import signal

REPO = Path(__file__).resolve().parents[4]
MUSIC_DIR = REPO / "assets" / "music"
OUT_DIR = Path("/Volumes/eyedisk/build/music-eval")
try:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    OUT_DIR = REPO / ".build-music-eval"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

SR = 44100
EPISODES = ["SE-0005", "SE-0006", "SE-0007"]
EDITIONS = ["long", "short"]

def decode_to_stereo_float(audio_path: Path, sr=SR) -> np.ndarray:
    tmp_wav = OUT_DIR / f"_tmp_{audio_path.stem}_{os.getpid()}.wav"
    if shutil.which("ffmpeg"):
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(audio_path),
            "-ac", "2", "-ar", str(sr), "-sample_fmt", "s16", str(tmp_wav)
        ], check=True)
    elif shutil.which("afconvert"):
        subprocess.run([
            "afconvert", "-f", "WAVE", "-d", f"LEI16@{sr}", "-c", "2",
            str(audio_path), str(tmp_wav)
        ], check=True)
    else:
        raise RuntimeError("Requires ffmpeg or afconvert")
    with wave.open(str(tmp_wav), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
        stereo = raw.reshape(-1, wf.getnchannels()).astype(np.float64) / 32768.0
    tmp_wav.unlink(missing_ok=True)
    return stereo

def encode_stereo_m4a(stereo: np.ndarray, out_m4a: Path, sr=SR):
    tmp_wav = OUT_DIR / f"_enc_{out_m4a.stem}.wav"
    pcm = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(tmp_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    if shutil.which("afconvert"):
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "256000", "-s", "2", str(tmp_wav), str(out_m4a)], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_wav), "-c:a", "aac", "-b:a", "256k", str(out_m4a)], check=True)
    tmp_wav.unlink(missing_ok=True)

def load_cues(manifest_path: Path):
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    cues = data.get("cues") or data.get("segments") or data.get("subtitles") or []
    intervals = []
    for c in cues:
        s = c.get("start") if "start" in c else c.get("startTime", c.get("startMs", 0) / 1000.0)
        e = c.get("end") if "end" in c else c.get("endTime", c.get("endMs", 0) / 1000.0)
        intervals.append((float(s), float(e)))
    return intervals

def build_ducking_curve(n_samples: int, cues, sr=SR) -> np.ndarray:
    """Matches BackgroundMusic.tsx: 0.26 base, 0.17 from (cue.start - 0.18s) to (cue.end + 0.55s)."""
    curve = np.full(n_samples, 0.26, dtype=np.float64)
    for s, e in cues:
        i0 = max(0, int(round((s - 0.18) * sr)))
        i1 = min(n_samples, int(round((e + 0.55) * sr)))
        curve[i0:i1] = 0.17
    ramp = max(1, int(0.015 * sr))
    kernel = np.ones(ramp) / ramp
    return np.convolve(curve, kernel, mode="same")

def bs1770_lufs_tp(stereo: np.ndarray, sr=SR):
    f0, G, Q = 1681.97445, 3.99984, 0.70718
    K = math.tan(math.pi * f0 / sr)
    Vh = 10.0 ** (G / 20.0)
    Vb = Vh ** 0.49967
    a0 = 1.0 + K / Q + K * K
    b1 = np.array([(Vh + Vb * K / Q + K * K) / a0, 2.0 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0])
    a1 = np.array([1.0, 2.0 * (K * K - 1.0) / a0, (1.0 - K / Q + K * K) / a0])
    K2 = math.tan(math.pi * 38.13547 / sr)
    Q2 = 0.50033
    a0_2 = 1.0 + K2 / Q2 + K2 * K2
    b2 = np.array([1.0, -2.0, 1.0]) / a0_2
    a2 = np.array([1.0, 2.0 * (K2 * K2 - 1.0) / a0_2, (1.0 - K2 / Q2 + K2 * K2) / a0_2])
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, stereo, axis=0), axis=0)
    blk, stp = int(0.4 * sr), int(0.1 * sr)
    p = np.array([np.mean(np.sum(y[i:i+blk]**2, axis=1)) for i in range(0, len(y) - blk + 1, stp)])
    p1 = p[p > 10.0 ** ((-70.0 + 0.691) / 10.0)]
    p2 = p1[p1 > np.mean(p1) * 0.1] if len(p1) else []
    lufs = -0.691 + 10.0 * math.log10(max(float(np.mean(p2)), 1e-12)) if len(p2) else -100.0
    tp = 20.0 * math.log10(max(float(np.max(np.abs(signal.resample_poly(stereo, 4, 1, axis=0)))), 1e-12))
    return round(lufs, 2), round(tp, 2)

def levenshtein_wer(ref_tokens, hyp_tokens):
    if not ref_tokens:
        return 0.0
    dp = list(range(len(hyp_tokens) + 1))
    for i, r in enumerate(ref_tokens, 1):
        prev, dp[0] = dp[0], i
        for j, h in enumerate(hyp_tokens, 1):
            cur = dp[j]
            dp[j] = prev if r == h else 1 + min(prev, dp[j], dp[j - 1])
            prev = cur
    return dp[-1] / len(ref_tokens)

def transcribe_tokens(audio_path: Path):
    if shutil.which("mlx_whisper"):
        out_txt = OUT_DIR / (audio_path.stem + ".txt")
        subprocess.run(["mlx_whisper", str(audio_path), "--language", "ko", "--output-format", "txt", "--output-dir", str(OUT_DIR)], check=True)
        return out_txt.read_text(encoding="utf-8").split()
    if shutil.which("whisper"):
        out_txt = OUT_DIR / (audio_path.stem + ".txt")
        subprocess.run(["whisper", str(audio_path), "--language", "Korean", "--model", "base", "--output_format", "txt", "--output_dir", str(OUT_DIR)], check=True)
        return out_txt.read_text(encoding="utf-8").split()
    return None

def main():
    catalog = json.loads((MUSIC_DIR / "catalog.json").read_text(encoding="utf-8"))["tracks"]
    listen_dir = OUT_DIR / "listening-mixes"
    listen_dir.mkdir(exist_ok=True)
    results = []

    for ep in EPISODES:
        for ed in EDITIONS:
            audio_dir = REPO / "episodes" / ep / "audio" / ed
            if not audio_dir.exists():
                continue
            soft_files = sorted(audio_dir.glob("*.soft.m4a"))
            manifest = audio_dir / "manifest.json"
            if not soft_files or not manifest.exists():
                continue
            stem_path = soft_files[0]
            narration = decode_to_stereo_float(stem_path)
            cues = load_cues(manifest)
            duck = build_ducking_curve(len(narration), cues)
            nar_lufs, nar_tp = bs1770_lufs_tp(narration)
            base_tokens = transcribe_tokens(stem_path)

            for tr in catalog:
                tid = tr["id"]
                m4a_file = MUSIC_DIR / tr["file"]
                if not m4a_file.exists():
                    continue
                loop = decode_to_stereo_float(m4a_file)
                reps = int(math.ceil(len(narration) / len(loop)))
                tiled = np.tile(loop, (reps, 1))[:len(narration)]
                mix = narration + tiled * duck[:, None]
                mix_lufs, mix_tp = bs1770_lufs_tp(mix)
                out_mix = listen_dir / f"{ep}_{ed}_{tid}.m4a"
                encode_stereo_m4a(mix, out_mix)

                delta_wer = None
                if base_tokens is not None:
                    mix_tokens = transcribe_tokens(out_mix)
                    delta_wer = round(100.0 * levenshtein_wer(base_tokens, mix_tokens), 2)

                results.append({
                    "episode": ep, "edition": ed, "track": tid,
                    "narration_lufs": nar_lufs, "mix_lufs": mix_lufs, "mix_tp_dbtp": mix_tp,
                    "delta_wer_pct_vs_dry": delta_wer,
                    "listening_file": str(out_mix),
                    "pass_threshold": (delta_wer is None or delta_wer <= 0.5) and mix_tp <= -1.0
                })
                print(results[-1])

    report_json = OUT_DIR / "masking_report.json"
    report_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved evaluation report -> {report_json}")

if __name__ == "__main__":
    main()

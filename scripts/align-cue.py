#!/usr/bin/env python3
"""Print word timestamps for spoken caption cues of an episode.

Usage (run with the MLX-Audio environment):
  $MLX_AUDIO_PYTHON scripts/align-cue.py SE-0007 long 01-gist:4 02-problem:1 ...

Each argument is <sceneId>:<speech index>. Times are seconds from the start of that
cue in audio/<format>/manifest.json, which is what direction.references[].offsetSec
and consoleOutput cues expect.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from mlx_audio.stt.utils import load_model

ROOT = Path(__file__).resolve().parents[1]
ALIGNER = os.environ.get("QWEN3_ALIGNER_MODEL", "/Volumes/eyedisk/AI/Models/MLX-Audio/Qwen3-ForcedAligner-0.6B-8bit")


def main() -> None:
    episode, fmt, *targets = sys.argv[1:]
    if not targets:
        sys.exit(__doc__)
    folder = ROOT / "episodes" / episode
    manifest = json.loads((folder / "audio" / fmt / "manifest.json").read_text())
    script = json.loads((folder / "script.json").read_text())
    scenes = {s["id"]: s for s in script["scenes" if fmt == "long" else "shortsScenes"]}
    aligner = load_model(ALIGNER)
    tmp = os.environ.get("TMPDIR", "/Volumes/eyedisk/tmp")
    for target in targets:
        scene_id, index = target.rsplit(":", 1)
        entry = next(s for s in manifest["scenes"] if s["sceneId"] == scene_id)
        segment = scenes[scene_id]["speech"][int(index)]
        cue = next(c for c in entry["cues"] if c["text"] == segment["caption"])
        offset = entry["startSec"] + entry["leadInSec"]
        with tempfile.NamedTemporaryFile(suffix=".wav", dir=tmp) as wav:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0.0, cue["startSec"] - offset)),
                            "-to", str(cue["endSec"] - offset), "-i", str(folder / "audio" / entry["audioFile"]),
                            "-ac", "1", "-ar", "16000", wav.name], check=True)
            result = aligner.generate(audio=wav.name, text=segment["text"], language="Korean")
        words = [(t.text, round(float(t.start_time), 2)) for t in result.items]
        print(f"{target}\t{segment['caption']}\n\t{words}", flush=True)


if __name__ == "__main__":
    main()

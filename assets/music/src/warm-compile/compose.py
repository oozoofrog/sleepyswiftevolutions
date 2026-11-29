#!/usr/bin/env python3
"""Writes score.json for warm-compile.

Kick-forward narration bed (2026-11-29). Design rules measured against the library:
four-on-the-floor kick at 50-60 Hz, no snare, a faint offbeat hat above 5 kHz,
offbeat sub bass ducked by the kick (patch pump_db), a short motif below 1 kHz
every 4 bars, and at most four chords per 8 bars.
"""
import json
from pathlib import Path

BPM = 104
KEY = "D minor"
CHORDS = [([50, 57, 60, 64], 26, 2), ([46, 53, 57, 62], 34, 2), ([43, 50, 53, 58], 31, 2), ([45, 52, 55, 61], 33, 2)]        # (pad voicing, bass root, bars)
MOTIF = [(0.0, 62, 0.5), (1.0, 65, 0.5), (2.0, 69, 0.75), (3.0, 67, 0.75)]          # (beat offset in a 4-bar phrase, note, duration)
BASS_PATTERN = [0.5, 1.5, 2.5, 3.5]    # beat offsets inside a bar, octave hop on the last entry

events = []
bar = 0
for _ in range(2):         # 16 bars = two passes of an 8-bar progression
    for pad, root, bars in CHORDS:
        events.append({"role": "pad", "beat": bar * 4.0, "dur": bars * 4.0 - 0.3, "notes": pad, "vel": 0.55})
        for b in range(bar, bar + bars):
            for beat in range(4):
                events.append({"role": "drum", "kind": "kick", "beat": b * 4.0 + beat, "dur": 0.2, "vel": 0.86})
                events.append({"role": "drum", "kind": "hat", "beat": b * 4.0 + beat + 0.5, "dur": 0.06, "vel": 0.3})
            for i, off in enumerate(BASS_PATTERN):
                note = root + (12 if i == len(BASS_PATTERN) - 1 and b % 2 else 0)
                events.append({"role": "bass", "beat": b * 4.0 + off, "dur": 0.38, "note": note, "vel": 0.7})
        bar += bars
for phrase in range(4):
    for off, note, dur in MOTIF:
        lift = 2 if phrase == 3 and off == MOTIF[-1][0] else 0
        events.append({"role": "hook", "beat": phrase * 16.0 + off, "dur": dur, "note": note + lift, "vel": 0.6})
score = {"bpm": BPM, "bars": 16, "beats_per_bar": 4, "key": KEY, "events": events}
Path(__file__).with_name("score.json").write_text(json.dumps(score, indent=1) + "\n")
print(f"{len(events)} events")

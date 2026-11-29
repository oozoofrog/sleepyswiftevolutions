#!/usr/bin/env python3
"""Writes score.json for quiet-pulse-2.

Remake of quiet-pulse.m4a (SE-0005, source lost). Measured from the original:
100 BPM, Dm -> Am -> F -> C with 2 bars per chord (8-bar cycle), kick on every beat,
bass and hi-hat on the offbeat eighths, a mid-register synth motif, energy concentrated
below 1 kHz. The production note describes "calm EDM with a memorable kick": a
four-on-the-floor kick, offbeat bass and a repeating synth motif.
"""
import json
from pathlib import Path

CHORDS = [  # (pad voicing, bass root)
    ([50, 57, 60, 65], 38),   # Dm
    ([45, 52, 57, 60], 33),   # Am
    ([41, 48, 57, 60], 29),   # F
    ([48, 55, 60, 64], 36),   # C
]
MOTIF = [(0.0, 69), (0.75, 72), (1.5, 74), (3.0, 72)]   # repeating 1-bar cell (beat, note)
events = []
for bar in range(16):
    chord, root = CHORDS[(bar // 2) % 4]
    b0 = bar * 4.0
    if bar % 2 == 0:
        events.append({"role": "pad", "beat": b0, "dur": 7.7, "notes": chord, "vel": 0.62})
    for beat in range(4):
        events.append({"role": "drum", "kind": "kick", "beat": b0 + beat, "dur": 0.2, "vel": 0.8})
        events.append({"role": "drum", "kind": "hat", "beat": b0 + beat + 0.5, "dur": 0.08, "vel": 0.34})
        events.append({"role": "bass", "beat": b0 + beat + 0.5, "dur": 0.4, "note": root, "vel": 0.7})
    # Motif plays in bars 1-2 of each 4-bar phrase; bars 9-16 lift the last note.
    if bar % 4 in (0, 1):
        for off, note in MOTIF:
            if bar >= 8 and off == 3.0:
                note += 2
            events.append({"role": "hook", "beat": b0 + off, "dur": 0.6, "note": note, "vel": 0.62})
score = {"bpm": 100, "bars": 16, "beats_per_bar": 4, "key": "D minor", "events": events}
Path(__file__).with_name("score.json").write_text(json.dumps(score, indent=1) + "\n")
print(f"{len(events)} events")

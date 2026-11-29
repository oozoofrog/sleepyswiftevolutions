#!/usr/bin/env python3
"""Writes score.json for evening-keys-2.

Remake of evening-keys.m4a (SE-0003, source lost). Measured from the original:
four chords, each held exactly 8 s (2 bars at 60 BPM): D(add9) -> Bm7 -> G(add6) -> A(sus4)
-> repeat every 32 s. No percussion. Slow note attacks. Almost no energy above 1 kHz.
The production note describes an original four-chord keyboard arrangement with slow
attacks and no added room effect. This remake keeps that harmony and pacing and adds
one sparse keyboard figure so the loop varies over 16 bars.
"""
import json
from pathlib import Path

CHORDS = [  # (pad voicing, bass root, keyboard figure notes)
    ([50, 57, 64, 66], 38, [66, 69, 64]),   # D add9: D A E F#
    ([47, 54, 57, 62], 35, [66, 62, 64]),   # Bm7: B F# A D
    ([43, 50, 59, 64], 31, [62, 59, 64]),   # G add6: G D B E
    ([45, 50, 55, 64], 33, [64, 62, 67]),   # A sus4(7): A D G E
]
events = []
for half in range(2):                       # 16 bars = two passes of the 8-bar cycle
    for i, (pad, root, figure) in enumerate(CHORDS):
        beat = (half * 4 + i) * 8.0         # 2 bars of 4 beats per chord
        events.append({"role": "pad", "beat": beat, "dur": 7.6, "notes": pad, "vel": 0.74})
        events.append({"role": "bass", "beat": beat, "dur": 7.4, "note": root, "vel": 0.5})
        # Slow keyboard figure: second pass answers the first one beat later.
        for k, note in enumerate(figure):
            events.append({"role": "arp", "beat": beat + 1.0 + half + k * 2.0,
                           "dur": 1.8, "note": note, "vel": 0.42 - 0.06 * k})
score = {"bpm": 60, "bars": 16, "beats_per_bar": 4, "key": "D major", "events": events}
Path(__file__).with_name("score.json").write_text(json.dumps(score, indent=1) + "\n")
print(f"{len(events)} events")

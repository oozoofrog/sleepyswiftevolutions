"""Zero-dependency Standard MIDI File (Type 1) writer from score.json."""
import struct

def _vlq(val):
    val = max(0, int(val))
    out = [val & 0x7F]
    val >>= 7
    while val > 0:
        out.append((val & 0x7F) | 0x80)
        val >>= 7
    return bytes(reversed(out))

def _track_chunk(events_bytes):
    return b"MTrk" + struct.pack(">I", len(events_bytes)) + events_bytes

def export_score_to_midi(score, out_path, ppq=480):
    bpm = score["bpm"]
    us_per_beat = int(round(60_000_000 / bpm))
    # Tempo track
    tempo_ev = _vlq(0) + b"\xFF\x51\x03" + struct.pack(">I", us_per_beat)[1:]
    tempo_ev += _vlq(0) + b"\xFF\x2F\x00"
    chunks = [_track_chunk(tempo_ev)]

    roles = [("pad", 0, 89), ("hook", 1, 11), ("bass", 2, 38), ("arp", 3, 4), ("drum", 9, 0)]
    drum_map = {"kick": 36, "snare": 37, "hat": 42}

    for role, ch, prog in roles:
        raw = []
        for ev in score["events"]:
            if ev["role"] != role:
                continue
            t_on = int(round(ev["beat"] * ppq))
            t_off = t_on + max(20, int(round(ev.get("dur", 0.25) * ppq)))
            vel = max(1, min(127, int(round(ev.get("vel", 0.75) * 100))))
            if role == "pad":
                notes = ev["notes"]
            elif role == "drum":
                notes = [drum_map.get(ev["kind"], 42)]
            else:
                notes = [ev["note"]]
            for n in notes:
                raw.append((t_on, 1, n, vel))
                raw.append((t_off, 0, n, 0))
        if not raw:
            continue
        raw.sort(key=lambda x: (x[0], x[1]))
        buf = bytearray()
        if ch != 9:
            buf += _vlq(0) + bytes([0xC0 | ch, prog])
        last_t = 0
        for t, is_on, n, v in raw:
            dt = t - last_t
            last_t = t
            status = (0x90 if is_on else 0x80) | ch
            buf += _vlq(dt) + bytes([status, n & 0x7F, v & 0x7F])
        buf += _vlq(0) + b"\xFF\x2F\x00"
        chunks.append(_track_chunk(bytes(buf)))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), ppq)
    with open(out_path, "wb") as f:
        f.write(header + b"".join(chunks))

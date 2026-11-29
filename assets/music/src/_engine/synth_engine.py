"""Deterministic Synth-Pop Loop Engine for Swift Evolution Series.
Renders sample-exact, zero-click circularly-wrapped stereo loops from score.json + patch.json.
"""
import json, math, wave
import numpy as np
from scipy import signal

SR = 44100

def midi_to_hz(note):
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))

def rbj_peaking_biquad(sr, f0, db_gain, Q):
    A = 10.0 ** (db_gain / 40.0)
    w0 = 2.0 * math.pi * f0 / sr
    alpha = math.sin(w0) / (2.0 * Q)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * math.cos(w0)
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * math.cos(w0)
    a2 = 1.0 - alpha / A
    return np.array([b0/a0, b1/a0, b2/a0]), np.array([1.0, a1/a0, a2/a0])

def circular_add(buf, start_idx, sig_stereo):
    """Wrap-around addition so reverb/release tails cross bar 16 -> bar 1 seamlessly."""
    N = buf.shape[0]
    L = sig_stereo.shape[0]
    idx = (np.arange(L) + start_idx) % N
    np.add.at(buf, idx, sig_stereo)

def adsr_env(n_on, n_rel, sr, atk, dec, sus, rel_curve=3.5):
    total = n_on + n_rel
    env = np.zeros(total, dtype=np.float64)
    na = max(1, int(atk * sr))
    nd = max(1, int(dec * sr))
    # Attack
    a_end = min(na, n_on)
    env[:a_end] = np.linspace(0.0, 1.0, a_end, endpoint=False)
    # Decay -> Sustain
    if n_on > na:
        d_end = min(na + nd, n_on)
        env[na:d_end] = np.linspace(1.0, sus, d_end - na, endpoint=False)
        if n_on > d_end:
            env[d_end:n_on] = sus
    level_at_off = env[n_on - 1] if n_on > 0 else 0.0
    if n_rel > 0:
        t_rel = np.linspace(0.0, 1.0, n_rel)
        env[n_on:] = level_at_off * np.exp(-rel_curve * t_rel) * (1.0 - t_rel)
    return env

def synth_pad_note(freq, dur_s, patch, sr=SR):
    rel_s = patch.get("pad_release", 0.85)
    n_on = int(dur_s * sr)
    n_rel = int(rel_s * sr)
    total = n_on + n_rel
    t = np.arange(total) / sr
    detune = patch.get("pad_detune_cents", 9.0)
    f_l = freq * (2.0 ** (-detune / 1200.0))
    f_r = freq * (2.0 ** (+detune / 1200.0))
    # Band-limited warm saw/triangle blend (harmonics 1..7 rolled off)
    sig_l = np.zeros(total)
    sig_r = np.zeros(total)
    max_h = patch.get("pad_harmonics", 6)
    for h in range(1, max_h + 1):
        if freq * h >= sr * 0.45:
            break
        amp = (1.0 / (h ** 1.45)) * (0.7 if h % 2 == 0 else 1.0)
        sig_l += amp * np.sin(2.0 * math.pi * f_l * h * t + 0.3 * h)
        sig_r += amp * np.sin(2.0 * math.pi * f_r * h * t + 1.1 * h)
    # Subtle Juno-style slow chorus LFO modulation
    lfo = 0.85 + 0.15 * np.sin(2.0 * math.pi * 0.65 * t)
    env = adsr_env(n_on, n_rel, sr, patch.get("pad_attack", 0.22), 0.4, 0.78, 3.0)
    cutoff = min(patch.get("pad_cutoff_hz", 1150.0), sr * 0.42)
    sos = signal.butter(2, cutoff / (sr / 2.0), btype="low", output="sos")
    out_l = signal.sosfilt(sos, sig_l * lfo * env)
    out_r = signal.sosfilt(sos, sig_r * lfo * env)
    return np.column_stack([out_l, out_r]) * patch.get("pad_gain", 0.20)

def synth_hook_note(freq, dur_s, vel, patch, sr=SR):
    """2-Op FM Bell / Electric Pluck designed to poke gently above/below 1-4kHz speech formants."""
    rel_s = patch.get("hook_release", 0.45)
    n_on = max(16, int(dur_s * sr))
    n_rel = int(rel_s * sr)
    total = n_on + n_rel
    t = np.arange(total) / sr
    ratio = patch.get("hook_fm_ratio", 2.0)
    mod_idx0 = patch.get("hook_fm_index", 1.35)
    mod_decay = patch.get("hook_mod_decay", 7.5)
    mod_env = mod_idx0 * np.exp(-mod_decay * t)
    mod = mod_env * np.sin(2.0 * math.pi * (freq * ratio) * t)
    body = np.sin(2.0 * math.pi * freq * t + mod)
    # Add subtle upper shimmer harmonic (above 4 kHz speech band when possible) or warm sub-octave
    air_ratio = patch.get("hook_shimmer_ratio", 4.0)
    air_gain = patch.get("hook_shimmer_gain", 0.14)
    if freq * air_ratio < sr * 0.44:
        shimmer = air_gain * np.exp(-9.0 * t) * np.sin(2.0 * math.pi * freq * air_ratio * t)
    else:
        shimmer = 0.0
    env = adsr_env(n_on, n_rel, sr, patch.get("hook_attack", 0.008), 0.22, patch.get("hook_sustain", 0.28), 4.0)
    mono = (body + shimmer) * env * vel * patch.get("hook_gain", 0.26)
    pan = patch.get("hook_pan", 0.08)
    return np.column_stack([mono * (1.0 - pan), mono * (1.0 + pan)])

def synth_bass_note(freq, dur_s, vel, patch, sr=SR):
    rel_s = 0.10
    n_on = max(16, int(dur_s * sr))
    n_rel = int(rel_s * sr)
    total = n_on + n_rel
    t = np.arange(total) / sr
    # Fundamental + soft 2nd & 3rd harmonic for small-speaker translation without midrange clutter
    raw = (np.sin(2.0 * math.pi * freq * t)
           + 0.42 * np.sin(4.0 * math.pi * freq * t)
           + 0.16 * np.exp(-8.0 * t) * np.sin(6.0 * math.pi * freq * t))
    env = adsr_env(n_on, n_rel, sr, 0.009, 0.14, patch.get("bass_sustain", 0.62), 5.0)
    sos = signal.butter(2, patch.get("bass_cutoff_hz", 340.0) / (sr / 2.0), btype="low", output="sos")
    mono = signal.sosfilt(sos, raw * env) * vel * patch.get("bass_gain", 0.30)
    return np.column_stack([mono, mono])

def synth_arp_note(freq, dur_s, vel, patch, sr=SR):
    n_on = max(16, int(dur_s * sr))
    n_rel = int(0.18 * sr)
    total = n_on + n_rel
    t = np.arange(total) / sr
    raw = np.sin(2.0 * math.pi * freq * t) + 0.35 * np.sin(4.0 * math.pi * freq * t + 0.4)
    env = adsr_env(n_on, n_rel, sr, 0.006, 0.09, 0.18, 5.0)
    sos = signal.butter(2, patch.get("arp_cutoff_hz", 920.0) / (sr / 2.0), btype="low", output="sos")
    mono = signal.sosfilt(sos, raw * env) * vel * patch.get("arp_gain", 0.14)
    return np.column_stack([mono * 0.85, mono * 1.15])

def synth_drum_hit(kind, vel, rng, patch, sr=SR):
    if kind == "kick":
        L = int(0.18 * sr)
        t = np.arange(L) / sr
        f_sweep = 48.0 + 75.0 * np.exp(-38.0 * t)
        phase = 2.0 * math.pi * np.cumsum(f_sweep) / sr
        mono = np.sin(phase) * np.exp(-16.0 * t) * (1.0 - t / 0.18) * vel * patch.get("kick_gain", 0.28)
        return np.column_stack([mono, mono])
    elif kind == "hat":
        L = int(0.055 * sr)
        t = np.arange(L) / sr
        noise = rng.standard_normal(L)
        sos = signal.butter(2, [5500.0 / (sr/2), 11500.0 / (sr/2)], btype="band", output="sos")
        mono = signal.sosfilt(sos, noise) * np.exp(-55.0 * t) * (1.0 - t / 0.055) * vel * patch.get("hat_gain", 0.065)
        return np.column_stack([mono * 1.1, mono * 0.9])
    else:  # soft rim / brushed snare
        L = int(0.09 * sr)
        t = np.arange(L) / sr
        noise = rng.standard_normal(L)
        sos = signal.butter(2, [450.0 / (sr/2), 1200.0 / (sr/2)], btype="band", output="sos")
        tone = 0.4 * np.sin(2.0 * math.pi * 360.0 * t) * np.exp(-45.0 * t)
        mono = (signal.sosfilt(sos, noise) * 0.5 + tone) * np.exp(-32.0 * t) * (1.0 - t / 0.09) * vel * patch.get("snare_gain", 0.09)
        return np.column_stack([mono * 0.92, mono * 1.08])

def circular_stereo_fx(stereo, bpm, patch, sr=SR):
    """Exact circular ping-pong delay + circular diffuse reverb + circular 1-4kHz speech carve."""
    N = stereo.shape[0]
    beat_samples = int(round((60.0 / bpm) * sr))
    # Dotted-8th ping-pong delay wrapped modulo N
    d_samp = max(1, int(round(0.75 * beat_samples)))
    wet_delay = patch.get("delay_wet", 0.18)
    fb = patch.get("delay_feedback", 0.28)
    delayed = np.zeros_like(stereo)
    cur = stereo.copy()
    for tap in range(1, 5):
        gain = wet_delay * (fb ** (tap - 1))
        shifted = np.roll(cur, tap * d_samp, axis=0)
        if tap % 2 == 1:
            shifted = shifted[:, ::-1]
        delayed += gain * shifted

    # Circular velvet-like early/late diffuse reverb via FFT circular convolution
    rev_wet = patch.get("reverb_wet", 0.20)
    rev_rt60 = patch.get("reverb_decay_s", 1.5)
    rng = np.random.default_rng(patch.get("seed", 42) + 999)
    ir_len = min(N, int(rev_rt60 * sr))
    t_ir = np.arange(ir_len) / sr
    env_ir = np.exp(-4.5 * t_ir / max(rev_rt60, 0.2)) * (1.0 - t_ir / (ir_len / sr))
    ir_l = np.zeros(N)
    ir_r = np.zeros(N)
    ir_l[:ir_len] = rng.standard_normal(ir_len) * env_ir
    ir_r[:ir_len] = rng.standard_normal(ir_len) * env_ir
    # Lowpass & highpass the reverb IR so reverb stays warm (250 Hz - 3200 Hz, gentle above 1.2k)
    sos_rev = signal.butter(2, [220.0 / (sr/2), 2600.0 / (sr/2)], btype="band", output="sos")
    ir_l = signal.sosfilt(sos_rev, ir_l)
    ir_r = signal.sosfilt(sos_rev, ir_r)
    ir_l /= max(np.sqrt(np.sum(ir_l**2)), 1e-9)
    ir_r /= max(np.sqrt(np.sum(ir_r**2)), 1e-9)

    mix = stereo + delayed
    rev_l = np.fft.irfft(np.fft.rfft(mix[:, 0]) * np.fft.rfft(ir_l), n=N)
    rev_r = np.fft.irfft(np.fft.rfft(mix[:, 1]) * np.fft.rfft(ir_r), n=N)
    out = mix + rev_wet * np.column_stack([rev_l, rev_r])

    # Circular (zero-seam) frequency-domain EQ carve for 1-4 kHz narration intelligibility
    freqs = np.fft.rfftfreq(N, d=1.0/sr)
    carve_db = patch.get("speech_carve_db", -5.8)
    carve_f0 = patch.get("speech_carve_hz", 2200.0)
    carve_bw_oct = patch.get("speech_carve_oct", 1.35)
    log_dist = np.log2(np.maximum(freqs, 1.0) / carve_f0)
    bell_shape = np.exp(-0.5 * (log_dist / (carve_bw_oct * 0.5)) ** 2)
    # Gentle sub-32Hz rumble trim + gentle >4.4kHz air shelf (+1.2 dB) so hooks stay clear at 0.17 gain
    hp_shape = 1.0 / np.sqrt(1.0 + (32.0 / np.maximum(freqs, 1.0)) ** 4)
    air_db = patch.get("air_shelf_db", 1.4)
    air_shape = 10.0 ** ((air_db * (1.0 / (1.0 + np.exp(-(freqs - 4600.0) / 500.0)))) / 20.0)
    eq_gain = (10.0 ** ((carve_db * bell_shape) / 20.0)) * hp_shape * air_shape
    eq_gain[0] = 0.0  # zero DC offset for click-free looping

    out_l = np.fft.irfft(np.fft.rfft(out[:, 0]) * eq_gain, n=N)
    out_r = np.fft.irfft(np.fft.rfft(out[:, 1]) * eq_gain, n=N)
    out = np.column_stack([out_l, out_r])
    return out

def render_score(score, patch, sr=SR):
    bpm = score["bpm"]
    bars = score["bars"]
    beats_per_bar = score.get("beats_per_bar", 4)
    total_beats = bars * beats_per_bar
    # Exact integer sample length for the bar-aligned loop
    N = int(round((total_beats * 60.0 / bpm) * sr))
    beat_sec = (N / sr) / total_beats

    buf = np.zeros((N, 2), dtype=np.float64)
    rng = np.random.default_rng(patch.get("seed", 42))
    # Optional sidechain pump: drums go to their own bus and duck the rest on each kick.
    # Tracks without "pump_db" keep the original single-bus path (byte-identical output).
    pump_db = float(patch.get("pump_db", 0.0))
    dbuf = np.zeros((N, 2), dtype=np.float64) if pump_db else buf
    kick_starts = []

    for ev in score["events"]:
        role = ev["role"]
        start_samp = int(round(ev["beat"] * beat_sec * sr)) % N
        dur_s = max(0.04, ev.get("dur", 0.5) * beat_sec)
        vel = ev.get("vel", 0.8)
        if role == "pad":
            for n in ev["notes"]:
                sig = synth_pad_note(midi_to_hz(n), dur_s, patch, sr)
                circular_add(buf, start_samp, sig * vel)
        elif role == "hook":
            sig = synth_hook_note(midi_to_hz(ev["note"]), dur_s, vel, patch, sr)
            circular_add(buf, start_samp, sig)
        elif role == "bass":
            sig = synth_bass_note(midi_to_hz(ev["note"]), dur_s, vel, patch, sr)
            circular_add(buf, start_samp, sig)
        elif role == "arp":
            sig = synth_arp_note(midi_to_hz(ev["note"]), dur_s, vel, patch, sr)
            circular_add(buf, start_samp, sig)
        elif role == "drum":
            sig = synth_drum_hit(ev["kind"], vel, rng, patch, sr)
            circular_add(dbuf, start_samp, sig)
            if ev["kind"] == "kick":
                kick_starts.append(start_samp)

    if pump_db:
        release = float(patch.get("pump_release_s", 0.22))
        L = int(release * sr)
        curve = 1.0 - (1.0 - 10.0 ** (-pump_db / 20.0)) * (1.0 - np.linspace(0.0, 1.0, L)) ** 2
        gain = np.ones(N)
        for k in kick_starts:
            idx = (k + np.arange(L)) % N
            gain[idx] = np.minimum(gain[idx], curve)
        buf = buf * gain[:, None] + dbuf

    stereo = circular_stereo_fx(buf, bpm, patch, sr)
    # Normalize peak safely to target RMS/LUFS
    target_rms_db = patch.get("target_rms_dbfs", -18.5)
    cur_rms = math.sqrt(float(np.mean(stereo ** 2)) + 1e-12)
    gain = (10.0 ** (target_rms_db / 20.0)) / cur_rms
    stereo *= gain
    # Soft transparent ceiling at -1.5 dBFS just in case
    peak = float(np.max(np.abs(stereo)))
    ceil = 10.0 ** (-2.2 / 20.0)
    if peak > ceil:
        stereo = np.tanh(stereo / ceil) * ceil
    return stereo

def save_wav16(path, stereo, sr=SR):
    pcm = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

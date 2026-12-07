"""Sound effects for an episode, made in code (no downloads, no licences) and placed from what happens in each scene.

build(reel, series, timings, total) -> float32 mono array at 24 kHz, already levelled and ducked under the voice.
Usage (preview): python scripts/sfx.py reels/<dir>   -> reels/<dir>/sfx.wav (needs timings.json; voice.wav for ducking)

Automatic cues (from the scene data):
  rain fx            -> rain bed (muffled "rain on the roof" inside the bus / indoors) + distant thunder now and then
  flash fx           -> lightning crack + thunder roll, synced to the on-screen flashes
  bus_inside set     -> diesel engine rumble from inside the bus
  vehicle            -> bus engine that gets louder as the bus nears the centre; `stop` -> air-brake hiss; door open -> door hiss
  vehicle blackout   -> electrical clunk when the lights die and come back
  indoor mood        -> room tone (fan + tube-light hum)
  night outdoors     -> crickets (when it isn't raining)
  police fx          -> distant siren
  crowd              -> footsteps of each person stepping out + low murmur
  enter / exit       -> footsteps
  torch prop         -> switch click
  count badges       -> a soft tick per badge
  insert ticket/cctv/latch/door -> paper rustle / monitor beeps + hum / metal scrape / rain on the door
  transition cut     -> low hit;  transition black -> heartbeat + deep boom (the final reveal);  shake fx -> rumble
Extra cues per scene: "sfx": ["thunder", {"name": "heartbeat", "at": 0.5}]  (at = seconds, or fraction of the scene if < 1
when "frac": true). Names: see CUES below.
"""
import json, sys, wave
from pathlib import Path

import numpy as np

SR = 24000
rng = np.random.default_rng(7)


# ---------------- helpers ----------------
def t_(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec, color="white"):
    n = rng.standard_normal(int(sec * SR))
    if color == "white":
        return n
    f = np.fft.rfft(n); fr = np.fft.rfftfreq(len(n), 1 / SR); fr[0] = fr[1] if len(fr) > 1 else 1
    f /= np.sqrt(fr) if color == "pink" else fr
    out = np.fft.irfft(f, len(n))
    return out / (np.abs(out).max() + 1e-9)


def band(x, lo=None, hi=None):
    """Brick-ish FFT band-pass with soft edges."""
    if len(x) < 4:
        return x
    f = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(fr)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(fr, 1e-3)) ** 4)
    if hi:
        g *= 1 / (1 + (fr / hi) ** 4)
    return np.fft.irfft(f * g, len(x))


def env(n, a=0.01, d=None, sustain=1.0):
    """Attack then exponential decay (d = time constant in s) over n samples."""
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if d:
        e *= np.exp(-np.maximum(0, t - a) / d)
    return e * sustain


def fade(x, fi=0.3, fo=0.3):
    n = len(x); a = min(n // 2, int(fi * SR)); b = min(n // 2, int(fo * SR))
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)
    return x


def norm(x, peak=1.0):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def loop_to(x, sec):
    n = int(sec * SR)
    if len(x) >= n:
        return x[:n].copy()
    reps = n // len(x) + 1
    return np.tile(x, reps)[:n].copy()


# ---------------- sound makers ----------------
def rain(sec):
    base = band(noise(sec), 500, 7000) * 0.5 + band(noise(sec, "pink"), 150, 1500) * 0.8
    base = norm(base, 0.5)
    drops = np.zeros_like(base); n = int(sec * 55)
    for _ in range(n):
        i = rng.integers(0, max(1, len(base) - 600)); L = rng.integers(120, 500)
        d = band(rng.standard_normal(L), 1500 + rng.random() * 3000, 9000) * env(L, 0.0005, 0.004)
        drops[i:i + L] += d * (0.2 + rng.random() * 0.5)
    return norm(base + norm(drops, 0.35), 0.8)


def thunder(sec=4.0, crack=True):
    n = int(sec * SR); t = np.arange(n) / SR
    rumble = band(noise(sec, "brown"), 25, 180)
    mod = np.interp(t, np.linspace(0, sec, 14), 0.4 + rng.random(14))
    rumble = norm(rumble * mod * np.exp(-t / (sec / 3)) * np.minimum(1, t / 0.12), 1.0)
    if crack:
        c = band(noise(0.35), 900, 6000) * env(int(0.35 * SR), 0.002, 0.06)
        rumble[:len(c)] += norm(c, 0.9)
    return norm(rumble, 1.0)


def engine(sec, f0=38.0, load=0.6):
    t = t_(sec)
    wob = 1 + 0.03 * np.sin(2 * np.pi * 0.7 * t) + 0.01 * band(noise(sec), None, 3)
    ph = 2 * np.pi * np.cumsum(f0 * wob) / SR
    x = sum((0.9 / k) * np.sin(k * ph + rng.random() * 6) for k in range(1, 9))
    pulses = (np.sin(ph * 2) > 0.85).astype(float)                  # diesel knock
    x = x + 0.6 * band(pulses, 60, 900) * load
    road = band(noise(sec, "brown"), 30, 400) * 0.6
    return norm(band(x, 25, 1400) + road, 0.9)


def hiss(sec=0.9, lo=2500):
    x = band(noise(sec), lo, 10000)
    return norm(x * env(len(x), 0.02, sec / 3), 0.9)


def clunk(f=85, sec=0.25):
    t = t_(sec)
    x = np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t / 0.05) + band(noise(sec), 200, 2000) * np.exp(-t / 0.015) * 0.5
    return norm(x, 0.9)


def door():
    h = hiss(0.7, 1800); c = clunk(70, 0.3); out = np.zeros(int(1.0 * SR))
    out[:len(h)] += h * 0.8; out[int(0.6 * SR):int(0.6 * SR) + len(c)] += c
    return norm(out, 0.9)


def step(wet=True):
    L = int(0.16 * SR); t = np.arange(L) / SR
    x = np.sin(2 * np.pi * (70 + rng.random() * 40) * t) * np.exp(-t / 0.03)
    x += band(rng.standard_normal(L), 300, 3000) * np.exp(-t / 0.02) * 0.6
    if wet:
        x += band(rng.standard_normal(L), 2000, 8000) * np.exp(-np.maximum(0, t - 0.01) / 0.03) * 0.35
    return norm(x, 0.8)


def steps(sec, every=0.42, wet=True):
    out = np.zeros(int(sec * SR) + SR // 4); k = 0
    while k * every < sec:
        s = step(wet); i = int((k * every + rng.random() * 0.04) * SR); out[i:i + len(s)] += s * (0.7 + 0.3 * rng.random()); k += 1
    return out[:int(sec * SR)]


VOWELS = [(730, 1090, 2440), (270, 2290, 3010), (300, 870, 2240), (530, 1840, 2480), (570, 840, 2410), (440, 1020, 2240)]


def babble_voice(sec):
    t = t_(sec); f0 = 100 + rng.random() * 120
    pitch = f0 * (1 + 0.08 * np.sin(2 * np.pi * (0.5 + rng.random()) * t + rng.random() * 6))
    ph = np.cumsum(pitch) / SR
    src = 2 * (ph % 1) - 1                                              # sawtooth glottal source
    out = np.zeros_like(src); seg = int(0.14 * SR)
    for i in range(0, len(src), seg):
        F = VOWELS[rng.integers(len(VOWELS))]; s = src[i:i + seg]
        out[i:i + seg] = sum(band(s, f * 0.85, f * 1.15) * g for f, g in zip(F, (1, 0.5, 0.25)))
    syl = np.interp(t, np.arange(0, sec + 0.3, 0.22), (rng.random(int(sec / 0.22) + 3)[:len(np.arange(0, sec + 0.3, 0.22))] > 0.35).astype(float))
    return out * band(syl, None, 12)


def crowd(sec, n=8):
    x = sum(babble_voice(sec) for _ in range(n))
    return norm(band(x, 150, 3000) + band(noise(sec, "pink"), 200, 2000) * 0.08, 0.8)


def crickets(sec):
    t = t_(sec); out = np.zeros_like(t)
    for k in range(3):
        car = np.sin(2 * np.pi * (4300 + 400 * k) * t)
        am = (np.sin(2 * np.pi * 28 * t) > 0.3).astype(float) * ((np.sin(2 * np.pi * (0.9 + k * 0.23) * t + k) > 0.2).astype(float))
        out += car * band(am, None, 200) * (0.5 + 0.2 * k)
    return norm(out, 0.6)


def room_tone(sec):
    t = t_(sec)
    hum = 0.25 * np.sin(2 * np.pi * 50 * t) + 0.12 * np.sin(2 * np.pi * 100 * t) + 0.05 * np.sin(2 * np.pi * 150 * t)
    fan = band(noise(sec, "pink"), 120, 1500) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.2 * t))
    return norm(hum + fan * 0.7, 0.6)


def beep(n=2):
    one = np.sin(2 * np.pi * 1250 * t_(0.09)) * np.hanning(int(0.09 * SR)); gap = np.zeros(int(0.08 * SR))
    return norm(np.concatenate([np.concatenate([one, gap]) for _ in range(n)]), 0.6)


def monitor_hum(sec):
    t = t_(sec)
    return norm(0.4 * np.sin(2 * np.pi * 60 * t) + 0.2 * np.sign(np.sin(2 * np.pi * 120 * t)) * 0.3 + 0.05 * np.sin(2 * np.pi * 15600 * t / 2), 0.5)


def click():
    L = int(0.05 * SR); x = band(rng.standard_normal(L), 1500, 8000) * env(L, 0.0005, 0.004)
    x[int(0.025 * SR):] += band(rng.standard_normal(L - int(0.025 * SR)), 1200, 6000) * env(L - int(0.025 * SR), 0.0005, 0.003) * 0.7
    return norm(x, 0.8)


def paper(sec=0.7):
    x = band(noise(sec), 1500, 9000); t = t_(sec)
    am = (rng.random(len(t)) > 0.985).astype(float); am = band(am, None, 60)
    return norm(x * np.abs(am) * np.minimum(1, t / 0.05) * np.exp(-t / 0.5), 0.6)


def heartbeat(beats=3, bpm=70):
    per = 60 / bpm; out = np.zeros(int(per * beats * SR) + SR)
    def thump(f, g):
        t = t_(0.18); return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.045) * g
    for b in range(beats):
        i = int(b * per * SR); a = thump(55, 1.0); c = thump(48, 0.7)
        out[i:i + len(a)] += a; j = i + int(0.28 * SR); out[j:j + len(c)] += c
    return norm(out, 0.9)


def boom(sec=2.2):
    t = t_(sec); f = 62 * np.exp(-t / 1.2) + 28
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.8) + band(noise(sec, "brown"), 20, 120) * np.exp(-t / 0.5) * 0.5
    return norm(x * np.minimum(1, t / 0.01), 1.0)


def hit():
    return boom(0.9)


def tick():
    L = int(0.06 * SR); t = np.arange(L) / SR
    return norm(np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.008) + band(rng.standard_normal(L), 2000, 6000) * np.exp(-t / 0.004) * 0.4, 0.5)


def siren(sec):
    t = t_(sec); f = np.where((t % 1.4) < 0.7, 760, 960)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    return norm(band(x, 300, 3000), 0.5)


def scrape(sec=0.8):
    t = t_(sec); x = band(noise(sec), 1800, 5000)
    res = sum(np.sin(2 * np.pi * f * t) for f in (2200, 3100, 4300)) * (band(rng.standard_normal(len(t)), None, 30) > 0.2)
    return norm((x + res * 0.3) * np.sin(np.pi * np.minimum(1, t / sec)), 0.6)


def buzz_off():
    t = t_(0.3); x = np.sign(np.sin(2 * np.pi * 100 * t)) * np.exp(-t / 0.08) * 0.5
    return norm(x + clunk(120, 0.3) * 0.6, 0.7)


CUES = {"thunder": lambda: thunder(4.5), "thunder_far": lambda: thunder(5, crack=False), "door": door, "brake": lambda: hiss(1.1, 2500),
        "hiss": hiss, "clunk": clunk, "click": click, "paper": paper, "heartbeat": heartbeat, "boom": boom, "hit": hit, "tick": tick,
        "beep": beep, "scrape": scrape, "buzz": buzz_off, "step": step, "steps": lambda: steps(2.0)}


# ---------------- placement ----------------
def build(reel, series, timings, total, voice=None):
    out = np.zeros(int(total * SR) + SR)
    locs = series.get("locations", {})

    def put(x, at, gain):
        i = max(0, int(at * SR)); x = x[:max(0, len(out) - i)]
        out[i:i + len(x)] += x * gain

    for sc, tm in zip(reel["scenes"], timings):
        s0, s1 = tm["start"], tm["end"]; d = max(0.3, s1 - s0)
        L = locs.get(sc.get("loc"), {}); fx = set(sc.get("fx", L.get("fx", [])))
        mood = sc.get("mood", L.get("mood", "night")); setn = L.get("set"); inside = setn == "bus_inside"
        ins = sc.get("insert") or {}; indoor = inside or mood == "indoor" or ins
        bed = lambda x, g, lo=None, hi=None: put(fade(band(x, lo, hi) if (lo or hi) else x, 0.25, 0.25), s0, g)
        # ambience
        if "rain" in fx or (ins.get("type") == "door"):
            bed(rain(d), 0.10 if not indoor else 0.07, None, 2500 if indoor else None)
            if not indoor and d > 4 and rng.random() < 0.5:
                put(thunder(4, crack=False), s0 + d * 0.3, 0.12)
        if inside:
            bed(engine(d, 36, 0.5), 0.13, None, 700)
        elif mood == "indoor" and not ins:
            bed(room_tone(d), 0.05)
        elif mood in ("night", "dusk", "dark") and "rain" not in fx and not ins:
            bed(crickets(d), 0.025)
        if "police" in fx:
            bed(siren(d), 0.05, None, 2000)
        if "flash" in fx:
            put(thunder(4.5), s0 + 0.5, 0.42)
        if "shake" in fx:
            put(boom(1.6), s0 + 0.05, 0.25)
        # vehicle
        v = sc.get("vehicle")
        if v:
            n = int(d * SR); tt = np.arange(n) / SR; q = np.clip(tt / max(1, d), 0, 1)
            p = 1 - (1 - q) ** 2 if v.get("stop") else q
            x = v.get("from", 0) + (v.get("to", 0) - v.get("from", 0)) * p
            moving = v.get("from") != v.get("to")
            e = engine(d, 42 if moving else 33, 0.8 if moving else 0.4)
            near = 0.25 + 0.75 * np.exp(-np.abs(x - 540) / 650)
            if v.get("stop"):
                near *= np.clip(1.15 - q * 0.5, 0.5, 1)
            put(fade(e * near, 0.2, 0.4), s0, 0.32)
            if v.get("stop"):
                put(hiss(1.1, 2500), s0 + d * 0.62, 0.22)
            if v.get("door") == "open" and v.get("stop"):
                put(door(), s0 + d * 0.72, 0.25)
            if v.get("blackout"):
                put(buzz_off(), s0 + d * 0.4, 0.3); put(clunk(140, 0.2), s0 + d * 0.72, 0.25)
        # people
        cr = sc.get("crowd")
        if cr:
            for k in range(cr.get("n", 6)):
                put(steps(1.3, 0.38), s0 + cr.get("delay", 0.3) + k * cr.get("gap", 0.4), 0.10)
            bed(crowd(d, min(10, cr.get("n", 6))), 0.05)
        for c in sc.get("chars", []):
            if c.get("enter"):
                put(steps(1.7, 0.4, "rain" in fx), s0, 0.14)
            if c.get("exit"):
                put(steps(1.9, 0.4, "rain" in fx), s0 + max(0.6, d - 1.9), 0.14)
            if c.get("prop") == "torch":
                put(click(), s0 + 0.15, 0.3)
        # counting
        seats = sc.get("seats") or {}
        if sc.get("count") or seats.get("count"):
            nb = len(seats.get("filled", [])) + len(seats.get("cast", {})) if seats.get("count") else (cr or {}).get("n", 0)
            a0, a1 = (0.45, 0.82) if cr else (0.12, 0.8)
            for k in range(nb):
                put(tick(), s0 + d * (a0 + (a1 - a0) * (k / (nb - 1) if nb > 1 else 0)), 0.22)
        # inserts
        t_ins = ins.get("type")
        if t_ins == "ticket":
            put(paper(), s0 + 0.05, 0.3)
            for k in range(len(ins.get("rows", []))):
                nr = len(ins.get("rows", [])); put(scrape(0.5) * 0.5, s0 + d * (0.3 + 0.45 * (k / (nr - 1) if nr > 1 else 0)), 0.12)
        elif t_ins == "cctv":
            put(beep(2), s0 + 0.15, 0.18); bed(monitor_hum(d), 0.03)
            nh = (ins.get("heads", 9)) + len(ins.get("extra", []))
            for k in range(nh):
                put(tick(), s0 + d * (0.3 + 0.45 * (k / (nh - 1) if nh > 1 else 0)), 0.2)
            if ins.get("extra"):
                put(hit(), s0 + d * 0.75, 0.35)
        elif t_ins == "latch":
            put(scrape(0.9), s0 + d * 0.3, 0.25)
        # transitions
        tr = sc.get("transition")
        if tr == "cut":
            put(hit(), s0, 0.25)
        elif tr == "black":
            put(boom(2.4), s0 + 0.1, 0.45); put(heartbeat(max(2, int(d / 0.9)), 66), s0 + 0.4, 0.4)
        # explicit cues
        for cue in sc.get("sfx", []):
            name, at, g = (cue, 0.0, 0.35) if isinstance(cue, str) else (cue.get("name"), cue.get("at", 0.0), cue.get("gain", 0.35))
            if name in CUES:
                if isinstance(cue, dict) and cue.get("frac"):
                    at = at * d
                put(CUES[name](), s0 + at, g)

    out = out[:int(total * SR)]
    if voice is not None and len(voice):
        v = np.abs(voice[:len(out)]); v = np.pad(v, (0, len(out) - len(v)))
        k = int(0.15 * SR); sm = np.convolve(v, np.ones(k) / k, "same"); sm /= (np.percentile(sm, 98) + 1e-9)
        out *= 1 - 0.45 * np.clip(sm, 0, 1)                       # duck the effects under the voice
    peak = np.abs(out).max()
    return out * (0.7 / peak) if peak > 0.7 else out


def read_wav(path):
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getframerate() != SR:
            x = np.interp(np.arange(0, len(x), w.getframerate() / SR), np.arange(len(x)), x)
    return x


def write_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def make(reel_dir):
    reel_dir = Path(reel_dir); root = reel_dir.parent.parent
    reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    series = json.loads((root / "series" / reel["series"] / "series.json").read_text(encoding="utf-8"))
    tim = json.loads((reel_dir / "timings.json").read_text())
    voice = read_wav(reel_dir / "voice.wav") if (reel_dir / "voice.wav").exists() else None
    x = build(reel, series, tim["scenes"], tim["total"], voice)
    write_wav(reel_dir / "sfx.wav", x)
    return reel_dir / "sfx.wav"


if __name__ == "__main__":
    print(make(sys.argv[1]))

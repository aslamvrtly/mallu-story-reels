"""Voiceover: Gemini TTS -> voice.wav + timings.json (start/end of each scene).

Usage: python scripts/tts.py reels/<dir> [--dry]
--dry makes a silent track sized to the text (for local tests, no API call).
"""
import array, base64, json, math, os, re, subprocess, sys, time, wave
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
LEAD, TAIL = 0.4, 0.6          # seconds of silence before the voice / after it
END_CARD = 2.6                 # branded end card after the voice
RATE = 24000                   # Gemini TTS returns 24 kHz, 16-bit mono PCM


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def build_prompt(reel, style):
    """A director's script: the whole story, an acting note for every line, then the clean transcript.
    Gemini TTS follows natural-language direction, so each line gets its own emotion, pace and volume."""
    scenes = reel["scenes"]
    notes = []
    for s in scenes:
        d = (s.get("delivery") or "").strip()
        if d:
            first = " ".join(s["voiceover"].split()[:3])
            notes.append(f'- The line that starts "{first}": {d}')
    return (
        "# AUDIO PROFILE\n"
        "A top Malayalam radio-drama storyteller (like a late-night Kerala FM story show). He does not read; he TELLS the story "
        "to one listener, living every moment: his voice rises and falls, he slows down and drops to a near-whisper for suspense, "
        "speeds up and gets tense when things happen fast, and gives each character a slightly different voice "
        "(as the notes say). Never flat, never one tone, "
        "never robotic, never shouting.\n\n"
        f"# THE SCENE\nEpisode {reel.get('episode', '')} of a Malayalam story series. {reel.get('summary_en', '')}\n\n"
        "# DIRECTOR'S NOTES\n"
        f"Overall: {style}.\n"
        "Natural spoken Kerala Malayalam pronunciation. Strong modulation in every line: vary pitch, pace and loudness with the emotion. "
        "Stress the key word of each sentence. '…' means a dramatic pause (about one second) with the next words landing harder. "
        "Numbers counted slowly, one by one, building tension. Leave a clear pause of about one second between lines, "
        "and never pause longer than that inside a line except at '…'.\n"
        + "\n".join(notes) +
        "\n\n# TRANSCRIPT (read only these lines, in Malayalam, nothing else)\n"
        + "\n".join(s["voiceover"].strip() for s in scenes)
    )


def gemini_tts(prompt, voice, model, key, fallback=None, min_len=0):
    """Gemini sometimes answers with no audio (finishReason OTHER) or drops lines: retry, and use the plainer
    fallback prompt for the last attempts."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    for attempt in range(8):
        text = prompt if (attempt < 5 or not fallback) else fallback
        body = {
            "contents": [{"parts": [{"text": text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
            },
        }
        r = requests.post(url, params={"key": key}, json=body, timeout=300)
        if r.status_code in (429, 500, 503):
            wait = 20 * (attempt + 1)
            print(f"Gemini TTS {r.status_code}, retrying in {wait}s", flush=True); time.sleep(wait); continue
        r.raise_for_status()
        cand = (r.json().get("candidates") or [{}])[0]
        try:
            pcm = base64.b64decode(cand["content"]["parts"][0]["inlineData"]["data"])
        except (KeyError, IndexError, TypeError):
            print(f"Gemini TTS gave no audio (finishReason={cand.get('finishReason')}), retrying", flush=True)
            time.sleep(5); continue
        secs = len(pcm) / 2 / RATE
        if secs < min_len:
            print(f"Gemini TTS audio only {secs:.1f}s (expected at least {min_len:.0f}s: lines skipped?), retrying", flush=True)
            continue
        print(f"Gemini TTS ok on attempt {attempt + 1} ({'director prompt' if text is prompt else 'plain prompt'}), {secs:.1f}s", flush=True)
        return pcm
    raise RuntimeError("Gemini TTS failed after retries")


TAG_RE = re.compile(r"<[a-z][a-z -]*>")


def _find_audio(obj):
    """Return the longest base64 'data' string anywhere in an API response."""
    best = ""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "data" and isinstance(v, str) and len(v) > len(best):
                best = v
            else:
                c = _find_audio(v); best = c if len(c) > len(best) else best
    elif isinstance(obj, list):
        for v in obj:
            c = _find_audio(v); best = c if len(c) > len(best) else best
    return best


def _to_pcm(raw):
    if raw[:4] == b"RIFF":
        import io
        with wave.open(io.BytesIO(raw)) as w:
            if w.getframerate() != RATE or w.getsampwidth() != 2 or w.getnchannels() != 1:
                raise RuntimeError(f"unexpected wav format {w.getframerate()} Hz")
            return w.readframes(w.getnframes())
    return raw


CACHE = Path(os.environ.get("TTS_CACHE", str(ROOT / ".tts-cache")))


def cached(kind, *parts):
    import hashlib
    return CACHE / (kind + "-" + hashlib.sha1("\x1f".join(parts).encode()).hexdigest()[:20] + ".pcm")


def tts_line(text, style, voice, model, key):
    """One line with its own style, via the Interactions API (Gemini 3.8 TTS: per-line style + inline <tags>).
    Finished lines are cached, so a run that hits the free quota half-way keeps them for the next run."""
    cf = cached("l", model, voice, style, text)
    if cf.exists():
        return cf.read_bytes()
    pcm = _tts_line(text, style, voice, model, key)
    CACHE.mkdir(parents=True, exist_ok=True); cf.write_bytes(pcm)
    return pcm


def _tts_line(text, style, voice, model, key):
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    body = {"model": model,
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                       "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": RATE},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    last = ""
    for attempt in range(7):
        if attempt >= 2:                       # in case the format options are refused: plain WAV default
            body["response_format"] = {"type": "audio"}
        r = requests.post(url, headers={"x-goog-api-key": key}, json=body, timeout=300)
        if r.status_code in (429, 500, 503):
            if r.status_code == 429 and attempt >= 5:
                raise RuntimeError("TTS quota exhausted (429)")
            wait = 15 * (attempt + 1); print(f"TTS {r.status_code}, retrying in {wait}s", flush=True); time.sleep(wait); continue
        if r.status_code != 200:
            last = f"{r.status_code} {r.text[:400]}"; print("TTS error", last, flush=True); time.sleep(3); continue
        data = _find_audio(r.json())
        if not data:
            last = f"no audio in response: {r.text[:300]}"; print(last, flush=True); time.sleep(3); continue
        pcm = _to_pcm(base64.b64decode(data))
        if len(pcm) / 2 / RATE < 0.4:
            last = "audio too short"; continue
        return pcm
    raise RuntimeError(f"TTS failed for a line: {last}")


DEFAULT_FX = ("highpass=f=70,{pitch}equalizer=f=170:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.2:g=1.8,"
              "equalizer=f=8000:t=q:w=1:g=-2,acompressor=threshold=-20dB:ratio=3:attack=8:release=160:makeup=2,"
              "aecho=0.85:0.55:30|55:0.10|0.06,loudnorm=I=-15:TP=-1.5:LRA=9")


def polish(pcm, vcfg):
    """Studio finish on the voice: deeper pitch, warmth, presence, compression, a little room, even loudness."""
    semis = float(vcfg.get("pitch_semitones", -1.0))
    chain = vcfg.get("fx") or DEFAULT_FX
    tries = [chain.replace("{pitch}", f"rubberband=pitch={2 ** (semis / 12):.4f}:formant=preserved," if semis else ""),
             chain.replace("{pitch}", f"asetrate={int(RATE * 2 ** (semis / 12))},aresample={RATE},atempo={1 / 2 ** (semis / 12):.4f}," if semis else ""),
             chain.replace("{pitch}", "")]
    for af in tries:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1",
                            "-i", "pipe:0", "-af", af, "-f", "s16le", "-ar", str(RATE), "-ac", "1", "pipe:1"],
                           input=pcm, capture_output=True)
        if p.returncode == 0 and len(p.stdout) > len(pcm) * 0.8:
            return p.stdout
        print("voice fx chain failed, trying a simpler one:", p.stderr[:200].decode(errors="ignore"), flush=True)
    return pcm


def per_line_voice_25(reel, vcfg, key):
    """Fallback: the older model, still one line at a time with its own direction (separate free quota)."""
    model = vcfg.get("fallback_model", "gemini-2.5-flash-preview-tts"); voice = vcfg.get("fallback_name", vcfg["name"])
    out = []
    for i, s in enumerate(reel["scenes"]):
        text = TAG_RE.sub("", s["voiceover"]).strip()
        prompt = (f"{vcfg.get('line_style', 'Malayalam storyteller')}. Say this Malayalam line, {s.get('delivery', 'expressively')}:\n{text}")
        cf = cached("o", model, voice, prompt)
        if cf.exists():
            pcm = cf.read_bytes()
        else:
            if i:
                time.sleep(float(vcfg.get("line_spacing", 7)))
            pcm = gemini_tts(prompt, voice, model, key, min_len=len(text) * 0.04)
            CACHE.mkdir(parents=True, exist_ok=True); cf.write_bytes(pcm)
        print(f"line {i} (fallback model): {len(pcm) / 2 / RATE:.1f}s", flush=True)
        out.append(pcm)
    return out


def per_line_voice(reel, vcfg, key):
    """Each scene's line voiced on its own with its own style: exact scene timing + real modulation."""
    model = os.environ.get("GEMINI_TTS_MODEL") or vcfg.get("model", "gemini-3.8-flash-tts")
    base = (vcfg.get("line_style") or "").strip()
    out = []
    for i, s in enumerate(reel["scenes"]):
        style = "; ".join(x for x in (base, s.get("delivery", "").strip()) if x)
        if i:
            time.sleep(float(vcfg.get("line_spacing", 7)))   # stay under the free per-minute limit
        pcm = tts_line(s["voiceover"].strip(), style, vcfg["name"], model, key)
        print(f"line {i}: {len(pcm) / 2 / RATE:.1f}s", flush=True)
        out.append(pcm)
    return out


AMP_FPS = 30


def envelope(pcm):
    """Loudness per video frame, 0..1, for the mascot's lip-sync."""
    a = array.array("h"); a.frombytes(pcm)
    step = RATE // AMP_FPS; vals = []
    for i in range(0, len(a), step):
        chunk = a[i:i + step]
        vals.append(math.sqrt(sum(x * x for x in chunk[::4]) / max(1, len(chunk[::4]))))
    peak = sorted(vals)[int(len(vals) * 0.97)] or 1
    return [round(min(1.0, v / peak), 2) for v in vals]


def fake_envelope(total, timings):
    """Dry runs have no voice: imitate syllables so the mascot still talks."""
    out = []
    for i in range(int(total * AMP_FPS) + 1):
        t = i / AMP_FPS
        talking = any(s["start"] + 0.2 < t < s["end"] - 0.3 for s in timings)
        out.append(round(abs(math.sin(t * 11)) * (0.5 + 0.5 * abs(math.sin(t * 2.3))), 2) if talking else 0)
    return out


def silence_boundaries(wav_path):
    """Return list of (silence_start, silence_end) found by ffmpeg."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af",
                          "silencedetect=noise=-35dB:d=0.22", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    return list(zip(starts, ends))


def align_cuts(sil, expect):
    """Pick one pause per expected cut, in order, minimising distance to the expected time and preferring long pauses."""
    m, k = len(sil), len(expect)
    if m < k:
        return None
    mid = [(a + b) / 2 for a, b in sil]; dur = [b - a for a, b in sil]
    INF = float("inf")
    cost = [[INF] * m for _ in range(k)]; back = [[-1] * m for _ in range(k)]
    for i in range(k):
        best, arg = INF, -1
        for j in range(m):
            if i > 0 and j > 0 and cost[i - 1][j - 1] < best:
                best, arg = cost[i - 1][j - 1], j - 1
            here = abs(mid[j] - expect[i]) - 2.0 * min(dur[j], 1.5)
            prev = 0 if i == 0 else best
            if prev < INF and j >= i:
                cost[i][j] = prev + here; back[i][j] = arg
    j = min(range(m), key=lambda x: cost[k - 1][x])
    if cost[k - 1][j] == INF:
        return None
    out = []
    for i in range(k - 1, -1, -1):
        out.append(mid[j]); j = back[i][j]
    return out[::-1]


def pace_settings(cfg, reel):
    """Pacing: config.json voice.pace, overridden per episode by reel.json "pace".
    trim: cut the silence Gemini leaves before/after each line; max_pause: shorten any pause inside a line to this
    many seconds (last_max_pause for the cliffhanger line); tempo: speed-up without changing pitch; gap: pause between lines."""
    p = dict(cfg["voice"].get("pace") or {}); p.update(reel.get("pace") or {})
    return p


def tighten(pcm, tempo=1.0, max_pause=None, trim=True):
    """Remove dead air from one voiced line and optionally speed it up (pitch kept)."""
    f = []
    if max_pause:
        mp = float(max_pause)
        f.append(f"silenceremove=stop_periods=-1:stop_duration={mp:.2f}:stop_threshold=-42dB:stop_silence={mp:.2f}")
    if trim:
        edge = "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06"
        f += [edge, "areverse", edge, "areverse"]
    if tempo and abs(float(tempo) - 1) > 0.005:
        f.append(f"atempo={float(tempo):.3f}")
    if not f:
        return pcm
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1",
                        "-i", "pipe:0", "-af", ",".join(f), "-f", "s16le", "-ar", str(RATE), "-ac", "1", "pipe:1"],
                       input=pcm, capture_output=True)
    if p.returncode != 0 or len(p.stdout) < len(pcm) * 0.3:
        print("pace filter failed, keeping the line as it is:", p.stderr[:200].decode(errors="ignore"), flush=True)
        return pcm
    return p.stdout


def per_line_main(reel_dir, cfg, reel, parts):
    """Join the lines with short breaths of silence; every scene starts exactly when its line starts."""
    pace = pace_settings(cfg, reel)
    if pace:
        before = sum(len(p) for p in parts) / 2 / RATE; n = len(parts)
        parts = [tighten(p, pace.get("tempo", 1.0),
                         pace.get("last_max_pause", pace.get("max_pause")) if i == n - 1 else pace.get("max_pause"),
                         pace.get("trim", True)) for i, p in enumerate(parts)]
        print(f"pace {pace}: lines {before:.1f}s -> {sum(len(p) for p in parts) / 2 / RATE:.1f}s", flush=True)
    gap = float(pace.get("gap", cfg["voice"].get("gap", 0.35)))
    pad = lambda x: b"\x00\x00" * int(x * RATE)
    joined = b"".join(p + pad(float(s.get("gap_after", gap))) for p, s in zip(parts, reel["scenes"]))
    joined = joined[:len(joined) - int(gap * RATE) * 2]          # no trailing gap after the last line
    pcm = polish(joined, cfg["voice"])
    scale = len(pcm) / max(1, len(joined))                       # fx keep the length; guard anyway
    voice_len = len(pcm) / 2 / RATE
    t = 0.0; timings = []
    for p, s in zip(parts, reel["scenes"]):
        d = (len(p) / 2 / RATE + float(s.get("gap_after", gap))) * scale
        timings.append({"start": round(LEAD + t, 3), "end": round(LEAD + t + d, 3)}); t += d
    timings[0]["start"] = 0.0
    min_total = float(cfg.get("min_seconds", 0) or 0)
    tail = TAIL
    if LEAD + voice_len + TAIL + END_CARD < min_total:
        tail = TAIL + min(6.0, min_total - (LEAD + voice_len + TAIL + END_CARD))
    timings[-1]["end"] = round(LEAD + voice_len + tail, 3)
    total = round(LEAD + voice_len + tail + END_CARD, 3)
    full = pad(LEAD) + pcm + pad(tail + END_CARD)
    with wave.open(str(reel_dir / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(full)
    (reel_dir / "timings.json").write_text(json.dumps(
        {"total": total, "end_card": END_CARD, "scenes": timings, "amp_fps": AMP_FPS, "amp": envelope(full)}))
    print(f"voice {voice_len:.1f}s (per line), total {total:.1f}s, {len(parts)} scenes", flush=True)


DEFERRED = 75


def hours_to_publish(reel):
    from datetime import datetime, timezone
    try:
        return (datetime.fromisoformat(reel["publish_at"]) - datetime.now(timezone.utc)).total_seconds() / 3600
    except Exception:
        return 0.0


def main():
    reel_dir = Path(sys.argv[1]); dry = "--dry" in sys.argv
    cfg = load_config(); reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    lines = [s["voiceover"].strip() for s in reel["scenes"]]
    chars = [max(1, len(l)) for l in lines]

    v = cfg["voice"]
    if not dry and v.get("engine") == "interactions":
        key = os.environ["GEMINI_API_KEY"]
        try:
            return per_line_main(reel_dir, cfg, reel, per_line_voice(reel, v, key))
        except Exception as e:
            print("per-line TTS (new model) failed:", e, flush=True)
            hours = hours_to_publish(reel)
            if hours > float(v.get("defer_if_hours", 2.5)) and not os.environ.get("FORCE_TTS"):
                print(f"episode posts in {hours:.1f} h: deferring until the free voice quota resets (finished lines are cached)", flush=True)
                sys.exit(DEFERRED)
        try:
            return per_line_main(reel_dir, cfg, reel, per_line_voice_25(reel, v, key))
        except Exception as e:
            print("per-line TTS (older model) failed, using one take of the whole script:", e, flush=True)
        v = dict(v, model=v.get("fallback_model", "gemini-2.5-flash-preview-tts"))
        cfg = dict(cfg, voice=v)
    if dry:
        voice_len = sum(chars) * 0.085
        pcm = b"\x00\x00" * int(voice_len * RATE)
    else:
        style = reel.get("voice_style") or v["style"]
        plain = (f"Read this Malayalam story aloud in natural Kerala Malayalam, as an expressive storyteller: {style}. "
                 "Pause about one second between lines; '…' is a dramatic pause.\n\n" + "\n".join(lines))
        pcm = gemini_tts(build_prompt(reel, style), v.get("fallback_name", v["name"]), v["model"],
                         os.environ["GEMINI_API_KEY"], fallback=plain, min_len=sum(chars) * 0.05)
        pcm = polish(pcm, v)
    pad = lambda s: b"\x00\x00" * int(s * RATE)
    raw_path = reel_dir / "voice_raw.wav"
    with wave.open(str(raw_path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm)
    voice_len = len(pcm) / 2 / RATE

    # Scene boundaries: match the pauses in the voice to where each line should end (text length, '…' pauses),
    # preferring long pauses, in order. This keeps every shot on its own line even with dramatic pauses inside lines.
    n = len(lines); cuts = None
    weight = [c + 12 * l.count("…") + 10 for c, l in zip(chars, lines)]
    tw = sum(weight); acc = 0; expect = []
    for w_ in weight[:-1]:
        acc += w_; expect.append(voice_len * acc / tw)
    if not dry and n > 1:
        sil = [(a, b) for a, b in silence_boundaries(raw_path) if 0.3 < a < voice_len - 0.3]
        cuts = align_cuts(sil, expect)
        print(f"{len(sil)} pauses found for {n - 1} scene cuts; cuts at " +
              (", ".join(f"{c:.1f}" for c in cuts) if cuts else "text-length fallback"), flush=True)
    if cuts is None:
        cuts = expect
    edges = [0.0] + cuts + [voice_len]
    timings = [{"start": round(LEAD + edges[i], 3), "end": round(LEAD + edges[i + 1], 3)} for i in range(n)]
    timings[0]["start"] = 0.0
    min_total = float(cfg.get("min_seconds", 0) or 0)
    tail = TAIL
    if LEAD + voice_len + TAIL + END_CARD < min_total:   # hold the last (cliffhanger) shot a little longer
        tail = TAIL + min(6.0, min_total - (LEAD + voice_len + TAIL + END_CARD))
        timings[-1]["end"] = round(LEAD + voice_len + tail, 3)
    if LEAD + voice_len + tail + END_CARD < min_total:
        print(f"WARNING: episode is {LEAD + voice_len + tail + END_CARD:.1f}s, shorter than {min_total}s: write a longer script")
    total = round(LEAD + voice_len + tail + END_CARD, 3)
    timings[-1]["end"] = round(LEAD + voice_len + tail, 3)

    with wave.open(str(reel_dir / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(pad(LEAD) + pcm + pad(tail + END_CARD))
    raw_path.unlink()
    full = pad(LEAD) + pcm + pad(tail + END_CARD)
    amp = envelope(full) if not dry else fake_envelope(total, timings)
    (reel_dir / "timings.json").write_text(json.dumps(
        {"total": total, "end_card": END_CARD, "scenes": timings, "amp_fps": AMP_FPS, "amp": amp}))
    print(f"voice {voice_len:.1f}s, total {total:.1f}s, {n} scenes")


if __name__ == "__main__":
    main()

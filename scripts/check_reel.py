"""Validate an episode before pushing. Usage: python scripts/check_reel.py reels/<dir>"""
import json, re, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAMS = {"push-in", "pull-out", "pan-left", "pan-right", "tilt-up", "tilt-down", "static", "slow-push", "orbit"}
POSES = {"idle", "hold", "point", "think", "scared", "gesture", "shrug", "hips", "cross", "phone", "wave", "walk", "run", "search", "kneel", "read"}
FACES = {"neutral", "smirk", "scared", "shock", "angry", "sad", "sly", "happy", "serious", "hidden"}
PROPS = {"lantern", "torch", "phone", "letter", "ticket", "umbrella", "bag", "file", "photo", "key", "cup"}
FX = {"rain", "fog", "fireflies", "dust", "flash", "shake", "police", "norays"}
SHOTS = {"wide", "medium", "close", "extreme"}
TRANS = {"fade", "cut", "flash", "black"}
SFX_CUES = {"thunder", "thunder_far", "door", "brake", "hiss", "clunk", "click", "paper", "heartbeat", "boom", "hit", "tick", "beep", "scrape", "buzz", "step", "steps"}
MOODS = {"night", "rain", "dusk", "day", "indoor", "dark"}


def check(d):
    errs = []
    try:
        r = json.loads((Path(d) / "reel.json").read_text(encoding="utf-8"))
    except Exception as e:
        return [f"reel.json unreadable: {e}"]
    for k in ("series", "episode", "title", "title_en", "publish_at", "scenes", "caption", "hashtags", "thumbnail",
              "summary_en", "explain_en", "compliance"):
        if not r.get(k): errs.append(f"missing '{k}'")
    try:
        if datetime.fromisoformat(r.get("publish_at", "")).utcoffset() is None:
            errs.append("publish_at needs a timezone offset")
    except ValueError:
        errs.append("publish_at is not ISO 8601")
    sp = ROOT / "series" / str(r.get("series")) / "series.json"
    if not sp.exists():
        return errs + [f"{sp} not found"]
    ser = json.loads(sp.read_text(encoding="utf-8"))
    locs, cast = ser.get("locations", {}), ser.get("cast", {})
    for k in ("title", "title_en", "episodes", "solution_en"):
        if not ser.get(k): errs.append(f"series.json missing '{k}'")
    sc = r.get("scenes", [])
    if not 8 <= len(sc) <= 13: errs.append(f"{len(sc)} scenes (want 9-12 for a 60-75 s episode)")
    words = 0
    for i, s in enumerate(sc):
        if s.get("loc") not in locs: errs.append(f"scene {i}: loc '{s.get('loc')}' is not in series.json locations")
        if s.get("camera", "slow-push") not in CAMS: errs.append(f"scene {i}: camera must be one of {sorted(CAMS)}")
        if s.get("shot") and s["shot"] not in SHOTS: errs.append(f"scene {i}: shot must be one of {sorted(SHOTS)}")
        if s.get("transition") and s["transition"] not in TRANS: errs.append(f"scene {i}: transition must be one of {sorted(TRANS)}")
        seated = (s.get("seats") or {}).get("cast") or {}
        if s.get("shot") in ("close", "extreme") and not (s.get("chars") or seated or s.get("focus_xy")): errs.append(f"scene {i}: a close shot needs a character to frame")
        ids = [c.get("id") for c in s.get("chars", [])] + [(v if isinstance(v, str) else v.get("id")) for v in seated.values()]
        if s.get("focus") and s["focus"] not in ids: errs.append(f"scene {i}: focus '{s['focus']}' is not in this scene")
        for v in seated.values():
            vid = v if isinstance(v, str) else v.get("id")
            if vid not in cast: errs.append(f"scene {i}: seated character '{vid}' is not in series.json cast")
        L = locs.get(s.get("loc"), {})
        if s.get("seats") and L.get("set") != "bus_inside": errs.append(f"scene {i}: seats only work in a bus_inside set location")
        for n in list((s.get("seats") or {}).get("filled", [])) + [int(k) for k in seated] + [int(k) for k in (s.get("seats") or {}).get("items", {})]:
            if not 10 <= int(n) <= 19: errs.append(f"scene {i}: seat numbers are 10-19")
        if set((s.get("seats") or {}).get("filled", [])) & {int(k) for k in seated}: errs.append(f"scene {i}: a seat is both filled and cast")
        v = s.get("vehicle")
        if v and (v.get("type") != "bus" or "from" not in v or "to" not in v): errs.append(f"scene {i}: vehicle needs type 'bus', from, to")
        ins = s.get("insert")
        if ins and ins.get("type") not in ("ticket", "door", "latch", "cctv"): errs.append(f"scene {i}: insert type must be ticket, door, latch or cctv")
        if ins and s.get("chars"): errs.append(f"scene {i}: an insert scene should have no characters (the object fills the frame)")
        if s.get("count") and not (s.get("crowd") or (s.get("seats") or {}).get("count")): pass
        if (s.get("seats") or {}).get("count") and not ((s.get("seats") or {}).get("filled") or seated): errs.append(f"scene {i}: nothing to count")
        for cue in s.get("sfx", []):
            nm = cue if isinstance(cue, str) else (cue or {}).get("name")
            if nm not in SFX_CUES: errs.append(f"scene {i}: sfx '{nm}' must be one of {sorted(SFX_CUES)}")
        if s.get("mood") and s["mood"] not in MOODS: errs.append(f"scene {i}: mood must be one of {sorted(MOODS)}")
        for f in s.get("fx", []):
            if f not in FX: errs.append(f"scene {i}: fx '{f}' must be one of {sorted(FX)}")
        talkers = 0
        for c in s.get("chars", []):
            if c.get("id") not in cast: errs.append(f"scene {i}: character '{c.get('id')}' is not in series.json cast")
            if c.get("pose", "idle") not in POSES: errs.append(f"scene {i}: pose '{c.get('pose')}' not in {sorted(POSES)}")
            if c.get("face", "neutral") not in FACES: errs.append(f"scene {i}: face '{c.get('face')}' not in {sorted(FACES)}")
            if c.get("prop") and c["prop"] not in PROPS: errs.append(f"scene {i}: prop '{c['prop']}' not in {sorted(PROPS)}")
            if not 60 <= c.get("x", 540) <= 1020: errs.append(f"scene {i}: keep x between 80 and 1000")
            talkers += bool(c.get("talk"))
        if talkers > 1: errs.append(f"scene {i}: only one character can talk per scene")
        if len(s.get("chars", [])) > 3: errs.append(f"scene {i}: max 3 characters")
        vo = re.sub(r"<[a-z][a-z -]*>", "", s.get("voiceover", "")).strip()
        if not vo: errs.append(f"scene {i}: empty voiceover")
        if re.search(r"\d", vo): errs.append(f"scene {i}: write numbers as words in voiceover")
        if not s.get("voiceover_en", "").strip(): errs.append(f"scene {i}: missing voiceover_en")
        if len(s.get("delivery", "").strip()) < 12: errs.append(f"scene {i}: add 'delivery' (how the narrator performs this line: emotion, pace, volume, which word to stress)")
        words += len(vo.split())
        art = s.get("art", "")
        if art and (not art.strip().startswith("<svg") or 'viewBox="0 0 1080 1920"' not in art
                    or re.search(r"<script|<image|href=|<text|<foreignObject", art, re.I)):
            errs.append(f"scene {i}: art must be a plain <svg viewBox=\"0 0 1080 1920\"> without script/image/links/text")
    chars = sum(max(1, len(re.sub(r"<[a-z][a-z -]*>", "", s.get("voiceover", "")).strip())) for s in sc)
    est = 0.4 + chars * 0.085 + 0.6 + 2.6   # same estimate as tts.py --dry (lead + voice + tail + end card)
    if not 62 <= est <= 80: errs.append(f"estimated length {est:.0f}s (want 62-78 s: every episode must be over 1 minute) - {words} words")
    if not 4 <= len(r.get("hashtags", [])) <= 10: errs.append("use 5-8 hashtags")
    if not (r.get("compliance") or {}).get("checked"): errs.append("compliance.checked must be true")
    ep = r.get("episode", 0)
    if not any(e.get("n") == ep for e in ser.get("episodes", [])): errs.append(f"episode {ep} has no outline in series.json")
    return errs


if __name__ == "__main__":
    e = check(sys.argv[1])
    print("\n".join(e) if e else "OK")
    sys.exit(1 if e else 0)

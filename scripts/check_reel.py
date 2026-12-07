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
    if not 5 <= len(sc) <= 9: errs.append(f"{len(sc)} scenes (want 6-8)")
    words = 0
    for i, s in enumerate(sc):
        if s.get("loc") not in locs: errs.append(f"scene {i}: loc '{s.get('loc')}' is not in series.json locations")
        if s.get("camera", "slow-push") not in CAMS: errs.append(f"scene {i}: camera must be one of {sorted(CAMS)}")
        if s.get("shot") and s["shot"] not in SHOTS: errs.append(f"scene {i}: shot must be one of {sorted(SHOTS)}")
        if s.get("transition") and s["transition"] not in TRANS: errs.append(f"scene {i}: transition must be one of {sorted(TRANS)}")
        if s.get("shot") in ("close", "extreme") and not s.get("chars"): errs.append(f"scene {i}: a close shot needs a character to frame")
        if s.get("mood") and s["mood"] not in MOODS: errs.append(f"scene {i}: mood must be one of {sorted(MOODS)}")
        for f in s.get("fx", []):
            if f not in FX: errs.append(f"scene {i}: fx '{f}' must be one of {sorted(FX)}")
        talkers = 0
        for c in s.get("chars", []):
            if c.get("id") not in cast: errs.append(f"scene {i}: character '{c.get('id')}' is not in series.json cast")
            if c.get("pose", "idle") not in POSES: errs.append(f"scene {i}: pose '{c.get('pose')}' not in {sorted(POSES)}")
            if c.get("face", "neutral") not in FACES: errs.append(f"scene {i}: face '{c.get('face')}' not in {sorted(FACES)}")
            if c.get("prop") and c["prop"] not in PROPS: errs.append(f"scene {i}: prop '{c['prop']}' not in {sorted(PROPS)}")
            if not 80 <= c.get("x", 540) <= 1000: errs.append(f"scene {i}: keep x between 80 and 1000")
            talkers += bool(c.get("talk"))
        if talkers > 1: errs.append(f"scene {i}: only one character can talk per scene")
        if len(s.get("chars", [])) > 3: errs.append(f"scene {i}: max 3 characters")
        vo = s.get("voiceover", "").strip()
        if not vo: errs.append(f"scene {i}: empty voiceover")
        if re.search(r"\d", vo): errs.append(f"scene {i}: write numbers as words in voiceover")
        if not s.get("voiceover_en", "").strip(): errs.append(f"scene {i}: missing voiceover_en")
        words += len(vo.split())
        art = s.get("art", "")
        if art and (not art.strip().startswith("<svg") or 'viewBox="0 0 1080 1920"' not in art
                    or re.search(r"<script|<image|href=|<text|<foreignObject", art, re.I)):
            errs.append(f"scene {i}: art must be a plain <svg viewBox=\"0 0 1080 1920\"> without script/image/links/text")
    if not 60 <= words <= 115: errs.append(f"voiceover is {words} words (want ~70-100 for a 45-60 s episode)")
    if not 4 <= len(r.get("hashtags", [])) <= 10: errs.append("use 5-8 hashtags")
    if not (r.get("compliance") or {}).get("checked"): errs.append("compliance.checked must be true")
    ep = r.get("episode", 0)
    if not any(e.get("n") == ep for e in ser.get("episodes", [])): errs.append(f"episode {ep} has no outline in series.json")
    return errs


if __name__ == "__main__":
    e = check(sys.argv[1])
    print("\n".join(e) if e else "OK")
    sys.exit(1 if e else 0)

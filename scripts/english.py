"""Write reels/<dir>/english.md: Aslam's English version of the episode.
Usage: python scripts/english.py reels/<dir>   (no args = every reel)"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def write(d):
    r = json.loads((d / "reel.json").read_text(encoding="utf-8"))
    ser = json.loads((ROOT / "series" / r["series"] / "series.json").read_text(encoding="utf-8"))
    out = [f"# {ser.get('title_en')} — Episode {r.get('episode')}: {r.get('title_en')}", "",
           f"*Malayalam title:* {r.get('title','')}  ", f"*Publishes:* {r.get('publish_at','')}", "",
           "## This episode", "", r.get("summary_en", ""), "", "## Script in English (scene by scene)", ""]
    for i, s in enumerate(r.get("scenes", []), 1):
        who = ", ".join(f"{c['id']} ({c.get('face','neutral')})" for c in s.get("chars", [])) or "no characters"
        out += [f"**{i}.** [{s.get('loc')} · {who}] {s.get('voiceover_en','')}  ", f"   <sub>{s.get('voiceover','')}</sub>", ""]
    out += [f"**Cover text:** {(r.get('thumbnail') or {}).get('text','').replace('**','')}", "",
            "## What you'll see", "", r.get("explain_en", ""), "",
            "## Caption", "", r.get("caption", ""), "", " ".join(r.get("hashtags", [])), "",
            f"**Compliance:** {(r.get('compliance') or {}).get('notes','')}", ""]
    (d / "english.md").write_text("\n".join(out), encoding="utf-8")
    print("wrote", d / "english.md")


if __name__ == "__main__":
    dirs = [Path(a) for a in sys.argv[1:]] or sorted(p.parent for p in (ROOT / "reels").glob("*/reel.json"))
    for d in dirs:
        write(d)

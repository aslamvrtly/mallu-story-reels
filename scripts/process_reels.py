"""Find reels without a status.json, then backgrounds -> voice -> render -> post each one.

Usage: python scripts/process_reels.py [--dry] [--no-post] [reels/<dir> ...]
"""
import json, subprocess, sys, traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from post import post  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def pending():
    """Episodes with no status.json, plus rendered-only ones once a page is set in config.json (so they get posted)."""
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    out = []
    for d in sorted((ROOT / "reels").iterdir()):
        if not (d / "reel.json").exists():
            continue
        st = d / "status.json"
        if not st.exists():
            out.append(d)
        elif cfg.get("accounts") and json.loads(st.read_text(encoding="utf-8")).get("status") == "rendered_only":
            st.unlink(); out.append(d)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry, no_post = "--dry" in sys.argv, "--no-post" in sys.argv
    dirs = [Path(a).resolve() for a in args] or pending()
    if not dirs:
        print("nothing to do"); return
    failed = False
    for d in dirs:
        print(f"=== {d.name}")
        status = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            subprocess.run([PY, str(ROOT / "scripts/backgrounds.py"), str(d)] + (["--dry"] if dry else []), check=True)
            r = subprocess.run([PY, str(ROOT / "scripts/tts.py"), str(d)] + (["--dry"] if dry else []))
            if r.returncode == 75:      # voice quota used up and the episode isn't due soon: try again on the next run
                print("deferred (voice quota); no status written", flush=True); continue
            if r.returncode:
                raise subprocess.CalledProcessError(r.returncode, "tts.py")
            subprocess.run([PY, str(ROOT / "scripts/render.py"), str(d)], check=True)
            status.update({"status": "rendered"} if (no_post or dry) else post(d))
        except Exception as e:
            traceback.print_exc(); failed = True
            status.update({"status": "failed", "error": str(e)[:500]})
        if not dry:
            (d / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=1))
        print(status)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

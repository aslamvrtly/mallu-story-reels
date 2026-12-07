"""Make the AI background for every location a reel uses, once per series (free: Cloudflare Workers AI).

Writes series/<slug>/bg/<location>.jpg. Existing images are kept, so each location is generated only once.
Env: CF_ACCOUNT_ID, CF_API_TOKEN. Without them (or with --dry) the template draws a placeholder.
Usage: python scripts/backgrounds.py reels/<dir> [--dry] [--force <location>]
"""
import base64, json, os, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}"


def generate(prompt, cfg, acc, token):
    img = cfg["images"]
    for model in (img["model"], img.get("fallback_model")):
        if not model:
            continue
        url = API.format(acc=acc, model=model)
        h = {"Authorization": f"Bearer {token}"}
        for attempt in range(3):
            if "flux-1-schnell" in model:   # JSON API, square output only
                r = requests.post(url, headers=h, json={"prompt": prompt[:2048], "steps": 8}, timeout=180)
            else:                            # FLUX.2 models take multipart form data
                form = {"prompt": (None, prompt[:2048]), "width": (None, str(img["width"])),
                        "height": (None, str(img["height"]))}
                r = requests.post(url, headers=h, files=form, timeout=180)
            if r.status_code in (429, 500, 502, 503):
                time.sleep(15 * (attempt + 1)); continue
            if r.ok:
                res = r.json().get("result") or {}
                if res.get("image"):
                    return base64.b64decode(res["image"]), model
            print(f"  {model}: {r.status_code} {r.text[:300]}")
            break
    raise RuntimeError("Cloudflare image generation failed")


def fit_vertical(path):
    """Crop/scale any image to 1080x1920 (square fallback images get a centre crop)."""
    import subprocess
    tmp = path.with_suffix(".tmp.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vf",
                    "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", "-q:v", "3", str(tmp)], check=True)
    tmp.replace(path)


def main():
    reel_dir = Path(sys.argv[1]).resolve(); dry = "--dry" in sys.argv
    force = sys.argv[sys.argv.index("--force") + 1] if "--force" in sys.argv else None
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    sdir = ROOT / "series" / reel["series"]
    series = json.loads((sdir / "series.json").read_text(encoding="utf-8"))
    acc, token = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    needed = sorted({s["loc"] for s in reel["scenes"] if not series["locations"].get(s["loc"], {}).get("set")})
    (sdir / "bg").mkdir(exist_ok=True)
    for loc in needed:
        out = sdir / "bg" / f"{loc}.jpg"
        if out.exists() and loc != force:
            continue
        if dry or not (acc and token):
            print(f"  {loc}: no Cloudflare keys / dry run -> placeholder"); continue
        L = series["locations"][loc]
        prompt = f"{L['prompt']}. {series.get('look', '')} {cfg['images']['style']}"
        data, model = generate(prompt, cfg, acc, token)
        out.write_bytes(data); fit_vertical(out)
        print(f"  {loc}: generated with {model}")


if __name__ == "__main__":
    main()

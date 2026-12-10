"""Schedule a rendered reel on Aslam's studio (studio.youknowwhy.co). Posting only, no AI there.

Env: YKW_API_TOKEN (required to post), POSTER_API_URL (optional override).
Usage: python scripts/post.py reels/<dir>
API: POST /api/v1/posts, multipart: video, thumbnail, accounts, at, caption, comment, title, ref.
`ref` = the reel folder name, so a re-run never posts twice (the server answers "duplicate").
"""
import json, os, subprocess, sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_URL = "https://studio.youknowwhy.co/api/v1/posts"


def build_caption(reel):
    tags = " ".join(reel.get("hashtags", []))
    return f"{reel['caption'].strip()}\n\n{tags}".strip()[:2200]


def cover_jpg(reel_dir):
    jpg = reel_dir / "thumbnail.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(reel_dir / "thumbnail.png"),
                    "-q:v", "3", str(jpg)], check=True)
    return jpg


def max_bytes():
    """Upload limit of the studio (HTTP 413 above it). Set `max_upload_mb` in config.json."""
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    return int(float(cfg.get("max_upload_mb", 4.9)) * 1_000_000)


def shrink(mp4):
    """Safety net only: render.py already encodes to fit. Re-encode (two-pass, slow) if the file is still too big."""
    limit = max_bytes()
    size = mp4.stat().st_size
    if size <= limit:
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import render
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True).stdout.strip() or 60)
    tmp = mp4.with_name("reel_small.mp4")
    aud = mp4.with_name("reel_audio.m4a")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vn", "-c:a", "copy", str(aud)], check=True)
    render.encode(mp4, aud, tmp, dur, {"max_upload_mb": limit / 1e6 * 0.92})
    aud.unlink(missing_ok=True)
    print(f"video {size / 1e6:.1f} MB -> {tmp.stat().st_size / 1e6:.1f} MB to fit the upload limit", flush=True)
    tmp.replace(mp4)


def post(reel_dir):
    token = os.environ.get("YKW_API_TOKEN") or os.environ.get("POSTER_API_TOKEN")
    if not token:
        print("YKW_API_TOKEN not set: skipping posting"); return {"status": "rendered_only"}
    url = os.environ.get("POSTER_API_URL") or DEFAULT_URL
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    if not (reel.get("accounts") or cfg.get("accounts")):
        print("no accounts in config.json yet: skipping posting"); return {"status": "rendered_only"}
    data = {
        "accounts": ",".join(reel.get("accounts") or cfg["accounts"]),
        "at": reel["publish_at"],
        "caption": build_caption(reel),
        "title": (reel.get("title") or "")[:100],
        "ref": reel_dir.name,
    }
    if reel.get("first_comment"):
        data["comment"] = reel["first_comment"]
    base = url.rsplit("/posts", 1)[0]
    for old in reel.get("replace_post_ids", []):      # cancel an older scheduled version of this reel
        c = requests.post(f"{base}/posts/{old}/cancel", headers={"Authorization": f"Bearer {token}"}, timeout=60)
        print("cancel", old, c.status_code, c.text[:200])
    if reel.get("ref_suffix"):
        data["ref"] = f"{reel_dir.name}-{reel['ref_suffix']}"
    jpg = cover_jpg(reel_dir)
    shrink(reel_dir / "reel.mp4")
    auth = {"Authorization": f"Bearer {token}"}
    base = url.rsplit("/posts", 1)[0]

    def send(ref):
        d = dict(data, ref=ref)
        with open(reel_dir / "reel.mp4", "rb") as v, open(jpg, "rb") as t:
            r = requests.post(url, headers=dict(auth, **{"Idempotency-Key": ref}),
                              data=d, files={"video": ("reel.mp4", v, "video/mp4"),
                                             "thumbnail": ("cover.jpg", t, "image/jpeg")}, timeout=900)
        print("studio replied", ref, r.status_code, r.text[:500], flush=True)
        if r.status_code not in (200, 201):
            raise RuntimeError(f"studio API {r.status_code}: {r.text[:300]}")
        body = r.json()
        if body.get("errors"):
            raise RuntimeError(f"some accounts refused: {body['errors']}")
        posts = [{k: p.get(k) for k in ("id", "status", "platform", "username", "at_iso")} for p in body.get("posts", [])]
        return body, posts

    # replace_refs: this episode may already be scheduled under an older folder name (e.g. it was moved to another date).
    # Sending the old ref again either returns the old posts (duplicate: cancel them, then schedule the new version)
    # or, if the old ref was never posted, simply schedules this version under it.
    for old in reel.get("replace_refs", []):
        body, posts = send(old)
        if not body.get("duplicate"):
            return {"status": "scheduled", "ref": old, "posts": posts}
        ids = [p["id"] for p in posts if p.get("id")]
        if not ids:
            raise RuntimeError(f"old ref {old} is scheduled but the studio gave no post ids to cancel")
        for pid in ids:
            c = requests.post(f"{base}/posts/{pid}/cancel", headers=auth, timeout=60)
            print("cancel", pid, c.status_code, c.text[:200], flush=True)
            if c.status_code not in (200, 201, 204):
                raise RuntimeError(f"could not cancel old post {pid}: {c.status_code} {c.text[:200]}")
    body, posts = send(data["ref"])
    return {"status": "duplicate" if body.get("duplicate") else "scheduled", "ref": data["ref"], "posts": posts}

if __name__ == "__main__":
    print(post(Path(sys.argv[1])))

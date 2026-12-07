"""Render reels/<dir> -> reel.mp4 + thumbnail.png using the HTML template.

Needs voice.wav + timings.json from tts.py. Usage: python scripts/render.py reels/<dir>
"""
import json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FPS = int(os.environ.get("REEL_FPS", "30"))


def launch(p):
    try:
        return p.chromium.launch()
    except Exception:
        exe = os.environ.get("CHROME_PATH") or shutil.which("google-chrome") or shutil.which("chromium")
        return p.chromium.launch(executable_path=exe)


def mix_audio(reel_dir, cuts, total):
    """Voice + a soft low whoosh at every scene change + a low suspense drone (or assets/music.mp3 if present)."""
    out = reel_dir / "mix.wav"
    inputs = ["-i", str(reel_dir / "voice.wav")]
    parts, labels = [], ["[0:a]"]
    n = len(cuts)
    if n:
        inputs += ["-f", "lavfi", "-t", "0.45", "-i", "anoisesrc=c=pink:r=24000:a=0.5"]
        parts.append("[1:a]highpass=f=200,lowpass=f=2500,afade=t=in:d=0.18,afade=t=out:st=0.18:d=0.27,"
                     f"volume=0.35,asplit={n}" + "".join(f"[w{i}]" for i in range(n)))
        for i, c in enumerate(cuts):
            ms = max(0, int((c - 0.2) * 1000))
            parts.append(f"[w{i}]adelay={ms}|{ms}[d{i}]"); labels.append(f"[d{i}]")
    music = ROOT / "assets" / "music.mp3"
    idx = 2 if n else 1
    if music.exists():
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        parts.append(f"[{idx}:a]volume=0.12,afade=t=out:st={max(0, total - 1.5)}:d=1.5[m]"); labels.append("[m]")
    else:  # free, generated suspense bed: two low detuned tones + soft brown noise, slow tremolo
        inputs += ["-f", "lavfi", "-t", str(total), "-i",
                   "aevalsrc=0.5*sin(2*PI*55*t)+0.35*sin(2*PI*55.7*t)+0.2*sin(2*PI*82.4*t):s=24000",
                   "-f", "lavfi", "-t", str(total), "-i", "anoisesrc=c=brown:r=24000:a=0.3"]
        parts.append(f"[{idx}:a]tremolo=f=0.25:d=0.5,volume=0.10,afade=t=in:d=1.5,afade=t=out:st={max(0, total - 2)}:d=2[m1]")
        parts.append(f"[{idx+1}:a]lowpass=f=400,volume=0.07,afade=t=in:d=1.5[m2]"); labels += ["[m1]", "[m2]"]
    sfx = reel_dir / "sfx.wav"
    if sfx.exists():                      # sound effects (scripts/sfx.py), already levelled and ducked under the voice
        inputs += ["-i", str(sfx)]; k = inputs.count("-i") - 1
        parts.append(f"[{k}:a]volume=1.0[fx]"); labels.append("[fx]")
    parts.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first[a]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
                    "-filter_complex", ";".join(parts), "-map", "[a]", "-t", str(total), str(out)], check=True)
    return out


def main():
    reel_dir = Path(sys.argv[1]).resolve()
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    tim = json.loads((reel_dir / "timings.json").read_text())
    series_dir = ROOT / "series" / reel["series"]
    series = json.loads((series_dir / "series.json").read_text(encoding="utf-8"))
    bgs = {k: (series_dir / "bg" / f"{k}.jpg").as_uri() for k in series.get("locations", {})
           if (series_dir / "bg" / f"{k}.jpg").exists()}
    data = {"reel": reel, "series": series, "bgs": bgs, "timings": tim["scenes"], "total": tim["total"], "brand": cfg["brand"],
            "subtitles": cfg.get("subtitles", False), "amp": tim.get("amp", []), "amp_fps": tim.get("amp_fps", 30), "end_card": tim.get("end_card", 0)}
    total = tim["total"]; frames = int(total * FPS)

    with sync_playwright() as p:
        browser = launch(p)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.add_init_script("window.REEL = " + json.dumps(data, ensure_ascii=False) + ";")
        page.goto((ROOT / "template" / "story.html").as_uri())
        page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)

        # thumbnail
        page.evaluate("renderThumb()")
        page.screenshot(path=str(reel_dir / "thumbnail.png"))
        page.reload(); page.evaluate("document.fonts.ready")

        out = reel_dir / "reel.mp4"
        # keep the file under ~4.5 MB (studio uploads above 5 MB are refused)
        vk = max(200, min(900, int(4.3 * 8 * 1000 / total) - 110))
        try:
            import sfx as sfxmod
            sfxmod.make(reel_dir)
        except Exception as e:
            print("sound effects skipped:", e, flush=True)
        audio = mix_audio(reel_dir, [s["start"] for s in tim["scenes"]][1:], total)
        ff = subprocess.Popen([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
            "-i", str(audio),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", f"{vk}k", "-bufsize", f"{vk*2}k", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(out)],
            stdin=subprocess.PIPE)
        for i in range(frames):
            page.evaluate(f"renderAt({i / FPS:.4f})")
            ff.stdin.write(page.screenshot(type="jpeg", quality=92))
            if i % (FPS * 5) == 0:
                print(f"frame {i}/{frames}", flush=True)
        ff.stdin.close(); ff.wait()
        browser.close()
    if ff.returncode:
        sys.exit("ffmpeg failed")
    print("wrote", out)


if __name__ == "__main__":
    main()

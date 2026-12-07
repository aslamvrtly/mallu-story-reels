"""Voice audition: the same three lines (whisper, character, big reveal) in several voices, with the studio finish.
Writes samples/voices/<Voice>.mp3. Run by the 'Voice samples' GitHub workflow (needs GEMINI_API_KEY).
Usage: python scripts/voice_samples.py Charon Algenib Gacrux ...
"""
import json, os, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LINES = [
    ("പതിനാലാം സീറ്റിൽ ഒരാൾ. മുഖം മറച്ച്, കറുത്ത കുടയും പിടിച്ച്… <long pause> ഒരക്ഷരം മിണ്ടാതെ.",
     "near-whisper, slow and eerie, dread building; almost breathe 'ഒരക്ഷരം മിണ്ടാതെ'"),
    ("ബാബുവിന്റെ കൈ വിറച്ചു. ആ ടിക്കറ്റ് ഞാൻ എടുത്തതല്ല മാഡം. എന്റെ പേര് അതിൽ എങ്ങനെ വന്നു എന്ന് എനിക്കറിയില്ല.",
     "narrator calm for the first sentence, then a frightened, trembling man pleading, words tumbling faster"),
    ("ഏഴാം വളവ്… വീണ്ടും എണ്ണി. ഒമ്പത്… <short pause> പത്ത്! <gasp> ഒരാൾ കൂടുതൽ!",
     "slow rising suspense, count slowly, then 'പത്ത്!' hits hard and loud, 'ഒരാൾ കൂടുതൽ!' a shocked whisper"),
]


def main():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8")); v = cfg["voice"]
    model = os.environ.get("GEMINI_TTS_MODEL") or v.get("model", "gemini-3.8-flash-tts")
    out = ROOT / "samples" / "voices"; out.mkdir(parents=True, exist_ok=True)
    key = os.environ["GEMINI_API_KEY"]; gap = b"\x00\x00" * int(0.6 * tts.RATE)
    for name in sys.argv[1:]:
        try:
            parts = [tts.tts_line(t, "; ".join(x for x in (v.get("line_style", ""), st) if x), name, model, key) for t, st in LINES]
        except Exception as e:
            print(name, "failed:", e, flush=True); continue
        pcm = tts.polish(gap.join(parts), v)
        mp3 = out / f"{name}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(tts.RATE), "-ac", "1", "-i", "pipe:0",
                        "-c:a", "libmp3lame", "-b:a", "128k", str(mp3)], input=pcm, check=True)
        print(name, f"{len(pcm) / 2 / tts.RATE:.1f}s ->", mp3.relative_to(ROOT), flush=True)


if __name__ == "__main__":
    main()

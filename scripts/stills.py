# Render stills of every scene (default at 35% and 90% of each scene) to /tmp/sc<scene>_<pct>.png, after scripts/tts.py --dry.
# Usage: python3 scripts/stills.py reels/<dir> [0.35,0.9]   (much faster than a full dry render)
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
d=Path(sys.argv[1]).resolve(); ROOT=d.parent.parent
reel=json.loads((d/'reel.json').read_text()); tim=json.loads((d/'timings.json').read_text()); cfg=json.loads((ROOT/'config.json').read_text())
series=json.loads((ROOT/'series'/reel['series']/'series.json').read_text())
data={"reel":reel,"series":series,"bgs":{},"timings":tim["scenes"],"total":tim["total"],"brand":cfg["brand"],"subtitles":False,"amp":tim.get("amp",[]),"amp_fps":tim.get("amp_fps",30),"end_card":tim.get("end_card",0)}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1080,"height":1920})
    errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
    pg.add_init_script("window.REEL="+json.dumps(data,ensure_ascii=False))
    pg.goto((ROOT/'template'/'story.html').as_uri()); pg.wait_for_timeout(800)
    for i,s in enumerate(tim["scenes"]):
        for f in [float(x) for x in (sys.argv[2].split(",") if len(sys.argv)>2 else ["0.35","0.9"])]:
            pg.evaluate(f"window.renderAt({s['start']+(s['end']-s['start'])*f})"); pg.screenshot(path=f"/tmp/sc{i}_{int(f*100)}.png")
    print("errors:",errs); b.close()

# Malayalam story-series page: how to make the daily episode

This repo runs Aslam's Malayalam Instagram page of **episodic stories in any genre** (thriller, mystery, horror-lite, comedy,
romance, family drama, adventure, fantasy, sci-fi…); the page is a mix of genres and topics.
One story ("series") runs for exactly `episodes_per_series` (10) daily episodes of **at least 1 minute (60–75 s)**; every
episode ends on a cliffhanger, then the next day starts a brand-new story. Claude writes one episode a day as `reels/<YYYY-MM-DD>-<series>-epNN/reel.json` and pushes it.
GitHub Actions then makes the backgrounds (Cloudflare Workers AI, free daily quota), the Gemini voiceover, renders the
cartoon video from `template/story.html` and schedules it on Aslam's studio API (studio.youknowwhy.co, posting only).
Never call any paid AI API from this repo.

## Daily steps
1. `git pull`. Find the active series: `series/*/series.json` with `"status": "active"`.
   Read its `series.json` (cast, locations, episode outlines, secret solution) and **all** its earlier episodes in `reels/`.
2. Next episode number = last episode + 1. If the last episode was the final one (or there is no active series),
   set the old series to `"status": "done"` and **create a new series** first (see "New series" below).
3. Write the episode `reels/<publish date>-<slug>-epNN/reel.json` (format below), following that episode's outline and
   ending exactly on its `cliffhanger_en`. You may improve the outline of future episodes in `series.json` if the story
   needs it, but keep the solution and all earlier clues consistent. Publish date = tomorrow at `post_time` +
   `timezone_offset` in `config.json` (or the day after the latest scheduled episode, so there is never a gap or a clash).
4. `python3 scripts/check_reel.py reels/<dir>` until it prints OK.
5. Test: `python3 scripts/tts.py reels/<dir> --dry` then `python3 scripts/stills.py reels/<dir>` (stills of every scene at 35% and
   90%, in /tmp/sc<N>_<pct>.png; a full dry render takes ~25 min, so use stills). Look at **every scene**
   and check it against the voiceover line by line: whatever the narrator says (the bus, the seat, the count, the object)
   must be clearly visible in that scene, nothing important cut off by the frame or hidden behind a character.
   Fix and re-check until every scene passes. Then delete the outputs (reel.mp4, voice.wav, timings.json,
   mix.wav, thumbnail.png).
6. `python3 scripts/english.py reels/<dir>` (writes `english.md`, Aslam's English version).
7. Commit `Add episode: <series> ep<N>`, push to `main`.

## Writing rules (every episode)
- **Natural spoken Kerala Malayalam**, the way a good storyteller talks: short sentences, simple words, suspense.
  Not bookish, not Manglish. English words only where Malayalis really say them (bus, ticket, CCTV, phone).
- Length: **9–12 scenes, ~95–120 Malayalam words → 60–75 s** (check_reel.py estimates the seconds and needs ≥ 62) (never under 60 s; `min_seconds` in config.json holds the last shot if the
  voice comes out a little short, but write enough story). Use the extra time for real story beats (a new detail, a reaction,
  a clue), not filler. Numbers as words in `voiceover`.
- Caption: say the next part comes "നാളെ വൈകിട്ട് 4 മണിക്ക്" (tomorrow 4 PM) — episodes post daily at 4 PM IST.
- **Hook in the first 3 seconds.** Episode 1: a strange, specific situation. Episodes 2+: scene 0 is a one-line recap
  ("കഴിഞ്ഞ ഭാഗത്തിൽ…" — max ~12 words) that ends in the open question, then straight into new events.
- One new clue or turn per episode; the last scene lands the cliffhanger as a short, punchy reveal with "…" pauses.
- Every story keeps a central question that pays off in episode 10. For mysteries it must be **fair**: clues shown earlier must add up to the solution in `solution_en`. Never reveal the
  solution before the final episode. Final episode: solve it clearly, then tease the next story.
- Story length/plot: exactly 10 episodes per story (episode 10 solves it), 4–8 characters, 5–8 locations reused across episodes.

## Safety rules (Instagram/Meta + Indian law), no exceptions
- Always **original fiction**; the screen shows "സാങ്കൽപ്പിക കഥ" automatically and the caption ends with "(സാങ്കൽപ്പിക കഥ)".
- No real people, real criminal cases, real victims, real companies, brands, political parties, religions or castes.
  Real place names only as neutral settings (a town, a ghat road), never accused of anything.
- No gore, blood, weapons in use, killing on screen, suicide, self-harm, sexual content, drugs, or step-by-step crime
  methods. Danger is implied (a shadow, a scream off-screen, a missing person), never shown.
- Police and officials shown respectfully; crime is never glamorised; criminals are caught or face consequences.
- No content that mocks a community, region, gender or disability. Record the check in `compliance`.

## Voice (make it a performance, not a reading)
The narrator is a radio-drama storyteller: the voice must rise and fall, never one flat tone. Every scene has a `delivery`
(English acting note for that line: emotion, pace, volume, the word to stress, and for a character's words which voice:
e.g. "near-whisper, slow, dread on 'ഒരക്ഷരം മിണ്ടാതെ'", "Babu's voice: trembling, words tumbling faster",
"count slowly, long pause, then 'പത്ത്!' hits hard"). Vary it scene to scene: calm → tense → whisper → shock.
`tts.py` voices **each scene's line on its own** with Gemini 3.8 Flash TTS (voice and model in `config.json`), using that
scene's `delivery` as the style, then adds the studio finish (slightly deeper pitch, warmth, compression, a little room,
even loudness). Every shot therefore starts exactly when its line starts. Inside a `voiceover` you may add a few inline
sound tags where they really help: `<short pause>`, `<long pause>`, `<gasp>`, `<sigh>`, `<whispers>`, `<breath>`
(max 1–2 per line; they are not spoken). Keep `delivery` short and concrete (one line, under ~25 words).
The free voice quota is small: finished lines are cached, and when the quota runs out an episode that posts more than
2.5 h later is deferred to the daily 08:20 UTC run (just after the quota resets) instead of using the weaker fallback voice.
Pacing: `"pace": {"trim": true, "max_pause": 0.45, "last_max_pause": 0.8, "tempo": 1.1, "gap": 0.15}` (in reel.json, or as the
default in `config.json` voice.pace) cuts the dead air Gemini leaves around each line, shortens long pauses inside a line,
speeds the voice up slightly (pitch kept) and tightens the gap between shots. Works on cached lines, so no extra voice quota.
Voice auditions: run the "Voice samples" workflow; it writes `samples/voices/<Voice>.mp3`.

## Sound effects (automatic)
`scripts/sfx.py` builds a sound-effects track for every episode from the scene data (all sounds made in code, no licences):
rain bed (muffled indoors) and distant thunder, lightning crack + thunder on `flash`, bus engine that swells as the bus passes,
air-brake hiss on `stop`, door hiss, light-failure clunk on `blackout`, engine rumble inside the bus, room tone indoors,
crickets on dry nights, siren on `police`, footsteps for `enter`/`exit` and each `crowd` person + crowd murmur, torch click,
a tick for every counted badge, paper rustle / monitor beeps / metal scrape for ticket / cctv / latch inserts, a low hit on
`cut` and heartbeat + deep boom on `black`. Effects duck under the voice. Add extra cues per scene with
`"sfx": ["thunder", {"name": "heartbeat", "at": 1.2}]` (seconds from the scene start; `"frac": true` = fraction of the scene).
Cue names: thunder, thunder_far, door, brake, hiss, clunk, click, paper, heartbeat, boom, hit, tick, beep, scrape, buzz, step, steps.

## Scenes
There are **no subtitles**: the visuals carry the story, so every scene must *show* what the narrator says.
Think like a film director: vary the shot size, cut on reveals, keep the camera moving.

Each scene: `loc`, `camera`, `voiceover`, `voiceover_en`, `delivery`, optional `shot`, `transition`, `chars`, `fx`, `mood`, `ground_y`, `art`, `focus`.
- `shot`: `wide` (whole place), `medium` (waist up on the focus character), `close` (face fills the frame), `extreme` (eyes).
  Default: wide when there are no characters, otherwise it alternates medium/close. The focus is the talking character,
  else `focus` (a character id), else the first character. Use close/extreme for every reveal and reaction.
  Closer shots blur the background (depth of field). Make sure story objects in `art` are inside the framed area.
- `transition` into this scene: `fade` (default), `cut` (hard cut — for shocks), `flash` (white flash — lightning, memory),
  `black` (dip to black — before the final reveal of the episode).
- `loc`: a key from the series' `locations`. A location is either an AI-painted background (made once, then reused) or a
  **code-drawn set** (`"set": "ghat_road" | "bus_stop" | "bus_inside"` in series.json). Anything the story depends on —
  the bus, its seats, the door, a ticket — must come from a set, `vehicle`, `seats`, `crowd` or `insert`, never from
  the AI picture (AI images can't be trusted to show a specific object).
- `vehicle` (sets `ghat_road`, `bus_stop`): `{"type":"bus","from":-760,"to":540,"s":0.9,"y":1640,"door":"closed|open","stop":true,"heads":7}`
  drives the bus from x `from` to `to` (its centre) during the scene; `stop` eases it to a halt; `heads` = lit passenger silhouettes;
  `"blackout": true` makes the bus's lights go out for a moment in the middle of the scene.
- `seats` (set `bus_inside`, seats numbered 10–19 left to right): `{"filled":[10,11,…], "cast":{"14":{"id":"rajan","face":"hidden","prop":"umbrella"}},
  "items":{"14":["umbrella","ticket"]}, "highlight":14, "count":true}` — generic passengers in `filled`, story characters in `cast`,
  objects left on a seat in `items`, `highlight` lights that seat's number plate, `count` pops numbered badges over every seated person in order.
- `crowd`: `{"n":8,"rows":2,"from":420,"x0":560,"x1":930,"y":1740,"s":0.48}` generic people walk out from x `from` (e.g. the bus door) to a line-up;
  with `"count": true` on the scene they get numbered badges.
- `insert`: a full-frame close-up of a story object over the dimmed scene: `{"type":"ticket","title":"TRAIN TICKET","rows":[["DATE","09-12-2026"],["NAME","BABU"]]}`
  (each row gets circled in red one after another), `{"type":"door"}` (the bus's closed door in the rain),
  `{"type":"latch"}` (the red-framed emergency window and its latch with fresh scratch marks, ringed) or
  `{"type":"cctv","cam":"CAM 07","time":"23:49:31","label":"BEND 7","heads":9,"extra":[9]}` (a highway CCTV monitor: the bus passing,
  heads in its 10 windows ringed one by one like a count; `extra` = window indexes with an unexpected head, ringed bigger in bright red). No characters in an insert scene.
- `focus_xy`: `[x, y]` point to frame for medium/close shots when the subject is an object (e.g. a seat), `flicker: true` makes the bus tube light flicker.
- `camera` (gentle move on top of the shot): `slow-push` (default), `push-in`, `pull-out`, `pan-left`, `pan-right`, `tilt-up`, `tilt-down`, `orbit`, `static`.
- `fx` (optional, else the location's default): `rain` (with splashes and near-camera drops), `fog`, `fireflies`, `dust`, `flash` (lightning), `shake`, `police` (red/blue lights), `norays` (turns off the soft light shafts every scene has).
- `mood` (optional, else the location's): `night`, `rain`, `dusk`, `day`, `indoor`, `dark` — colour-grades background + characters.
- `ground_y` (optional): where feet stand (default from the location, ~1680). Close-up: `ground_y` 1880 + character `s` 1.25.
- `art` (optional): small story objects as `<svg viewBox="0 0 1080 1920" …>` (an umbrella on the floor, a ticket, a car's headlights).
  Flat, dark, simple; no `<text>`, `<image>`, scripts or links.
  To make an object swing (a hanging cradle, a lamp), wrap it in `<g data-rock="cx,cy,amp,speed,phase,jerk">`: it rotates
  ±`amp` degrees around the pivot `cx,cy` (e.g. the ceiling hook); optional `jerk` = fraction of the scene where it gets a sudden tug.

**Characters** — only from the series `cast` (their look is fixed there so they look the same in every episode):
`{"id": "babu", "x": 540, "s": 0.95, "pose": "point", "face": "scared", "talk": true, "flip": false, "prop": "ticket", "enter": "left", "exit": "right", "look_at": "right"}`
- `x` 80–1000 (feet), `s` scale (1 ≈ 620 px tall; 0.85–1.0 normal), `flip` faces left, max 3 characters per scene.
- `pose`: `sit` (only via `seats`), `idle`, `hold`, `point`, `think`, `scared`, `gesture`, `shrug`, `hips`, `cross`, `phone`, `wave`, `walk`, `run`, `search`, `read`, `kneel`.
- `face`: `neutral`, `serious`, `smirk`, `sly`, `scared`, `shock`, `angry`, `sad`, `happy`, `hidden` (face in shadow: for a mystery person).
- `prop` (right hand): `lantern` (warm glow lights the scene), `torch` (light beam; `aim_at`: `[x, y]` point it hits, or `aim` = angle in degrees), `phone` (screen glow), `letter`, `ticket`, `umbrella`, `bag`, `file`, `photo`, `key`, `cup`.
- `talk: true` lip-syncs that character to the voice (use when the line is their words/thoughts); one per scene.
- `enter` / `exit`: walk in from / out to `left` or `right` during the scene.

## New series
**Topic:** read `story_ideas.md` first. Use the first unticked idea under "Aslam's picks". If there is none,
use the first unticked idea under "Claude's suggestions" that is a different genre from the story that just ended. Only if
nothing fits, invent a fresh premise. Keep what Aslam wrote (genre, setting, twist) and fill in the rest. If an idea would
break the safety rules, skip it and add a short note under it saying why. Tick the idea used (`[x]`), add ` → <slug>` after it,
and when "Claude's suggestions" has fewer than 3 unticked ideas left, add new ones in a range of genres.
Write `series/<slug>/series.json` (copy the shape of `series/avasana-bus/series.json`):
`slug, status:"active", title (Malayalam, 2–3 words, intriguing), title_en, genre, episodes_total, started, logline_en,
look (setting/atmosphere words for the image prompts), solution_en (SECRET, the full answer), clues_en (one per episode),
cast {id: {name, name_en, role_en, look}}, locations {id: {prompt, mood, fx, ground_y}}, episodes [{n, outline_en, cliffhanger_en}]`.
- Pick a fresh premise in a **different genre from the previous story** (rotate: thriller/mystery, comedy, family drama, romance,
  horror-lite, adventure, fantasy/sci-fi…; don't reuse settings/twists from earlier series in `series/`). Every genre still needs a hook,
  a cliffhanger each day and the secret answer in `solution_en`. Comedy/romance cliffhangers can be funny or emotional, not scary. Kerala settings work best:
  ghat roads, backwaters, tea estates, old tharavadu houses, railway crossings, fishing harbours, small-town police stations.
- Character `look` keys: `skin` 0–3, `hair` (`short|side|long|bun|curly|bald|white`), `hair_color`, `mustache`, `beard`, `glasses`, `bindi`,
  `outfit` (`shirt|police|shawl|saree`), `shirt`, `pants`, `lower` (`lungi|saree`), `lungi`, `saree`, `blouse`, `border`, `shawl`,
  `cap` (`police|cap|hood|towel`), `cap_color`, `hood_color`, `bag`. Give every character a clearly different silhouette and colour.
- Location `prompt`: an English description of an **empty** place (no people), eye-level, with free floor in the lower third so
  characters can stand there. The style words are added automatically from `config.json`. Each location costs a little of the
  free Cloudflare quota once, so reuse locations and keep it to ≤ 8 per series.

## reel.json format
```json
{
  "series": "avasana-bus", "episode": 1,
  "title": "അവസാന ബസ് | ഭാഗം 1: പതിനാലാം സീറ്റ്",
  "title_en": "Seat 14",
  "summary_en": "4–6 simple English sentences: what happens in this episode and the cliffhanger.",
  "publish_at": "2026-12-08T19:00:00+05:30",
  "voice_style": "how the narrator should sound in this episode",
  "explain_en": "Scene-by-scene description of what is on screen, for Aslam.",
  "scenes": [ {"loc": "ghat_bend", "camera": "push-in", "fx": ["rain"], "voiceover": "…", "voiceover_en": "…"} ],
  "thumbnail": {"text": "2–6 punchy Malayalam words with **highlight**", "scene": 0},
  "caption": "2–3 Malayalam lines: tease, a question for comments, 'ഭാഗം N നാളെ…', then (സാങ്കൽപ്പിക കഥ)",
  "first_comment": "optional question",
  "hashtags": ["#malayalamstory", "#<seriesname>", "…5–8 total"],
  "compliance": {"checked": true, "notes": "why this is safe under the rules above"}
}
```
- Cover: the chosen scene with "ഭാഗം N", the series title and `thumbnail.text` (**words** in yellow). Pick the most intriguing scene.
- The episode badge, fiction label, letterbox bars, colour grade, light shafts, character shading and rim light, film grain, suspense music bed, whooshes and the "തുടരും… / ഭാഗം N നാളെ"
  end card (or "അവസാനിച്ചു" on the last episode) are all added automatically.
- Reference: `reels/2026-12-08-avasana-bus-ep01/reel.json`.
- To redo a background: delete `series/<slug>/bg/<loc>.jpg` (or edit the location's prompt and delete it) and re-run the episode.
- To move an episode that may already be scheduled to another date: rename its folder to the new date, set `publish_at`,
  add `"replace_refs": ["<old folder name>"]` and delete its `status.json`; `post.py` cancels the old post and schedules the new one.
- To replace an already scheduled episode: delete its `status.json`, add `"replace_post_ids": ["<old post id>"]` and
  `"ref_suffix": "v2"`, then push.

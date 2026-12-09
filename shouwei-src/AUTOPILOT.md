# Nightly autopilot · 影刃 / 灰烬港区 / 星垣守卫

The scheduled task "多游戏夜间优化" runs every night, hourly from 22:47 to 05:47 Brisbane time (UTC+10), until 2027-01-27. Each run works on **one** game, picked from the table below by the current Brisbane hour. Each run is a fresh session. Brisbane GTA has its own autopilot (see ShadowBlade/brisbane-src/AUTOPILOT.md); do not touch it.

| Hour | Game | Repo / source | Build | Deploy |
|---|---|---|---|---|
| 22, 01, 04 | 影刃 ShadowBlade | ShadowBlade `blade-src/` | `npm ci && python3 build.py` → `dist/index.html` | copy to repo root `index.html`; bump `sw.js` `shadowblade-vN` |
| 23, 02, 05 | 灰烬港区 AshenHarbor | AshenHarbor `index.html` (single file is the source) | none | edit in place; bump `sw.js` `ashen-vN` |
| 00, 03 | 星垣守卫 tower defense | fulu-yexing `shouwei-src/` | `python3 build.py` → `dist/index.html` | copy to `shouwei/index.html`; bump `shouwei/sw.js` `xingyuan-vN` |

## What to improve (the owner's priorities)
- Phone first: it must feel good on an iPhone in landscape. Big enough touch targets, nothing overlapping, no flashing/strobing screens, steady frame rate, low battery drain.
- High quality: more realistic visuals, satisfying hit feel, clear goals, soft (not harsh) sound.
- 影刃: open-world mode (world.js) content, boss depth, schools (流派), story.
- 灰烬港区: FPS on phones, readability, enemy AI, maps, guns.
- 星垣守卫: deployment UX on touch, readability of the battlefield, balance so every stage can be finished.
Pick ONE clear improvement per run (or a few small bug fixes). Read the last ~10 entries of that game's `AUTOPILOT_LOG.md` first so you don't repeat or undo work.

## Gates (all must pass, otherwise do not deploy; only write the log)
1. The build succeeds; `node --check` on the extracted inline script passes.
2. That game's tests pass with no `pageerror`:
   - 影刃: `tests/sbfull.py` (3 phone sizes, all modes; no button overlap), `tests/sbprog.py` (full open-world progression), `tests/sbfix.py`.
   - 灰烬港区: serve the folder with `python3 -m http.server 8765` in the background, then `tests/ah.py` (landscape + portrait), `tests/ah4.py` (draw calls / triangles must not rise > 15%).
   - 星垣守卫: `tests/t.py` (a full stage must end), `tests/tdtouch.py` + `tests/tdtap.py` (touch drag and tap-to-deploy on 3 phone sizes), `tests/tdhint.py` (in-battle hints must not cover the map; RESULT 0 failures), `tests/tdskill.py` (deployed cards are skill buttons: panel beside the rail, tap-to-cast; RESULT 0 failures), `tests/tdname.py` (skill-name chips never overlap each other or wave badges, stay inside the map; RESULT 0 failures), `tests/tddrag.py` (drag-to-deploy on touch: ghost lifted above the finger and on screen, off-centre finger snaps to the nearest valid tile, invalid tile shows a red label and deploys nothing, dragging back to the rail cancels; RESULT 0 failures), `tests/tdleak.py` (leak warning: unblocked enemies within 3 tiles of the exit get a red ring + "!", the exit shows a "⚠ N" badge inside the map that never covers wave badges or skill-name chips, blocked enemies are not flagged, a leak bumps the ❤ pill; RESULT 0 failures), `tests/tdroute.py` (wave route preview: during each wave warning a flowing band follows the exact path from that wave's spawn to an exit, enemies stay on it, it fades after spawning; going to the background auto-pauses; RESULT 0 failures), `tests/tdstage.py` (stage select: each chapter one row of 6 on landscape phones incl. rotated portrait, cards ≥44px and never overlap or clip, the next stage is highlighted and scrolled into view, tapping a locked stage shows a toast and starts nothing; RESULT 0 failures), `tests/tdhero.py` (hero detail: tapping any hero on the 角色 tab opens a detail card at once, fully on screen on 3 phone sizes + tablet, buttons ≥44px and never overlapping, actions visible without scrolling; level-up, ‹ › and swipe browsing, locked heroes show 去祈愿, ✕/backdrop close, 编队 tab still toggles; RESULT 0 failures), `tests/tdwish.py` (wish page: banner + both pull buttons visible without scrolling on 3 phone sizes + tablet, buttons ≥44px and never overlapping, banner text not clipped, UP chips switch; pull results and buttons fully on screen, tap blank skips the reveal, 再抽 pulls again, short of 星砂 shows "差 N" and opens nothing; RESULT 0 failures), `tests/tdres.py` (battle result card: win/lose card fully on screen on 3 phone sizes + tablet with no scrolling or clipped text, stars match the ★/★★/★★★ conditions, per-hero battle stats with one MVP, defeat shows kill progress + tips + 升级角色, buttons ≥44px never overlapping, 下一关/再来一次/升级角色/返回 work by touch; RESULT 0 failures), `tests/tdsquad.py` (squad page: 8 slots + composition check + 一键编队 + class filters all on screen on 3 phone sizes + tablet, buttons ≥40px never overlapping; tap card adds, tap slot removes, full-8 and last-1 show a toast and change nothing, filter shows only that class, auto squad has ≥2 ground + a medic, list scroll kept, 去祈愿 opens wish, battle bar equals squad; RESULT 0 failures), `tests/tdenemy.py` (enemy info card: tapping an enemy opens a card with name, live HP, attack/defence/speed, traits, counter tips and status; fully on screen on 3 phone sizes + tablet, never covers its enemy, the HUD or the card rail, moves away if the enemy walks under it, ✕ ≥44px; ✕ / same enemy / empty ground close it, closes when the enemy dies, tap-to-deploy mode never opens it, tapping a unit still opens the unit panel, every enemy type incl. bosses fits; RESULT 0 failures). Optional balance check: `tests/tdbal.py` (a bot plays every stage; every stage should be winnable at sensible levels).
3. Take screenshots at phone size and look at them yourself with Read; the change must visibly look better or work better.
Tests use `/usr/bin/google-chrome` (if missing: `pip install playwright --break-system-packages && python3 -m playwright install chromium` and change executable_path).

## Rules
- Only GitHub and npm/pip are reachable. Do not try to get around blocked sites. Do not add GitHub Actions workflows.
- New assets only with a clear licence (CC0 / CC-BY / MIT / OFL / public domain); credit CC-BY in the game's credits.
- Never force-push. `git pull --rebase` before pushing; if it conflicts, abort and only log.
- Append one entry to that game's `AUTOPILOT_LOG.md`: time, change (or why nothing shipped), sw version.

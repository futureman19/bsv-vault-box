from pathlib import Path
from playwright.sync_api import sync_playwright
import json
R=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge');p=b.new_page(reduced_motion='reduce',offline=True);p.goto((R/'north-korea-v2.html').as_uri());p.wait_for_function('pilot.ready');p.evaluate('window.samples=[];requestAnimationFrame(function tick(){samples.push(pilot.progress);requestAnimationFrame(tick)})');p.locator('#open').click();p.wait_for_function('samples.includes(1)');p.locator('#reset').click();p.wait_for_function('samples.at(-1)===0');frames=p.evaluate('samples');assert set(frames)=={0,1};b.close()
(R/'snap-check.json').write_text(json.dumps({'sampled_render_frames':frames,'observed_only_endpoints':True}))

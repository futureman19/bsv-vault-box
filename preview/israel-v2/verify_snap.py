from pathlib import Path
from playwright.sync_api import sync_playwright
import json
R=Path(__file__).resolve().parent
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge');p=b.new_page(reduced_motion='reduce');p.context.set_offline(True);p.goto((R/'israel-v2.html').as_uri());p.wait_for_function('pilot.ready');p.evaluate('window.states=[];requestAnimationFrame(function sample(){states.push(pilot.progress);requestAnimationFrame(sample)})');p.locator('#open').click();p.wait_for_function('states.includes(1)');p.locator('#reset').click();p.wait_for_function('states.indexOf(0,states.indexOf(1))>=0');seen=p.evaluate('states');assert set(seen)=={0,1};(R/'snap-check.json').write_text(json.dumps(seen));b.close()

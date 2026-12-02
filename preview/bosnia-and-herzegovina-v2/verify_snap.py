from pathlib import Path
from playwright.sync_api import sync_playwright
import json
R=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge'); c=b.new_context(offline=True,reduced_motion='reduce');p=c.new_page();p.goto((R/'bosnia-and-herzegovina-v2.html').as_uri());p.wait_for_function('pilot.ready');assert 'bosnia and herzegovina' in p.locator('canvas').get_attribute('aria-label').lower();p.evaluate('window.samples=[];function capture(){samples.push(pilot.progress);requestAnimationFrame(capture)};capture()');p.locator('#open').click();p.wait_for_function('samples.includes(1)');p.locator('#reset').click();p.wait_for_function('samples.includes(1)&&samples.at(-1)===0');v=p.evaluate('samples');assert set(v)=={0,1},v;c.close();b.close();(R/'snap-check.json').write_text(json.dumps(dict(progress_by_frame=v,only_endpoints=True)))

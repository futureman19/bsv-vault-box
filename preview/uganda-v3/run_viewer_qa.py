"""Offline build and QA only; run after authoring from this folder. No downloads."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os, sys, shutil, hashlib, json, subprocess
R=Path(__file__).resolve().parent
sha=lambda name:hashlib.sha256((R/name).read_bytes()).hexdigest()
assets=['uganda.blend','uganda.glb','poster.png','viewer.bundle.js'];before={n:sha(n) for n in assets}
blender=os.environ.get('BLENDER') or shutil.which('blender') or 'C:/Users/futur/tools/blender-5.2.1/blender.exe';node=shutil.which('node.exe') or shutil.which('node');assert node
B=[blender,'-b','-t','2','--factory-startup','--python-exit-code','1','-P'];P=[sys.executable];jobs={'build':P+['build.py'],'motion':[node,'--test','--test-reporter=tap','tests.mjs'],'source':B+['verify_source.py'],'parity':B+['verify_parity.py'],'reexport':B+['verify_reexport.py'],'browser':P+['verify_browser.py'],'extended':P+['verify_extended.py']}
def run(k):
 with (R/(k+'-output.txt')).open('wb') as log:return subprocess.run(jobs[k],cwd=R,stdout=log,stderr=subprocess.STDOUT).returncode
codes={'build':run('build')}
with ThreadPoolExecutor(2) as pool:
 group=['source','motion','parity','reexport'];codes.update(zip(group,pool.map(run,group)))
if codes['build']==0:
 for k in ['browser','extended']:codes[k]=run(k)
after={n:sha(n) for n in assets};result={'input_sha256':before,'inputs_unchanged':before==after,'exit_codes':codes,'html_bytes':(R/'uganda-v3.html').stat().st_size if (R/'uganda-v3.html').exists() else None};(R/'viewer-qa.json').write_text(json.dumps(result,indent=2));print(result);sys.exit(0 if before==after and set(codes)==set(jobs) and not any(codes.values()) else 1)

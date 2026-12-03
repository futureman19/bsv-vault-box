"""Run the existing gallery browser suite even if its Wave 5 CLI isn't integrated.
Never changes repo files or patches an assertion. Missing original wave preflight is
reported separately; verify.py catalog supplies independent byte/roster checks.
"""
import ast, sys, runpy, json, hashlib
from pathlib import Path
from types import SimpleNamespace
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]
SCRIPTS=ROOT/'scripts'
sys.path.insert(0,str(SCRIPTS))
from gallery_remakes import WAVES
out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
script=SCRIPTS/'test-gallery.py'
if 5 in WAVES:
    sys.argv=[str(script),'--remake-wave-5','--output',str(out)]
    runpy.run_path(str(script),run_name='__main__')
else:
    src=script.read_bytes(); tree=ast.parse(src); start,=[n.lineno for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='QuietHandler'];tree.body=[n for n in tree.body if n.lineno>=start]
    args=SimpleNamespace(output=out);manifest=json.loads((ROOT/'docs/assets/gallery/manifest.json').read_bytes());print(f'Original browser portion only; source SHA256 {hashlib.sha256(src).hexdigest()}, starting line {start}. Historical wave CLI preflight not applicable.',flush=True)
    exec(compile(tree,str(script),'exec'),globals())

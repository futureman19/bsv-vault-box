"""Apply the owner's bounded Wave 5 editorial handoff. Run from repository root."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

BASE = '475433996a7aa89b5c73f1275b43c731824494a1'
REF = '2faf1ec376c51b7def25656d7f9c6c7a9dd1800c'
HELD = Path('scripts/gallery-stories/held')
PUBLIC = Path('docs/assets/gallery/stories.json')


def blob(ref, path):
    return subprocess.check_output(['git', 'show', f'{ref}:{Path(path).as_posix()}'])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(manager):
    original = json.loads(blob(BASE, HELD / 'stories.json'))
    catalog = json.loads(PUBLIC.read_bytes())
    previous = json.loads(blob(BASE, PUBLIC))
    assert catalog.keys() == previous.keys()
    assert all(catalog[s] == previous[s] for s in previous if s not in original)
    ledger = {r['id']: r for r in json.loads(blob(REF, 'evidence/remake-wave-5/model-ledger.json'))}
    assert ledger.keys() == original.keys() and len(original) == 10
    direction = (manager / 'story-direction.md').read_bytes()
    assert sha(direction) == '1f83b9bb84821902b9a5485531a7cc9200c1dd3e50130e34d549c716be974622'
    copy = {n.lower().replace(' ', '-'): (t, s) for n, t, s in re.findall(r'^### (.+?) — (.+)\n([^\n]+)', direction.decode().replace('\r\n', '\n'), re.M)}
    assert copy.keys() == original.keys()
    for slug, row in original.items():
        p = row['provenance']; manager_bytes = (manager / f'{slug}.md').read_bytes()
        brief = blob(REF, p['brief_path'])
        if slug == 'eswatini':
            assert sha(manager_bytes) == 'cd091b8e508ea555494de2385f0431f3e99db0832c539b019c07f8f9173ea722'
            p['editorial_brief_sha256'] = sha(manager_bytes)
        else:
            assert manager_bytes == brief and copy[slug] == (row['title'], row['narrative'])
        p.update(commit=REF, brief_sha256=sha(brief))
        assert p['model_path'] == ledger[slug]['glb']['path']
        row.update(title=copy[slug][0], narrative=copy[slug][1], model_sha256=ledger[slug]['glb']['sha256'])
        catalog[slug] = row
    (HELD / 'eswatini.md').write_bytes((manager / 'eswatini.md').read_bytes())
    (HELD / 'story-direction.md').write_bytes(direction)
    for path, obj in [(HELD / 'stories.json', original), (PUBLIC, catalog)]:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manager', type=Path)
    main(parser.parse_args().manager)

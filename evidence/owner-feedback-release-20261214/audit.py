"""Compare the complete worktree to the release base, including untracked evidence."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'scripts'))
from owner_feedback_release import BASE, EVIDENCE, GALLERY, digest, encode, original
from test_owner_feedback_release import docs_paths, IDS


def git(*args):
    return subprocess.check_output(['git', *args], cwd=root).decode().splitlines()


def baseline_hashes(paths):
    result = {}
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=root,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for path in sorted(paths):
            proc.stdin.write(f'{BASE}:{path}\n'.encode())
            proc.stdin.flush()
            oid, kind, size = proc.stdout.readline().split()
            assert kind == b'blob', path
            result[path] = digest(proc.stdout.read(int(size)))
            assert proc.stdout.read(1) == b'\n'
        proc.stdin.close()
    assert not proc.returncode
    return result


def audit():
    docs = docs_paths()
    scripts = {'scripts/'+s for s in ['owner_feedback_release.py', 'test_owner_feedback_release.py', 'test-gallery.py']}
    samples = ['australia', 'pacific-ocean', 'qatar', 'egypt', 'laos', 'kenya', 'china']
    evidence = {EVIDENCE + f'{stage}/{slug}{kind}-{width}.png' for slug in samples
                for stage in ('before', 'after') for width in (390, 1440) for kind in ('', '-cover')}
    evidence.update(EVIDENCE + 'gallery/' + f'{group}-{width}.png'
                    for group in ('cards', 'dialog', 'gallery', 'homepage', 'iceland-dialog', 'showcase', 'usa-dialog')
                    for width in ([1440, 1024, 768, 390, 320] if group in ('homepage', 'showcase') else [1440, 390]))
    evidence.update(EVIDENCE + p for p in ['capture.py', 'audit.py', 'design-notes.json', 'gallery/results.json', 'checks.json'])
    report = EVIDENCE + 'allowlist.json'
    expected = docs | scripts | evidence
    actual = set(git('diff', '--name-only', '--no-renames', BASE)) | set(git('ls-files', '--others', '--exclude-standard'))
    assert actual - {report} == expected, actual.symmetric_difference(expected | {report})
    old_manifest = json.loads(original(GALLERY + 'manifest.json'))
    old_models = json.loads(original(GALLERY + 'models/index.json'))
    untouched = set()
    for e in old_manifest['entries']:
        if e['id'] not in IDS:
            untouched.update('docs/'+e[k]['src'] for k in ('thumbnail', 'image', 'image4k'))
            untouched.update('docs/'+old_models[e['id']][k] for k in ('src', 'poster'))
    before = baseline_hashes(docs | untouched | {'scripts/test-gallery.py'})
    for path in untouched:
        assert digest((root/path).read_bytes()) == before[path], path
    records = {}
    for path in sorted(expected):
        target = root/path
        now = digest(target.read_bytes()) if target.exists() else None
        assert now != before.get(path), path
        assert (now is None) == path.endswith('-4k.webp'), path
        records[path] = {'before': before.get(path), 'after': now}
    result = dict(base=BASE, hash='SHA-256', docs=len(docs), scripts=len(scripts),
                  evidenceIncludingReport=len(evidence)+1, unchangedAssets=len(untouched),
                  unchangedAssetListDigest=digest(encode({k: before[k] for k in sorted(untouched)})),
                  selfExcludedFromHashes=report, paths=records)
    (root / report).write_bytes(encode(result))
    print('PASS', len(expected)+1, 'paths including report;', len(untouched), 'unchanged assets;',
          'docs release pin:', digest(encode({k: records[k]['after'] for k in sorted(docs)})))


if __name__ == '__main__':
    audit()

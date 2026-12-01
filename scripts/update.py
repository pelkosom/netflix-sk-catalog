#!/usr/bin/env python3
"""Weekly catalog refresh: re-scrape ČSFD VOD listings (films + series),
rebuild data.json + inline data in index.html, commit and push.

Safety: aborts (no commit) if either collection shrinks by >15 % vs current
data, so a blocked/failed scrape never wipes the live catalog.
"""
import json, os, re, subprocess, sys, time, shutil
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get('CAT_CACHE', Path.home() / '.cache/netflix-sk-catalog'))
DETAIL_TTL = 7 * 86400  # detail pages re-fetched weekly so ratings refresh
LISTING = re.compile(r'^(netflix|hbo-max|sky-showtime)-\d+$')
PUSH_ENV = dict(os.environ, GIT_SSH_COMMAND=os.environ.get(
    'GIT_SSH_COMMAND',
    'ssh -o BatchMode=yes -o IdentitiesOnly=yes -i ' + str(Path.home() / '.ssh/id_ed25519_deploy')))


def log(*a):
    print(time.strftime('%F %T'), *a, flush=True)


def prune_cache():
    now = time.time()
    for sub in ('films', 'series'):
        d = CACHE / sub
        if not d.exists():
            continue
        for f in d.iterdir():
            # listings always re-fetched (new titles), detail pages after TTL
            if LISTING.match(f.name) or now - f.stat().st_mtime > DETAIL_TTL:
                f.unlink()


def run(cmd, **kw):
    log('$', ' '.join(map(str, cmd)))
    subprocess.run(cmd, check=True, cwd=ROOT, **kw)


def main():
    dry = '--dry-run' in sys.argv
    git = lambda *a: run(['git', *a], env=PUSH_ENV)
    git('pull', '-q', '--ff-only', 'origin', 'master')
    prune_cache()
    films_out, series_out = CACHE / 'films.json', CACHE / 'series.json'
    env = dict(os.environ, CAT_CACHE=str(CACHE), CAT_FILMS_OUT=str(films_out), CAT_SERIES_OUT=str(series_out))
    for p in (films_out, series_out):
        p.unlink(missing_ok=True)
    run([sys.executable, 'scripts/collect_films.py', '1', '171'], env=env)
    run([sys.executable, 'scripts/collect_series.py'], env=env)

    old = json.loads((ROOT / 'data.json').read_text())
    films = json.loads(films_out.read_text())
    series = json.loads(series_out.read_text())
    for x in series:
        x['type'] = 'serial'
    # keep manual corrections: urls nulled by hand stay null
    nulled = {(x['platform'], x['csfd']) for x in old if x.get('url') is None}
    for x in films + series:
        if (x['platform'], x['csfd']) in nulled:
            x['url'] = None
    oc = Counter(x['type'] for x in old)
    for t, new in (('film', films), ('serial', series)):
        if len(new) < 0.85 * oc[t]:
            sys.exit(f'ABORT: {t} {len(new)} < 85% of {oc[t]} – scrape likely blocked')
    rows = sorted(films + series, key=lambda x: (-x['rating'], (x['title'] or '').casefold(), x['platform']))
    oldkeys = {(x['platform'], x['csfd']) for x in old}
    added = [x for x in rows if (x['platform'], x['csfd']) not in oldkeys]
    log('films', len(films), 'series', len(series), 'new', len(added))

    H = ROOT / 'index.html'
    s = H.read_text()
    m = re.search(r'(const data\s*=\s*)(\[[^\n]*\]);', s)
    assert m
    payload = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    s = s[:m.start(2)] + payload + s[m.end(2):]
    assert json.loads(re.search(r'const data\s*=\s*(\[[^\n]*\]);', s)[1]) == rows
    js = CACHE / 'check.js'
    js.write_text(re.search(r'<script>(.*?)</script>', s, re.S)[1])
    if shutil.which('node'):
        run(['node', '--check', str(js)])
    if dry:
        log('dry-run, not writing')
        return
    (ROOT / 'data.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    H.write_text(s)
    if not subprocess.run(['git', 'diff', '--quiet'], cwd=ROOT).returncode:
        log('no changes')
        return
    git('commit', '-qam', f'chore(data): weekly refresh ({len(rows)} titles, {len(added)} new)')
    git('push', '-q', 'origin', 'HEAD:master')
    log('pushed; new titles:', ', '.join(f"{x['title']} ({x['platform']})" for x in added[:30]))


if __name__ == '__main__':
    main()

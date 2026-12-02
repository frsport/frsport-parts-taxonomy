#!/usr/bin/env python3
"""Apply review-once outbox actions to GitHub using `gh` (needs a gh login or GH_TOKEN with issues + pull requests + contents write
on the repo). Safe to re-run: every action checks first. Never merges, never force-pushes, never touches main.
Usage: python3 apply_outbox.py --outbox DIR [--repo owner/name] [--dry-run]
Copy the outbox from the box first if you run this on another machine (the folder holds plain JSON files)."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile

COLORS = {'proposal': '0e8a16', 'panel:approved': '2da44e', 'panel:rejected': 'cf222e', 'panel:needs-info': 'fbca04', 'panel:error': '6e7781', 'panel:recheck': 'd4c5f9'}
ap = argparse.ArgumentParser(); ap.add_argument('--outbox', required=True); ap.add_argument('--repo', default='frsport/frsport-parts-taxonomy'); ap.add_argument('--dry-run', action='store_true')
A = ap.parse_args(); REPO = A.repo
OB = pathlib.Path(A.outbox); DONE = OB / 'done'; DONE.mkdir(exist_ok=True)

def gh(*a, input=None, check=True):
    r = subprocess.run(['gh', *a], capture_output=True, text=True, input=input)
    if check and r.returncode: raise RuntimeError(f"gh {' '.join(a[:3])}: {r.stderr.strip()[:300]}")
    return r

def api(method, path, body=None, check=True):
    r = gh('api', '-X', method, path, '--input', '-', input=json.dumps(body or {}), check=check)
    return json.loads(r.stdout) if r.stdout.strip() else {}

def ensure_labels(names):
    for n in names:
        api('POST', f'repos/{REPO}/labels', {'name': n, 'color': COLORS.get(n, 'ededed')}, check=False)  # 422 when it exists

def do_create_issue(a):
    marker = f"\"id\": \"{a['proposal_id']}\""
    for st in ('open', 'closed'):
        for it in json.loads(gh('api', f'repos/{REPO}/issues?labels=proposal&state={st}&per_page=100').stdout):
            if a['proposal_id'] in (it.get('body') or '') and 'taxonomy-proposal' in (it.get('body') or ''): return f"exists #{it['number']}"
    ensure_labels(a['labels'])
    j = api('POST', f'repos/{REPO}/issues', {'title': a['title'], 'body': a['body'], 'labels': a['labels']})
    return f"created #{j['number']} {j['html_url']}"

def do_comment(a, aid):
    tag = f'<!-- action:{aid} -->'
    for c in json.loads(gh('api', f"repos/{REPO}/issues/{a['number']}/comments?per_page=100").stdout):
        if tag in c['body']: return 'already commented'
    api('POST', f"repos/{REPO}/issues/{a['number']}/comments", {'body': a['body'] + '\n' + tag})
    return 'commented'

def do_label(a):
    ensure_labels(a['add'])
    if a['add']: api('POST', f"repos/{REPO}/issues/{a['number']}/labels", {'labels': a['add']})
    for l in a['remove']:
        gh('api', '-X', 'DELETE', f"repos/{REPO}/issues/{a['number']}/labels/{l.replace(':', '%3A')}", check=False)
    return 'labeled ' + ','.join(a['add'])

def do_create_pr(a):
    ex = json.loads(gh('pr', 'list', '-R', REPO, '--head', a['branch'], '--state', 'all', '--json', 'number,url').stdout or '[]')
    if ex: return f"exists {ex[0]['url']}"
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='outbox-pr-'))
    try:
        gh('repo', 'clone', REPO, str(tmp / 'r'), '--', '--depth', '50', '-q')
        r = tmp / 'r'; g = lambda *x, check=True: subprocess.run(['git', '-C', str(r), *x], capture_output=True, text=True, check=False)
        if g('checkout', '-q', '-b', a['branch']).returncode: raise RuntimeError('checkout failed')
        (tmp / 'p.diff').write_text(a['patch'])
        ap_ = g('apply', '--index', str(tmp / 'p.diff'))
        if ap_.returncode:
            ap_ = g('apply', '--3way', '--index', str(tmp / 'p.diff'))
            if ap_.returncode: raise RuntimeError('patch no longer applies to main (data changed); re-run review-once after clearing the outbox: ' + ap_.stderr[:200])
        c = g('-c', 'user.name=FR SPORT Review Panel', '-c', 'user.email=noreply@frsport.com', 'commit', '-q', '-m', a['title'] + f"\n\nCloses #{a['issue']}")
        if c.returncode: raise RuntimeError('commit failed ' + c.stderr[:200])
        env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
        p = subprocess.run(['git', '-C', str(r), '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential', 'push', '-q', 'origin', a['branch']], capture_output=True, text=True, env=env)
        if p.returncode: raise RuntimeError('push failed: ' + p.stderr[-300:])
        ensure_labels(a['labels'])
        args = ['pr', 'create', '-R', REPO, '--head', a['branch'], '--base', a['base'], '--title', a['title'], '--body', a['body']]
        for l in a['labels']: args += ['--label', l]
        return 'opened ' + gh(*args).stdout.strip()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

n = 0
for f in sorted(OB.glob('*.json')):
    a = json.loads(f.read_text()); aid = hashlib.sha256(f.name.encode()).hexdigest()[:12]
    if A.dry_run: print('would apply', f.name, a['type']); continue
    try:
        res = {'create_issue': do_create_issue, 'comment': lambda x: do_comment(x, aid), 'label': do_label, 'create_pr': do_create_pr}[a['type']](a)
        print(f'{f.name}: {res}'); f.rename(DONE / f.name); (DONE / (f.name + '.result')).write_text(res); n += 1
    except Exception as e:
        print(f'{f.name}: FAILED {e}', file=sys.stderr)
print(f'applied {n} action(s)')

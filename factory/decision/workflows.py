"""Compares two versions of a workflow file, and reads what the facts need from git (used by facts.py).

`compare_workflow` returns words; facts.py turns them into facts (WORKFLOW_WORDS there). What cannot be read counts as a
gain of power, so it reaches the developer.
"""
import json, re, subprocess

try:
    import yaml
except ImportError:  # fail closed: without a YAML reader no workflow change can be proven harmless
    yaml = None

WORKFLOW = re.compile(r'^\.github/workflows/[^/]+\.ya?ml$')
SECRET = re.compile(r'secrets\.([A-Za-z0-9_-]+)|secrets\s*:\s*inherit', re.I)   # GitHub ignores case here
GITHUB_OWNED = ('actions/', 'github/')
PINNED = re.compile(r'^[0-9a-f]{40}$')
LEVEL = {'none': 0, 'read': 1, 'write': 2}
SCOPES = ['actions', 'attestations', 'checks', 'contents', 'deployments', 'discussions', 'id-token', 'issues',
          'models', 'packages', 'pages', 'pull-requests', 'repository-projects', 'security-events', 'statuses']
DESTRUCTIVE_SQL = re.compile(r'\b(drop\s+(table|column|index|view)|delete\s+from|truncate|rename\s+(to|column)|alter\s+table\s+\S+\s+drop)\b', re.I)


class Repo:
    def __init__(self, git_dir):
        self.dir = git_dir

    def git(self, *args):
        return subprocess.run(['git', '-C', self.dir, *args], capture_output=True, text=True, check=True).stdout

    def show(self, rev, path):
        r = subprocess.run(['git', '-C', self.dir, 'show', f'{rev}:{path}'], capture_output=True)
        return r.stdout.decode('utf-8', 'replace') if r.returncode == 0 else None


def glob_re(pattern):
    """Glob with ** (any depth) and * (one path segment)."""
    out, i = '', 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out += '(?:.*/)?'; i += 3
        elif pattern.startswith('**', i):
            out += '.*'; i += 2
        elif pattern[i] == '*':
            out += '[^/]*'; i += 1
        elif pattern[i] == '?':
            out += '[^/]'; i += 1
        else:
            out += re.escape(pattern[i]); i += 1
    return re.compile(out + r'\Z', re.S)   # a file name may hold a line break


# ---------- workflows ----------

def perms(value):
    """Permissions as {scope: level}. A missing block means the repository default: count it as write-all."""
    if value is None or value == 'write-all':
        return {s: 2 for s in SCOPES}
    if value == 'read-all':
        return {s: 1 for s in SCOPES}
    if value == {} :
        return {s: 0 for s in SCOPES}
    if isinstance(value, dict):
        out = {s: 0 for s in SCOPES}
        for k, v in value.items():
            out[str(k)] = LEVEL.get(str(v), 2)
        return out
    raise ValueError(f'unknown permissions value {value!r}')


def triggers(wf):
    return wf.get('on', wf.get(True))   # PyYAML reads the key `on` as True


def is_check(wf):
    t = triggers(wf)
    names = [t] if isinstance(t, str) else list(t or [])
    return any(n in ('pull_request', 'pull_request_target', 'push', 'merge_group') for n in names)


def jobs(wf):
    j = wf.get('jobs') or {}
    if not isinstance(j, dict):
        raise ValueError('jobs is not a mapping')
    return j


def dump(x):
    return json.dumps(x, sort_keys=True, default=str)


def tidy(text):
    """GitHub also reads `secrets . NAME`. Only inside expressions, so that prose in a comment is no secret."""
    return re.sub(r'\$\{\{.*?\}\}', lambda m: re.sub(r'\s*\.\s*', '.', m.group(0)), text, flags=re.S)


def holds_power(wf, job):
    """A job holds power if it can read a secret or write to the repository."""
    text = dump(job) + dump(wf.get('env') or {})
    if SECRET.search(tidy(text)):
        return True
    p = perms(job.get('permissions', wf.get('permissions')))
    return any(v >= 2 for v in p.values())


def steps(job):
    s = job.get('steps') or []
    if not isinstance(s, list):
        raise ValueError('steps is not a list')
    return [x for x in s if isinstance(x, dict)]


def action_refs(wf):
    out = []
    for jid, job in jobs(wf).items():
        if isinstance(job, dict) and isinstance(job.get('uses'), str):
            out.append(job['uses'])
        for st in steps(job) if isinstance(job, dict) else []:
            if isinstance(st.get('uses'), str):
                out.append(st['uses'])
    return out


def split_ref(uses):
    name, _, ref = uses.partition('@')
    return name, ref


def only_action_versions(old_text, new_text):
    """True if two workflow texts differ only in the version after '@' on `uses:` lines (and its comment)."""
    if old_text is None or new_text is None:
        return False
    norm = lambda t: re.sub(r'^(\s*(?:-\s+)?uses:\s*[^@\s]+)@\S+(?:\s+#.*)?$', r'\1', t, flags=re.M)
    return old_text != new_text and norm(old_text) == norm(new_text)


def compare_workflow(path, old_text, new_text):
    """Returns (gains, weakened, notes) for one workflow file."""
    gains, weak, notes = [], [], []
    if yaml is None:
        return [f'{path}: no YAML reader, cannot prove the change harmless'], [], []
    try:
        old = yaml.safe_load(old_text) if old_text is not None else None
        new = yaml.safe_load(new_text) if new_text is not None else None
    except yaml.YAMLError:
        return [f'{path}: cannot be read as YAML'], [], []
    if new is None and old is not None:
        return ([], [f'{path}: check workflow removed'], []) if isinstance(old, dict) and is_check(old) else ([], [], [f'{path}: workflow removed'])
    if not isinstance(new, dict) or (old is not None and not isinstance(old, dict)):
        return [f'{path}: not a workflow mapping'], [], []

    new_jobs = jobs(new)
    if old is None:
        powered = [j for j, job in new_jobs.items() if isinstance(job, dict) and holds_power(new, job)]
        if powered:
            gains.append(f'{path}: new workflow with secrets or write access (jobs {", ".join(powered)})')
        else:
            notes.append(f'{path}: new workflow without secrets or write access')
        for uses in action_refs(new):
            name, _ = split_ref(uses)
            if not name.startswith('./') and not name.startswith(GITHUB_OWNED):
                gains.append(f'{path}: third-party action {name}')
        return gains, weak, notes

    old_jobs = jobs(old)
    if dump(triggers(old)) != dump(triggers(new)):
        moved = schedule_moved(old, new, old_text, new_text)
        if moved:
            notes.append(f'{path}: {moved}')
        else:
            gains.append(f'{path}: triggers changed')

    named = lambda text, parsed: {re.sub(r'\s', '', m.group(0)).lower() for m in SECRET.finditer(tidy(text + str(parsed)))}
    for s in sorted(named(new_text, new) - named(old_text, old)):
        gains.append(f'{path}: new secret reference {s}')

    old_actions = {split_ref(u)[0]: split_ref(u)[1] for u in action_refs(old)}
    for uses in action_refs(new):
        name, ref = split_ref(uses)
        if name.startswith('./'):
            continue
        if name not in old_actions:
            if not name.startswith(GITHUB_OWNED):
                gains.append(f'{path}: new third-party action {name}')
        elif PINNED.match(old_actions[name]) and not PINNED.match(ref):
            gains.append(f'{path}: action {name} is no longer pinned to a commit')

    check = is_check(old)   # only a workflow that runs on pull requests or pushes is a check that can be weakened
    for jid in old_jobs:
        if jid not in new_jobs and check:
            weak.append(f'{path}: job {jid} removed')
    for jid, job in new_jobs.items():
        if not isinstance(job, dict):
            gains.append(f'{path}: job {jid} cannot be read'); continue
        np_ = perms(job.get('permissions', new.get('permissions')))
        if jid not in old_jobs:
            if holds_power(new, job):
                gains.append(f'{path}: new job {jid} with secrets or write access')
            continue
        ojob = old_jobs[jid]
        if not isinstance(ojob, dict):
            gains.append(f'{path}: job {jid} cannot be read'); continue
        op = perms(ojob.get('permissions', old.get('permissions')))
        wider = sorted(s for s in np_ if np_[s] > op.get(s, 0))
        if wider:
            gains.append(f'{path}: job {jid} gets wider permissions ({", ".join(wider)})')
        if check and dump(ojob.get('if')) != dump(job.get('if')):
            weak.append(f'{path}: condition of job {jid} changed')
        if check and job.get('continue-on-error') and not ojob.get('continue-on-error'):
            weak.append(f'{path}: job {jid} may now fail without failing the check')
        os_, ns = steps(ojob), steps(job)
        if check and len(ns) < len(os_):
            weak.append(f'{path}: job {jid} lost {len(os_) - len(ns)} step(s)')
        old_ifs = {dump(s.get('if')) for s in os_}
        for st in ns:
            if check and 'if' in st and dump(st['if']) not in old_ifs:
                weak.append(f'{path}: job {jid} has a new step condition')
                break
        if check and any(st.get('continue-on-error') for st in ns) and not any(st.get('continue-on-error') for st in os_):
            weak.append(f'{path}: a step of job {jid} may now fail without failing the check')
    return gains, weak, notes


CRON_REF = re.compile(r"""github\.event\.schedule\s*[!=]=\s*['"]([^'"]+)['"]|['"]([^'"]+)['"]\s*[!=]=\s*github\.event\.schedule""")


def cron_field(text, lo, hi):
    """The values one cron field allows, or None when this script does not understand it."""
    out = set()
    for part in text.split(','):
        m = re.fullmatch(r'(\*|\d+(?:-\d+)?)(?:/(\d+))?', part)
        if not m:
            return None
        rng, step = m.group(1), int(m.group(2) or 1)
        if rng == '*':
            a, b = lo, hi
        elif '-' in rng:
            a, b = map(int, rng.split('-'))
        else:
            a = b = int(rng)
            if m.group(2):
                b = hi
        if step < 1 or a < lo or b > hi or a > b:
            return None
        out.update(range(a, b + 1, step))
    return out


def runs_per_year(cron):
    """How many times a cron line fires in a non-leap year, or None if it cannot be read."""
    import datetime
    f = str(cron).split()
    if len(f) != 5:
        return None
    mins, hours, dom, mon, dow = (cron_field(f[0], 0, 59), cron_field(f[1], 0, 23), cron_field(f[2], 1, 31),
                                  cron_field(f[3], 1, 12), cron_field(f[4], 0, 7))
    if None in (mins, hours, dom, mon, dow):
        return None
    dow = {d % 7 for d in dow}
    day, n = datetime.date(2027, 1, 1), 0
    while day.year == 2027:
        wd = (day.weekday() + 1) % 7   # cron: 0 is Sunday
        restricted_dom, restricted_dow = f[2] != '*', f[4] != '*'
        if restricted_dom and restricted_dow:
            hit = day.day in dom or wd in dow
        else:
            hit = day.day in dom and wd in dow
        if hit and day.month in mon:
            n += len(mins) * len(hours)
        day += datetime.timedelta(days=1)
    return n


def schedule_moved(old, new, old_text, new_text):
    """A note when the only trigger change is new times for an existing schedule that runs no more often and
    whose `github.event.schedule` conditions still match; otherwise None (and the change goes to the developer)."""
    to, tn = triggers(old), triggers(new)
    if not isinstance(to, dict) or not isinstance(tn, dict) or set(to) != set(tn) or 'schedule' not in to:
        return None
    if any(dump(to[k]) != dump(tn[k]) for k in to if k != 'schedule'):
        return None
    def crons(t):
        sched = t.get('schedule')
        if not isinstance(sched, list) or not sched or not all(isinstance(x, dict) and set(x) == {'cron'} for x in sched):
            return None
        return [str(x['cron']) for x in sched]
    oc, nc = crons(to), crons(tn)
    if oc is None or nc is None:
        return None
    before, after = [runs_per_year(c) for c in oc], [runs_per_year(c) for c in nc]
    if None in before or None in after or sum(after) > sum(before):
        return None
    refs = lambda text: {a or b for a, b in CRON_REF.findall(text)}
    old_refs, new_refs = refs(old_text) & set(oc), refs(new_text)
    if 'github.event.schedule' in new_text and (not new_refs <= set(nc) or len(new_refs) < len(old_refs)):
        return None
    return f'schedule moved ({", ".join(oc)} -> {", ".join(nc)}), no more runs than before'


# ---------- libraries ----------

def dependencies(text):
    try:
        j = json.loads(text or '{}')
    except ValueError:
        return {}
    return {n: str(v) for k in ('dependencies', 'devDependencies', 'optionalDependencies', 'peerDependencies') for n, v in (j.get(k) or {}).items()}


def new_dependencies(old_text, new_text):
    return sorted(dependencies(new_text).keys() - dependencies(old_text).keys())


def moved_dependencies(old_text, new_text):
    """Libraries that already were there and now come from an address, a repository or another package instead of a version."""
    old = dependencies(old_text)
    return sorted(n for n, v in dependencies(new_text).items() if n in old and v != old[n] and re.search('[:/]', v))

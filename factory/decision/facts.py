#!/usr/bin/env python3
"""Step 1 of 3 of the decision mechanism (factory/decision.md): what does this change do?

Reads two commits through git, never runs anything from them, and returns plain facts. It holds no opinion about who
decides: that is policy.yaml, applied by decide.py. A fact is a dict:
  kind     one of KINDS
  path     the file it is about, or '' when it is about the whole pull request
  detail   words for people
  check    the file is, or is run by, a workflow that runs on pull requests or pushes
  secrets  the job involved reads a named secret; for code under .github/ also: the job may write to the repository
Anything that cannot be read becomes the fact `unreadable`, which the constitution sends to the developer.

workflows.py compares two versions of a workflow file; this file adds what else a change can do.
"""
import functools, json, pathlib, posixpath, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import workflows as W

ROOT = pathlib.Path(__file__).resolve().parents[2]
yaml = W.yaml
Repo = W.Repo

KINDS = {
    'file.changed': 'a file that is not a workflow changed',
    'workflow.changed': 'a workflow file changed',
    'workflow.versions-only': 'a workflow changed only in the versions of actions it already uses',
    'workflow.secret-added': 'a workflow starts reading a secret',
    'workflow.secret-any-form': 'a workflow reads all secrets at once, or a secret by a computed name',
    'workflow.permissions-wider': 'a job gets wider permissions',
    'workflow.trigger-changed': 'a workflow starts on other events',
    'workflow.manual-trigger-added': 'a read-only workflow can also be started by hand',
    'workflow.schedule-moved': 'a schedule moved and runs no more often',
    'workflow.schedule-frequent': 'a new workflow runs more than twice a day',
    'workflow.action-new-third-party': "a workflow starts using somebody else's action",
    'workflow.action-unpinned': 'an action is no longer pinned to a commit',
    'workflow.action-version': 'an action moved to another version',
    'action.sha-moved': "somebody else's pinned action moved to another commit",
    'action.composite-third-party': "a local action uses somebody else's action",
    'workflow.added-powered': 'a new workflow holds a secret or can write',
    'workflow.added-unpowered': 'a new workflow holds no secret and cannot write',
    'workflow.job-added-powered': 'a new job holds a secret or can write',
    'workflow.job-renamed': 'a job was renamed and is otherwise the same',
    'workflow.removed': 'a workflow that is not a check was removed',
    'workflow.runner-changed': 'a job moved to another machine',
    'workflow.step-changed': 'a command or a step of a job changed',
    'workflow.key-changed': 'a setting of a job or workflow changed',
    'check.removed': 'a check, or a job of a check, was removed',
    'check.condition-changed': 'the condition under which a check runs changed',
    'check.may-fail-silently': 'a check may fail without failing the pull request',
    'check.step-lost': 'a check has fewer steps',
    'check.step-added': 'a check has one more step',
    'check.config-changed': 'the configuration of a test, lint or scan tool changed',
    'automation.code-changed': 'code that a workflow runs changed',
    'tests.deleted': 'a test file was deleted',
    'dependency.added': 'a new library',
    'data.destructive-sql': 'a SQL file drops or deletes data',
    'ui.new-file-no-picture': 'a new screen file and no changed picture',
    'ui.screen-changed': 'a screen looks different',
    'size.large': 'a very large change',
    'policy.not-looser': 'the rule table changed and lets nothing more through',
    'policy.looser': 'the rule table changed and lets more through, or the constitution or their answers changed',
    'policy.mark-added': 'an answer with their signature was recorded',
    'label.gate': 'the pull request carries a gate label',
    'ai.owner-type': 'the reviewer names a decision that is theirs',
    'unreadable': 'something could not be read',
}

POLICY_FILE = 'factory/decision/policy.yaml'
CASES_FILE = 'factory/decision/cases.yaml'
LARGE_CHANGE = 1000        # added plus removed lines
FREQUENT_RUNS = 2 * 366    # a year

# Differences in these keys have their own facts, or do not matter.
JOB_KEYS_SEEN = {'name', 'timeout-minutes', 'steps', 'permissions', 'if', 'continue-on-error'}
WORKFLOW_KEYS_SEEN = {'name', 'on', True, 'jobs', 'permissions', 'concurrency', 'run-name'}   # PyYAML reads `on` as True

ANY_SECRET = re.compile(r'secrets\s*\[|secrets\.\*|\$\{\{(?:(?!\}\}).)*?(?<![\w.\'-])secrets(?![\w\'-]|\s*[.\[])', re.I | re.S)   # by a computed name, or all of them
NAMED_SECRET = re.compile(r'secrets\.(?!GITHUB_TOKEN\b)[A-Za-z0-9_-]+|secrets"?\s*:\s*"?inherit', re.I)
FILE_NAME = re.compile(r'\$?[\w.@/-]+\.(?:sh|py|mjs|cjs|js|ts|json|toml|ya?ml)\b')
SCRIPT = ('.sh', '.py', '.mjs', '.cjs')
CHECK_CONFIG = re.compile(r'(^|/)((vitest|vite|jest|playwright|eslint|prettier)\.config\.[cm]?[jt]s|tsconfig[\w.]*\.json'
                          r'|\.gitleaks\.toml|\.eslintrc[\w.]*|pytest\.ini)$')
TEST_FILE = re.compile(r'(\.(test|spec)\.[cm]?[jt]sx?|(^|/)test_[^/]+\.py)$')
SCREEN_FILE = re.compile(r'^(src/ui/.*\.tsx|src/App\.tsx|dashboard/src/.*\.tsx)$')
COMPOSITE_THIRD_PARTY = re.compile(r'uses:\s*[\'"]?(?!actions/|github/|\./)[\w.-]+/')
RUNS_BY_ITSELF = re.compile(r'(pre|post)\w|(install|prepare)$')   # npm starts these around the scripts a workflow names
PACKAGE_FILES = ('package.json', 'package-lock.json')
NOT_COUNTED = ('package-lock.json', '.lock', '.png', '.svg')

# The words of workflows.py, as facts. Words that match nothing here become `unreadable`: fail closed.
WORKFLOW_WORDS = [
    (r'new secret reference', 'workflow.secret-added'),
    (r'wider permissions', 'workflow.permissions-wider'),
    (r'triggers changed', 'workflow.trigger-changed'),
    (r'third-party action', 'workflow.action-new-third-party'),
    (r'no longer pinned', 'workflow.action-unpinned'),
    (r'new workflow with secrets', 'workflow.added-powered'),
    (r'new workflow without', 'workflow.added-unpowered'),
    (r'new job .* with secrets', 'workflow.job-added-powered'),
    (r'check workflow removed|job \S+ removed', 'check.removed'),
    (r'workflow removed', 'workflow.removed'),
    (r'condition of job|new step condition', 'check.condition-changed'),
    (r'may now fail', 'check.may-fail-silently'),
    (r'lost \d+ step', 'check.step-lost'),
    (r'schedule moved', 'workflow.schedule-moved'),
]


def fact(kind, path='', detail='', check=False, secrets=False):
    if kind not in KINDS:
        raise ValueError(f'unknown fact {kind}')
    return dict(kind=kind, path=path, detail=detail, check=bool(check), secrets=bool(secrets))


# ---------- one workflow, before and after ----------

def reads_named_secret(workflow, job):
    return bool(NAMED_SECRET.search(W.tidy(W.dump(job) + W.dump(workflow.get('env') or {}))))


def any_secret_form(text):
    text += str(parse(text) if text else '')   # YAML can spell a word with escapes
    return {re.sub(r'\s', '', m.group(0)).lower() for m in ANY_SECRET.finditer(W.tidy(text))}


def parse(text):
    return yaml.safe_load(text) if text is not None else None


def step_text(step):
    return W.dump({k: v for k, v in step.items() if k != 'name'})


def split_steps(old_job, new_job):
    """Steps that are only in the old job, and steps that are only in the new one."""
    old, new = [step_text(s) for s in W.steps(old_job)], [step_text(s) for s in W.steps(new_job)]
    return [json.loads(s) for s in old if s not in new], [json.loads(s) for s in new if s not in old]


def only_versions_differ(gone, came):
    def without_version(steps):
        return sorted(W.dump({**s, 'uses': s['uses'].split('@')[0]}) for s in steps if isinstance(s.get('uses'), str))
    return bool(gone) and len(gone) == len(came) == len(without_version(gone)) and without_version(gone) == without_version(came)


def step_facts(path, jid, old_job, new_job, check, secrets, powered):
    gone, came = split_steps(old_job, new_job)
    if only_versions_differ(gone, came):
        before = dict(W.split_ref(s['uses']) for s in gone)
        out = []
        for step in came:
            name, ref = W.split_ref(step['uses'])
            foreign = not name.startswith(W.GITHUB_OWNED) and not name.startswith('./')
            moved = foreign and W.PINNED.match(before.get(name, '')) and W.PINNED.match(ref)
            out.append(fact('action.sha-moved' if moved else 'workflow.action-version', path, name, check, secrets))
        return out
    if gone or (came and (powered or not check)):
        return [fact('workflow.step-changed', path, f'job {jid}: {len(gone)} step(s) gone or changed, {len(came)} new', check, secrets)]
    if came:
        return [fact('check.step-added', path, f'job {jid}: {len(came)} new step(s)', check, secrets)]
    return []


def renamed_jobs(old_jobs, new_jobs):
    out, taken = {}, set()
    for jid in old_jobs:
        if jid in new_jobs:
            continue
        for other in new_jobs:
            if other not in old_jobs and other not in taken and W.dump(new_jobs[other]) == W.dump(old_jobs[jid]):
                out[jid] = other; taken.add(other)
                break
    return out


def only_manual_trigger_added(old, new):
    before, after = W.triggers(old), W.triggers(new)
    if not isinstance(before, dict) or not isinstance(after, dict) or set(after) - set(before) != {'workflow_dispatch'}:
        return False
    if any(k not in after or W.dump(before[k]) != W.dump(after[k]) for k in before):
        return False
    return not any(W.holds_power(new, job) for job in W.jobs(new).values() if isinstance(job, dict))


def crons(workflow):
    on = W.triggers(workflow)
    return [str(x.get('cron')) for x in (on.get('schedule') or []) if isinstance(x, dict)] if isinstance(on, dict) else []


def workflow_facts(path, old_text, new_text):
    old, new = parse(old_text), parse(new_text)
    present = [w for w in (old, new) if w is not None]
    if not present or not all(isinstance(w, dict) for w in present):
        return [fact('unreadable', path, 'not a workflow')]
    check = W.is_check(old if old is not None else new) or (new is not None and W.is_check(new))
    out, renamed, grew_only = [], {}, set()

    if old is not None and new is not None:
        old_jobs, new_jobs = W.jobs(old), W.jobs(new)
        renamed = renamed_jobs(old_jobs, new_jobs)
        out += [fact('workflow.job-renamed', path, f'{a} -> {b}', check) for a, b in renamed.items()]
        for jid in old_jobs.keys() & new_jobs.keys():
            a, b = old_jobs[jid], new_jobs[jid]
            if not isinstance(a, dict) or not isinstance(b, dict):
                out.append(fact('unreadable', path, f'job {jid}'))
                continue
            secrets = reads_named_secret(old, a) or reads_named_secret(new, b)
            out += step_facts(path, jid, a, b, check, secrets, secrets or W.holds_power(new, b))
            if not split_steps(a, b)[0]:
                grew_only.add(jid)
            for key in sorted(a.keys() | b.keys(), key=str):
                if key not in JOB_KEYS_SEEN and W.dump(a.get(key)) != W.dump(b.get(key)):
                    kind = 'workflow.runner-changed' if key in ('runs-on', 'container') else 'workflow.key-changed'
                    out.append(fact(kind, path, f'job {jid}: {key}', check, secrets))
        any_secret = any(reads_named_secret(new, j) for j in new_jobs.values() if isinstance(j, dict))
        for key in sorted(old.keys() | new.keys(), key=str):
            if key not in WORKFLOW_KEYS_SEEN and W.dump(old.get(key)) != W.dump(new.get(key)):
                out.append(fact('workflow.key-changed', path, f'whole workflow: {key}', check, any_secret))
    elif old is None:
        out += [fact('workflow.schedule-frequent', path, c) for c in crons(new)
                if (W.runs_per_year(c) or FREQUENT_RUNS + 1) > FREQUENT_RUNS]

    if new_text and any_secret_form(new_text) - any_secret_form(old_text or ''):
        out.append(fact('workflow.secret-any-form', path, 'secrets', check, True))

    manual_only = old is not None and new is not None and only_manual_trigger_added(old, new)
    if manual_only:
        out.append(fact('workflow.manual-trigger-added', path, '', check))
    for words in [w for group in W.compare_workflow(path, old_text, new_text) for w in group]:
        kind = next((k for pattern, k in WORKFLOW_WORDS if re.search(pattern, words)), 'unreadable')
        job = re.search(r'job (\S+)', words)
        job = job.group(1) if job else None
        if kind == 'workflow.trigger-changed' and manual_only:
            continue
        if kind == 'check.removed' and job in renamed or kind == 'workflow.job-added-powered' and job in renamed.values():
            continue
        if 'new step condition' in words and job in grew_only:
            continue   # the condition belongs to a step that was added; nothing that existed got weaker
        out.append(fact(kind, path, words.split(': ', 1)[-1], check))
    return out


# ---------- code that workflows run, wherever it lives ----------

def working_directory(*holders):
    for h in holders:
        found = h.get('working-directory') or ((h.get('defaults') or {}).get('run') or {}).get('working-directory')
        if found:
            return found
    return ''


@functools.lru_cache(maxsize=4096)
def read_blob(git_dir, blob):
    """A file by its content id: most files are the same before and after, so each is read once."""
    return Repo(git_dir).git('cat-file', 'blob', blob)


@functools.lru_cache(maxsize=64)
def _run_by_workflows(git_dir, commit):
    rows = [row.split('\t', 1) for row in Repo(git_dir).git('ls-tree', '-r', '-z', commit).split('\0') if row]
    tree = {path: info.split()[2] for info, path in rows}
    found = {}

    def text_of(path):
        return read_blob(git_dir, tree[path])

    def add(path, check, secrets, who, may_write=False):
        secrets = secrets or may_write and path.startswith('.github/')
        c, s, w = found.get(path, (False, False, ()))
        found[path] = (c or check, s or secrets, w + (who,))

    def named_in(text, folder):
        """Files of the repository that a text mentions, looked up from a folder and from the root."""
        for word in set(FILE_NAME.findall(text)):
            # "$RUNNER_TEMP/factory/scripts/x.sh" is a clone of the repository somewhere else.
            inside = ['/'.join(word.split('/')[i:]) for i in range(1, word.count('/'))] if word.startswith(('/', '$')) else []
            for path in [posixpath.normpath(posixpath.join(start, word)) for start in (folder, '')] + inside:
                if path in tree and not W.WORKFLOW.match(path):
                    yield path
                    break

    for wf_path in sorted(p for p in tree if W.WORKFLOW.match(p)):
        try:
            wf = parse(text_of(wf_path))
        except yaml.YAMLError:
            wf = None
        if not isinstance(wf, dict):
            continue   # there is nothing to follow; a pull request that breaks a workflow gets `unreadable` for it
        for jid, job in W.jobs(wf).items():
            if not isinstance(job, dict):
                continue
            may_write = W.holds_power(wf, job)
            check, secrets, who = W.is_check(wf), reads_named_secret(wf, job), f'{wf_path}#{jid}'
            for step in W.steps(job):
                folder = working_directory(step, job, wf)
                text = W.dump({k: step.get(k) for k in ('run', 'with', 'env')}) + W.dump(wf.get('env') or {})
                for path in named_in(text, folder):
                    add(path, check, secrets, who, may_write)
                    if path.endswith(SCRIPT):   # one level deep: what the script itself names
                        for inner in named_in(text_of(path), posixpath.dirname(path)):
                            add(inner, check, secrets, who, may_write)
                if re.search(r'\bnpm (test|run|ci)\b|\bnpx\b', str(step.get('run') or '')):
                    package = next((p for p in named_in('package.json', folder)), None)
                    if package:
                        add(package + '#scripts', check, secrets, who)
    return found


def run_by_workflows(repo, *revs):
    """{path: (check, secrets, who runs it)} for every file that workflows run or read by name on any of the revisions."""
    out = {}
    for rev in revs:
        for path, (check, secrets, who) in _run_by_workflows(repo.dir, repo.git('rev-parse', f'{rev}^{{commit}}').strip()).items():
            c, s, w = out.get(path, (False, False, ()))
            out[path] = (c or check, s or secrets, w + who)
    return out


# ---------- one file ----------

def package_facts(path, old_text, new_text, runners):
    old, new = (json.loads(t) if t else {} for t in (old_text, new_text))
    out = [fact('dependency.added', path, name) for name in W.new_dependencies(old_text, new_text)]
    out += [fact('dependency.added', path, f'{name} from another source') for name in W.moved_dependencies(old_text, new_text)]
    check, secrets, who = runners.get(path + '#scripts', (False, False, ()))
    before, after = old.get('scripts') or {}, new.get('scripts') or {}
    changed = sorted(k for k in before if before[k] != after.get(k)) + sorted(k for k in after if k not in before and RUNS_BY_ITSELF.match(k))
    if who and changed:
        out.append(fact('automation.code-changed', path, 'scripts changed: ' + ', '.join(changed), check, secrets))
    return out


def new_marks(repo, base, head, signed):
    """(their answers on the base, the signed ones this pull request adds, whether anything else in the list changed).
    A pull request may bring an answer of theirs only with their signature (marks.py checks it)."""
    old, new = (yaml.safe_load(repo.show(rev, CASES_FILE) or '') or [] for rev in (base, head))
    text = lambda entry: json.dumps(entry, sort_keys=True, default=str)
    before, valid = [text(e) for e in old], {text(e) for e in signed}
    added = [e for e in new if text(e) not in before]
    clean = all(t in [text(e) for e in new] for t in before) and all(text(e) in valid for e in added)
    return old, [e for e in added if text(e) in valid], not clean


def cases_facts(repo, base, head, signed):
    _, added, tampered = new_marks(repo, base, head, signed)
    if tampered:
        return [fact('policy.looser', CASES_FILE, 'an answer of theirs was changed, removed or added without their signature')]
    return [fact('policy.mark-added' if added else 'policy.not-looser', CASES_FILE, ', '.join(str(e['case']) for e in added))]


def policy_facts(repo, base, head, signed):
    import decide, rule_change
    old_text, new_text = repo.show(base, POLICY_FILE), repo.show(head, POLICY_FILE)
    if old_text is None:
        return [fact('policy.not-looser', POLICY_FILE, 'the first version of the rule table')]
    if new_text is None:
        return [fact('policy.looser', POLICY_FILE, 'the rule table was deleted')]
    old_marks, added, _ = new_marks(repo, base, head, signed)
    result = rule_change.allowed(decide.parse_policy(old_text), decide.parse_policy(new_text), old_marks + added)
    return [fact('policy.not-looser' if result['without_sergey'] else 'policy.looser', POLICY_FILE, result['why'])]


def file_facts(repo, base, head, status, path, runners, screens_changed, signed):
    old_text = repo.show(base, path) if status != 'A' else None
    new_text = repo.show(head, path) if status != 'D' else None
    check, secrets, who = runners.get(path, (False, False, ()))
    if W.WORKFLOW.match(path):
        found = workflow_facts(path, old_text, new_text)
        versions = bool(found) and all(f['kind'] == 'workflow.action-version' for f in found) and W.only_action_versions(old_text, new_text)
        return [fact('workflow.versions-only' if versions else 'workflow.changed', path, status, True, secrets)] + found
    out = [fact('file.changed', path, status, check, secrets)]
    if who and posixpath.basename(path) not in PACKAGE_FILES and path not in (POLICY_FILE, CASES_FILE):   # these have their own facts
        out.append(fact('automation.code-changed', path, 'run by ' + ', '.join(sorted(set(who))[:3]), check, secrets))
    if posixpath.basename(path) == 'package.json':
        out += package_facts(path, old_text, new_text, runners)
    if path == POLICY_FILE:
        out += policy_facts(repo, base, head, signed)
    if path == CASES_FILE:
        out += cases_facts(repo, base, head, signed)
    if CHECK_CONFIG.search(path):
        out.append(fact('check.config-changed', path))
    if status == 'D' and TEST_FILE.search(path):
        out.append(fact('tests.deleted', path))
    if path.endswith('.sql') and new_text and W.DESTRUCTIVE_SQL.search(re.sub(r'--[^\n]*', '', new_text)):
        out.append(fact('data.destructive-sql', path))
    if path.startswith('.github/actions/') and new_text and COMPOSITE_THIRD_PARTY.search(new_text):
        out.append(fact('action.composite-third-party', path))
    if status == 'A' and SCREEN_FILE.match(path) and not TEST_FILE.search(path) and not screens_changed:
        out.append(fact('ui.new-file-no-picture', path))
    return out


def changed_lines(repo, base, head):
    total = 0
    for row in repo.git('diff', '--numstat', '--no-renames', '-z', base, head).split('\0'):
        added, removed, path = (row.split('\t') + ['', '', ''])[:3]
        if added.isdigit() and not path.endswith(NOT_COUNTED):   # '-' marks a binary file
            total += int(added) + int(removed)
    return total


def extract(repo, base, head, labels=(), screens_changed=0, ai_owner_type='', signed=()):
    """All facts of a pull request. Whatever goes wrong becomes the fact `unreadable`. `signed`: the answers of the developer in
    this pull request whose signature is valid."""
    out = [fact('label.gate', '', l) for l in labels if l.startswith('gate:')]
    screens_changed = int(screens_changed or 0)
    if screens_changed:
        out.append(fact('ui.screen-changed', '', f'{screens_changed} screen(s)'))
    if ai_owner_type:
        out.append(fact('ai.owner-type', '', ai_owner_type))
    try:
        base = repo.git('merge-base', base, head).strip()
        parts = repo.git('diff', '--name-status', '--no-renames', '-z', base, head).split('\0')[:-1]
        runners = run_by_workflows(repo, base, head)
        for status, path in zip(parts[::2], parts[1::2]):
            try:
                out += file_facts(repo, base, head, status[0], path, runners, screens_changed, signed)
            except Exception as e:
                out.append(fact('unreadable', path, f'{type(e).__name__}: {e}'[:200]))
        lines = changed_lines(repo, base, head)
        if lines > LARGE_CHANGE:
            out.append(fact('size.large', '', f'{lines} lines'))
    except Exception as e:
        out.append(fact('unreadable', '', f'{type(e).__name__}: {e}'[:200]))
    return out

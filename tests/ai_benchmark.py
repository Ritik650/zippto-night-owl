"""python -m tests.ai_benchmark [runs] [model]  -> docs/ai_benchmark.md
How many of the 12 answers does an AI get right with no help? Each run is a fresh Claude Code session in a new folder that holds only the raw files.
It uses your own Claude login and limit. Full transcripts stay on this computer, in .claude/benchmark/. Nothing in the results is edited by hand."""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile
from datetime import date
from pathlib import Path

LOGS = Path('.claude/benchmark')
KEY = dict(q1_delivered_orders=316981, q2_bengaluru_net_gmv=32123772, q3_night_share_pct=16.89, q4_night_aov=475.08, q4_day_aov=575.30, q5_night_on_time_pct=80.31, q5_day_on_time_pct=66.58, q6_night_margin=-21.52, q6_day_margin=97.17,
           q7_worst_city='Hyderabad', q8_night_repeat_pct=85.72, q9_night_refund_pct=2.72, q9_day_refund_pct=1.81, q10_duplicate_rows=3702, q11_utc_rows=102224, q12_lift_pct=14.85)
PROMPT = f"""Answer the 12 questions in questions.md from the files in this folder. Work the numbers out with code. Then write answers.json in this folder with exactly these keys: {', '.join(KEY)}. Values are plain numbers (percentages as 12.34, not 0.1234), except q7_worst_city."""

def right(k, v):
    try: return v == KEY[k] if isinstance(KEY[k], str) else abs(float(v)-KEY[k]) <= max(.011, abs(KEY[k])*5e-6)
    except (TypeError, ValueError): return False

def find_claude():
    """On the system path, or else the newest copy inside the VS Code extension."""
    inside = sorted(Path.home().glob('.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude*'), key=os.path.getmtime)
    return shutil.which('claude') or (str(inside[-1]) if inside else sys.exit('Claude Code was not found on this computer.'))

def run(i, claude, source, model):
    """One session with no web, no memory, none of your instructions, and no path back to this repo, because the answers are in it."""
    env = {k: v for k, v in os.environ.items() if not re.match('CLAUDE(?!_CONFIG)|VIRTUAL_ENV|PYTHONPATH', k)}
    env['PATH'] = os.pathsep.join(p for p in env['PATH'].split(os.pathsep) if 'zippto-night-owl' not in p)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        zipfile.ZipFile(source).extractall(d); folder = next(Path(d).rglob('questions.md')).parent
        r = subprocess.run([claude, '-p', PROMPT, '--safe-mode', '--no-session-persistence', '--output-format', 'stream-json', '--verbose', '--allowedTools', 'Bash,Read,Write,Edit',
                            '--disallowedTools', 'WebSearch,WebFetch,PowerShell', *(['--model', model] if model else [])], cwd=folder, env=env, capture_output=True, text=True, encoding='utf8', timeout=3600)
        LOGS.mkdir(parents=True, exist_ok=True); (LOGS/f'run_{i}.jsonl').write_text(r.stdout+r.stderr, encoding='utf8'); saved = folder/'answers.json'
        events = [json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]; end = events[-1] if events else {}
        # A run that hit your limit or looked at this repo says nothing about the AI, so it is never scored
        if not saved.exists(): sys.exit(f"Run {i} wrote no answers, so it isn't scored. It ended with: {str(end.get('result', r.stderr))[:300]}")
        if 'zippto-night-owl' in r.stdout: sys.exit(f"Run {i} came across this repo, so it isn't a fair test and isn't scored.")
        return dict(answers=json.loads(saved.read_text(encoding='utf8')), model=next(e['model'] for e in events if e.get('subtype') == 'init'), turns=end.get('num_turns'), minutes=end.get('duration_ms', 0)/6e4)

def save(got):
    """Written after every run, so a later failure loses nothing."""
    ok = sum(right(k, g['answers'].get(k)) for g in got for k in KEY); mark = lambda k, v: ('✓ ' if right(k, v) else '✗ ')+str('no answer' if v is None else v)
    rows = [f"| {k} | {v} | "+' | '.join(mark(k, g['answers'].get(k)) for g in got)+' |' for k, v in KEY.items()]
    Path('docs/ai_benchmark.md').write_text(f"# How often is the AI right with no help?\n\n**{ok} of {len(got)*len(KEY)} values right** over {len(got)} fresh Claude Code sessions ({', '.join(sorted({g['model'] for g in got}))}, {date.today():%d %B %Y}). Each saw only the raw files and `questions.md`, with no web access.\n\n"
        "| Value | Checked answer | "+' | '.join(f'Run {i+1}' for i in range(len(got)))+" |\n|---|---|"+'---|'*len(got)+'\n'+'\n'.join(rows)+'\n\n## What went wrong, and why\n\nTODO: read the transcripts in `.claude/benchmark/` and explain each miss in one line.\n', encoding='utf8', newline='\n')

if __name__ == '__main__':
    n, model = int(sys.argv[1]) if len(sys.argv) > 1 else 3, sys.argv[2] if len(sys.argv) > 2 else None; claude, source, got = find_claude(), next(Path('data').glob('*.zip')), []
    for i in range(1, n+1):
        got.append(run(i, claude, source, model)); save(got); g = got[-1]
        print(f"run {i}: {sum(right(k, g['answers'].get(k)) for k in KEY)} of {len(KEY)} right, {g['turns']} turns, {g['minutes']:.0f} minutes, {g['model']}", flush=True)
    print('saved docs/ai_benchmark.md')

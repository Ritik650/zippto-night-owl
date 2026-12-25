"""python -m tests.eval_chat  -> asks the chat every question in tests/chat_questions.json, and saves the score to outputs/chat_score.json for the Ask the data page.
Right: the reply holds the expected text, or for a question the data can't answer ("expect" is null), the chat says so. Declined: the data could answer it, but the chat said it can't. Wrong: it gave a number, and not the right one."""
import json, sys
from core import ask, metrics as m
load = lambda f: json.load(open(f, encoding='utf8'))

def mark(expect, r):
    if r['label'] in ('Not answered', 'No data'): return 'declined' if expect else 'right'
    return 'right' if expect and expect in r['text']+json.dumps(r['rows'], ensure_ascii=False) else 'wrong'

def score(con):
    saved, groups, wrong = load('outputs/answers.json'), [], []
    for name, questions in load('tests/chat_questions.json').items():
        replies = [(q, expect, ask.answer(q, con, saved)) for q, expect in questions]; marks = [mark(expect, r) for _, expect, r in replies]
        groups.append(dict(group=name, asked=len(marks), **{k: marks.count(k) for k in ('right', 'declined', 'wrong')}))
        wrong += [dict(question=q, expected=expect or 'to say it can’t answer', got=f"{r['label']}: {r['text']}") for (q, expect, r), k in zip(replies, marks) if k == 'wrong']
    return dict(groups=groups, misses=wrong)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); s = score(m.connect()); json.dump(s, open('outputs/chat_score.json', 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=1)
    for g in s['groups']: print(f"{g['group']}: {g['right']} right, {g['declined']} declined, {g['wrong']} wrong, of {g['asked']}")
    for x in s['misses']: print(f"WRONG {x['question']}\n  expected {x['expected']}\n  got {x['got'][:150]}")

"""python -m tests.eval_chat  -> asks the chat every question in tests/chat_questions.json, and saves the score and every miss to outputs/chat_score.json for the Ask the data page.
A question is right if the reply holds the expected text. For one the data can't answer, "expect" is null, and it is right only if the chat says so instead of giving a number."""
import json, sys
from core import ask, metrics as m
load = lambda f: json.load(open(f, encoding='utf8'))

def score(con):
    saved, groups, misses = load('outputs/answers.json'), [], []
    for name, questions in load('tests/chat_questions.json').items():
        replies = [(q, expect, ask.answer(q, con, saved)) for q, expect in questions]
        wrong = [dict(question=q, expected=expect or 'to say it can’t answer', got=f"{r['label']}: {r['text']}") for q, expect, r in replies
                 if not (r['label'] in ('Not answered', 'No data') if expect is None else expect in r['text']+json.dumps(r['rows'], ensure_ascii=False))]
        groups.append(dict(group=name, right=len(questions)-len(wrong), asked=len(questions))); misses += wrong
    return dict(groups=groups, misses=misses)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); s = score(m.connect()); json.dump(s, open('outputs/chat_score.json', 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=1)
    for g in s['groups']: print(f"{g['group']}: {g['right']} of {g['asked']}")
    for x in s['misses']: print(f"MISS {x['question']}\n  expected {x['expected']}\n  got {x['got'][:150]}")

"""Speak-or-stay-silent trial on When2Speak (Duke, CC BY 4.0, synthetic multi-party chats).

Data read in place (default ~/Documents/benchmarks/when2speak: finetune_val_dialogue.jsonl and
finetune_test_dialogue.jsonl from huggingface.co/datasets/duke-trust-lab/When2Speak). Only
aggregate numbers are written.

Each example is the last 8 turns of a group chat; the label says whether an assistant should
speak now (12.9% of test examples). This tests the conversational half of "when to interject":
there is no task graph, so structure and reach cannot be tested here. What can be tested is
whether trend ("escalation") features add to snapshot features, and how a speaking budget
changes the trade-off.

Models (logistic regression fit on validation, evaluated on test):
  snapshot        cues in the latest turn (question, help request, uncertainty, disagreement)
  snapshot+trend  plus how those cues evolved over the window (unanswered questions piling up,
                  uncertainty rising, repeated help requests): the "escalation" signal
  text            tf-idf of the last two turns (a stronger computed baseline)
  text+trend      tf-idf plus the trend features
Budgets: speak on the top b fraction of turns, b = base rate and b = half the base rate.
Metrics: precision, recall, F1 for SPEAK, missed intervention rate (1 - recall).

Run: python3 experiments/router_when2speak_trial.py [--data DIR] [--out runs/router-when2speak-v1]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

CUES = {
    'question': r'\?',
    'help': r'\b(any ?one|anybody|does someone|can someone|who knows|any idea|help|recommend)\b',
    'uncertain': r'\b(not sure|i think|maybe|might|i heard|wonder|no idea|don\'t know|unsure|probably)\b',
    'disagree': r'\b(no,|actually|that\'s not|i don\'t think|wrong|disagree|but )\b',
    'factual': r'\b(when|where|how many|how much|what year|which|what time|price|cost|date)\b',
}
BOOT_SEED = 20261216


def turns(ex):
    return [m['content'].split(':', 1)[-1].lower() for m in ex['messages'] if m['role'] == 'user']


def label(ex):
    return int(ex['messages'][-1]['content'].strip() != '>')


def cue_matrix(ts):
    return np.array([[1.0 if re.search(p, t) else 0.0 for p in CUES.values()] for t in ts])


def snapshot(ex):
    ts = turns(ex)
    c = cue_matrix(ts[-1:])[0]
    return np.concatenate([c, [len(ts[-1]) / 200]])


def trend(ex):
    ts = turns(ex)
    c = cue_matrix(ts)
    q, unc, hlp = c[:, 0], c[:, 2], c[:, 1]
    unanswered = 0
    for i in range(len(ts)):          # questions not followed by a turn with a factual-looking answer
        if q[i] and not any(re.search(r'\d|\bis\b|\bare\b|\bwas\b', ts[j]) and not q[j] for j in range(i + 1, len(ts))):
            unanswered += 1
    half = len(ts) // 2
    return np.array([unanswered / 4, q[-3:].sum() / 3, hlp.sum() / 3,
                     unc[half:].mean() - unc[:half].mean() if half else 0.0,
                     float(q[-1] and q[-2]) if len(ts) > 1 else 0.0])


def load(path):
    return [json.loads(l) for l in open(path)]


def metrics(y, s, budget):
    k = max(1, int(round(budget * len(y))))
    pick = np.zeros(len(y), bool)
    pick[np.argsort(-s)[:k]] = True
    tp = (pick & (y == 1)).sum()
    prec, rec = tp / k, tp / max((y == 1).sum(), 1)
    return dict(precision=float(prec), recall=float(rec),
                f1=float(2 * prec * rec / max(prec + rec, 1e-9)), missed=float(1 - rec))


def boot_recall_diff(y, s1, s2, budget, n=2000):
    rng = np.random.default_rng(BOOT_SEED)
    out = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        out.append(metrics(y[i], s1[i], budget)['recall'] - metrics(y[i], s2[i], budget)['recall'])
    return float(np.mean(out)), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def main(argv=None):
    from scipy.sparse import csr_matrix, hstack
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=str(Path.home() / 'Documents/benchmarks/when2speak'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    d = Path(a.data)
    if not (d / 'finetune_test_dialogue.jsonl').exists():
        print('data missing')
        return
    val, test = load(d / 'finetune_val_dialogue.jsonl'), load(d / 'finetune_test_dialogue.jsonl')
    yv, yt = np.array([label(e) for e in val]), np.array([label(e) for e in test])
    feats = {}
    for name, fn in (('snapshot', snapshot), ('trend', trend)):
        feats[name] = (np.array([fn(e) for e in val]), np.array([fn(e) for e in test]))
    tf = TfidfVectorizer(min_df=3, max_features=50000, ngram_range=(1, 2))
    last2 = lambda e: ' '.join(turns(e)[-2:])
    tv, tt = tf.fit_transform([last2(e) for e in val]), tf.transform([last2(e) for e in test])
    designs = {
        'snapshot': (feats['snapshot'][0], feats['snapshot'][1]),
        'snapshot+trend': (np.hstack([feats['snapshot'][0], feats['trend'][0]]),
                           np.hstack([feats['snapshot'][1], feats['trend'][1]])),
        'text': (tv, tt),
        'text+trend': (hstack([tv, csr_matrix(feats['trend'][0])]).tocsr(),
                       hstack([tt, csr_matrix(feats['trend'][1])]).tocsr()),
    }
    base = float(yt.mean())
    scores, report = {}, dict(base_rate=base, n_val=len(yv), n_test=len(yt), models={})
    for name, (xv, xt) in designs.items():
        clf = LogisticRegression(max_iter=2000, C=1.0, class_weight='balanced').fit(xv, yv)
        scores[name] = clf.predict_proba(xt)[:, 1]
        report['models'][name] = {f'budget={b:.3f}': metrics(yt, scores[name], b) for b in (base, base / 2)}
    report['diffs'] = {f'{x} - {y} recall@base': boot_recall_diff(yt, scores[x], scores[y], base)
                       for x, y in (('snapshot+trend', 'snapshot'), ('text+trend', 'text'))}
    print(f'test n={len(yt)} speak base rate={base:.3f}')
    for name, r in report['models'].items():
        for b, m in r.items():
            print(f"{name:16s} {b}  P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f} missed={m['missed']:.3f}")
    for k, (m, lo, hi) in report['diffs'].items():
        print(f'  {k:36s} {m:+.3f} [{lo:+.3f}, {hi:+.3f}]')
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / 'results.json').write_text(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()

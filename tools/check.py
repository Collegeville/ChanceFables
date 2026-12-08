#!/usr/bin/env python3
"""The ChanceFables checker: python3 -I tools/check.py < jobs.json > puzzles.json

Nothing in a puzzle is trusted until it is checked here. For every draw from tools/templates.py:

1. The right answer is worked out again, independently, by brute-force counting over every
   outcome (or, where that is impossible, by a different exact method), with exact fractions.
   The template's own answer must match it.
2. Each wrong choice must be wrong: its value differs from the right one (for a choice like
   "Less than 1/2", the right value must lie outside it).
3. No two choices may be equal, in words or in value, and no chance may be below 0 or above 1.

A draw that fails any check is thrown away and drawn again with the next seed. The counts of
rejected draws, by reason, come back with the puzzles.

Input:  {"seed": "...", "slots": [{"template": "comp-dice", "label": "w0-1"}, ...]}
Output: {"puzzles": [...], "rejected": {"comp-dice": {"reason": count}}}
Slots are made in order, and no two puzzles anywhere in one run may be alike.
"""
import itertools
import json
import os
import random
import sys
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import templates as T  # noqa: E402

ATTEMPTS = 200


# ---------------------------------------------------------------- independent answers, by counting

def share(outcomes, event):
    """The fraction of equally likely outcomes where event holds."""
    outcomes = list(outcomes)
    return F(sum(1 for o in outcomes if event(o)), len(outcomes))


def given(outcomes, event, condition):
    kept = [o for o in outcomes if condition(o)]
    return share(kept, event)


def mean(values):
    values = list(values)
    return F(sum(values), len(values))


def rolls(m, n):
    return itertools.product(range(1, m + 1), repeat=n)


def deck():
    suits = ['hearts', 'diamonds', 'clubs', 'spades']
    ranks = ['A'] + [str(i) for i in range(2, 11)] + ['J', 'Q', 'K']
    return [(s, k) for s in suits for k in ranks]


def card(kind, arg):
    red = ('hearts', 'diamonds')
    return {
        'suit': lambda c: c[0] == arg,
        'color': lambda c: (c[0] in red) == (arg == 'red'),
        'face': lambda c: c[1] in 'JQK' and len(c[1]) == 1,
        'rank': lambda c: c[1] == arg,
        'kq': lambda c: c[1] in ('K', 'Q'),
        'low': lambda c: c[1] in ('2', '3', '4', '5'),
    }[kind]


def population(groups):
    """A list of people from (count, label) pairs."""
    return [label for count, label in groups for _ in range(int(count))]


def test_population(N, sens, fp, times=1):
    """Everyone in a group of N × 100^times people, with their true status and test results."""
    size = N * 100 ** times
    sick = size // N
    people = []
    for status, count, rate in (('sick', sick, sens), ('well', size - sick, fp)):
        # Each run of the test flags `rate` people in 100, independently: with `times` runs, split
        # the group into 100^times equal cells and flag a person in each run by their cell digits.
        for i in range(count):
            digits = [(i // 100 ** t) % 100 for t in range(times)]
            people.append((status, all(d < rate for d in digits)))
    return people


def none_chance(q, n):
    p = F(1)
    for _ in range(n):
        p *= q
    return p


def truth(key, p):
    if key == 'basics-all-same':
        return share(itertools.product(range(p['k']), repeat=p['n']), lambda o: all(x == 0 for x in o))
    if key == 'basics-at-least':
        return share(range(1, p['m'] + 1), lambda x: x >= p['t'])
    if key == 'basics-dice-sum':
        return share(rolls(p['m'], 2), lambda o: sum(o) == p['s'])
    if key == 'comp-coins':
        if p['kind'] == 'coin':
            return share(itertools.product('HT', repeat=p['n']), lambda o: 'H' in o)
        return share(rolls(6, p['n']), lambda o: any(x % 2 == 0 for x in o))
    if key == 'comp-dice':
        return share(rolls(p['m'], p['n']), lambda o: p['face'] in o)
    if key == 'comp-tries':
        return share(itertools.product(range(p['k']), repeat=p['n']), lambda o: 0 in o)
    if key == 'ind-coin-streak':
        n = p['n']
        seqs = itertools.product('HT', repeat=n + 1)
        return given(seqs, lambda o: o[-1] == o[0], lambda o: len(set(o[:n])) == 1)
    if key == 'ind-drought':
        n = p['n']
        return given(rolls(p['m'], n + 1), lambda o: o[-1] == p['face'], lambda o: p['face'] not in o[:n])
    if key == 'ind-both':
        (an, ad), (bn, bd) = p['a'], p['b']
        cells = itertools.product(range(ad), range(bd))
        return share(cells, lambda c: c[0] < an and c[1] < bn)
    if key == 'ind-no-replace':
        pairs = itertools.permutations(range(p['n']), 2)
        return share(pairs, lambda o: o[0] < p['red'] and o[1] < p['red'])
    if key == 'add-die':
        m, t = p['m'], p['t']
        A = (lambda x: x % 2 == 0) if p['parity'] == 'even' else (lambda x: x % 2 == 1)
        B = (lambda x: x > t) if p['above'] else (lambda x: x < t)
        return share(range(1, m + 1), lambda x: A(x) or B(x))
    if key == 'add-cards':
        A, B = card(*p['a']), card(*p['b'])
        return share(deck(), lambda c: A(c) or B(c))
    if key == 'add-two-dice':
        B = (lambda o: o[0] == o[1]) if p['kind'] == 'doubles' else (lambda o: o[0] == 6)
        return share(rolls(6, 2), lambda o: sum(o) >= p['s'] or B(o))
    if key == 'cond-die':
        G = {'even': lambda x: x % 2 == 0, 'odd': lambda x: x % 2 == 1, 'a multiple of 3': lambda x: x % 3 == 0}[p['g']]
        Q = (lambda x: x > p['t']) if p['above'] else (lambda x: x < p['t'])
        return given(range(1, p['m'] + 1), Q, G)
    if key == 'cond-dice':
        return given(rolls(6, 2), lambda o: o[0] == p['k'], lambda o: sum(o) == p['s'])
    if key == 'cond-table':
        N, a, b, ab = p['N'], p['a'], p['b'], p['ab']
        people = population([(ab, 'AB'), (a - ab, 'A'), (b - ab, 'B'), (N - a - b + ab, '-')])
        assert len(people) == N
        return given(people, lambda x: 'B' in x, lambda x: 'A' in x)
    if key == 'cond-at-least-one':
        if p['kind'] == 'coins':
            return given(itertools.product('HT', repeat=p['n']), lambda o: 'T' not in o, lambda o: 'H' in o)
        f = p['face']
        return given(rolls(p['m'], 2), lambda o: o == (f, f), lambda o: f in o)
    if key == 'exp-die':
        return mean(range(p['lo'], p['hi'] + 1))
    if key == 'exp-sum':
        return mean(sum(o) for o in rolls(p['m'], p['n']))
    if key == 'exp-game':
        m = p['m']
        return mean((p['prize'] if x > m - p['faces'] else 0) - p['cost'] for x in range(1, m + 1))
    if key == 'exp-wait':
        # First-step analysis: the wait is one try, plus a fresh wait if that try misses. Solve
        # E = 1 + q·E exactly (no closed formula for the mean is used).
        q = F(p['k'] - 1, p['k'])
        return F(1) / (1 - q)
    if key == 'bayes-bags':
        na, ra, nb, rb = p['na'], p['ra'], p['nb'], p['rb']
        # Pick a bag by coin, then a marble: give every marble in A weight nb and in B weight na,
        # so each bag carries the same total weight, by listing each marble that many times.
        draws = [('A', i < ra) for i in range(na) for _ in range(nb)] + [('B', i < rb) for i in range(nb) for _ in range(na)]
        return given(draws, lambda d: d[0] == 'A', lambda d: d[1])
    if key == 'bayes-test':
        people = test_population(p['N'], p['sens'], p['fp'])
        return given(people, lambda x: x[0] == 'sick', lambda x: x[1])
    if key == 'bayes-machines':
        parts = []
        for machine, n, rate in (('A', p['share'] * 100, p['da']), ('B', (100 - p['share']) * 100, p['db'])):
            parts += [(machine, i % 100 < rate) for i in range(n)]
        return given(parts, lambda x: x[0] == 'A', lambda x: x[1])
    if key == 'bday-pairs':
        return F(sum(1 for _ in itertools.combinations(range(p['k']), 2)))
    if key == 'bday-dice':
        return share(rolls(p['m'], p['n']), lambda o: len(set(o)) < len(o))
    if key == 'bday-month':
        return share(rolls(p['d'], p['n']), lambda o: len(set(o)) < len(o))
    if key == 'bday-classic':
        # 365^k outcomes are too many to list: multiply the chance each new person misses everyone so far.
        apart = F(1)
        for i in range(p['k']):
            apart *= F(365 - i, 365)
        return 1 - apart
    if key == 'dist-orders':
        return F(sum(1 for o in itertools.product('HT', repeat=p['n']) if o.count('H') == p['k']))
    if key == 'dist-coins':
        return share(itertools.product('HT', repeat=p['n']), lambda o: o.count('H') == p['k'])
    if key == 'dist-dice':
        return share(rolls(6, p['n']), lambda o: o.count(1) == p['k'])
    if key == 'dist-shots':
        pr = F(*p['p'])
        total = F(0)
        for o in itertools.product((True, False), repeat=p['n']):
            if sum(o) == p['k']:
                w = F(1)
                for hit in o:
                    w *= pr if hit else 1 - pr
                total += w
        return total
    if key == 'cap-two-tests':
        people = test_population(p['N'], p['sens'], p['fp'], times=2)
        return given(people, lambda x: x[0] == 'sick', lambda x: x[1])
    if key == 'cap-de-mere':
        m, n = p['m'], p['n']
        first = 1 - none_chance(F(m - 1, m), n)
        second = 1 - none_chance(F(m * m - 1, m * m), m * n)
        more = 'the first' if first > second else 'the second'
        if p['ask'] == 'more':
            return more
        return 'the second' if more == 'the first' else 'the first'
    if key == 'cap-expect-vs-chance':
        m, n = p['m'], p['n']
        return share(rolls(m, n), lambda o: 1 in o)
    if key == 'cap-yours':
        d = p['d']
        if p['ask'] == 'yours':
            n, miss = 0, F(1)
            while 1 - miss <= F(1, 2):
                n, miss = n + 1, miss * F(d - 1, d)
            return F(n)
        n, apart = 1, F(1)
        while 1 - apart <= F(1, 2):
            apart *= F(d - n, d)
            n += 1
        return F(n)
    if key == 'cap-given-sum':
        f = p['face']
        kept = [o for o in rolls(p['m'], 2) if f in o]
        return mean(sum(o) for o in kept)
    raise KeyError(f'no independent check for {key}')


# ---------------------------------------------------------------- comparisons

def same(a, b):
    """Two answers are equal: exact numbers, text, or a number inside a range like ('lt', 1/2)."""
    if isinstance(a, tuple) and not isinstance(b, tuple):
        a, b = b, a
    if isinstance(b, tuple):
        if isinstance(a, tuple):
            return a == b
        if isinstance(a, str):
            return False
        side, edge = b
        return a < edge if side == 'lt' else a > edge
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return F(a) == F(b)


def problems(key, d):
    """Every reason this draw can't be used, or none."""
    out = []
    t = truth(key, d['params'])
    label, value = d['right']
    if not same(value, t):
        out.append('right answer disagrees with the count')
    if len(d['wrongs']) != 3:
        out.append('needs three wrong choices')
    for wl, wv, why in d['wrongs']:
        if same(wv, t):
            out.append('a wrong choice is actually right')
        if not why:
            out.append('a wrong choice names no mistake')
    labels = [label] + [x[0] for x in d['wrongs']]
    if len(set(labels)) != 4:
        out.append('two choices read the same')
    values = [value] + [x[1] for x in d['wrongs']]
    for i, j in itertools.combinations(range(4), 2):
        a, b = values[i], values[j]
        if not isinstance(a, tuple) and not isinstance(b, tuple) and same(a, b):
            out.append('two choices are equal')
    if d['prob'] and any(isinstance(v, F) and not 0 <= v <= 1 for v in values):
        out.append('a chance outside 0 to 1')
    return sorted(set(out))


# ---------------------------------------------------------------- making puzzles

def make(seed, slot, seen, rejected):
    key = slot['template']
    concept, level, maker = T.TEMPLATES[key]
    for attempt in range(ATTEMPTS):
        r = random.Random(f'{seed}:{slot["label"]}:{attempt}')
        try:
            d = maker(r)
        except T.Skip as e:
            reason = f'no clear puzzle ({e})'
        else:
            bad = problems(key, d)
            if not bad:
                order = r.sample(range(4), 4)
                options = [d['right']] + [(wl, wv) for wl, wv, _ in d['wrongs']]
                choices = [options[i][0] for i in order]
                fingerprint = json.dumps([d['prompt'], sorted(choices)])
                if fingerprint not in seen:
                    seen.add(fingerprint)
                    why = {wl: m for wl, _, m in d['wrongs']}
                    # A choice that has its own colon is quoted, so its mistake still reads clearly.
                    notes = ' '.join(f'{"“" + c + "”" if ":" in c else c}: {why[c]}' for c in choices if c != d['right'][0])
                    return {
                        'template': key, 'concept': concept, 'level': level,
                        'title': d['title'], 'prompt': d['prompt'], 'choices': choices, 'answer': choices.index(d['right'][0]),
                        'explanation': f'{d["reason"]} {notes}', 'moral': d['moral'],
                        'steps': d['steps'], 'outcomes': d['outcomes'], 'seed': f'{seed}:{slot["label"]}:{attempt}',
                    }
                reason = 'the same as an earlier puzzle'
            else:
                reason = '; '.join(bad)
        rejected.setdefault(key, {})
        rejected[key][reason] = rejected[key].get(reason, 0) + 1
    raise SystemExit(f'{key} ({slot["label"]}): no puzzle passed the checks in {ATTEMPTS} draws: {rejected.get(key)}')


def main():
    req = json.load(sys.stdin)
    seen, rejected = set(), {}
    puzzles = [make(req['seed'], s, seen, rejected) for s in req['slots']]
    json.dump({'puzzles': puzzles, 'rejected': rejected}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()

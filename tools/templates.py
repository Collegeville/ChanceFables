"""ChanceFables puzzle templates.

Each template draws a few values from a seeded random stream and returns one multiple-choice
puzzle: the right answer, worked out by the usual formula, and three wrong choices, each the exact
result of a named, common mistake. Nothing here is trusted on its own: tools/check.py works out
every right answer again by brute-force counting over the outcomes, and rejects a draw if the two
disagree, if a wrong choice is secretly right, or if two choices coincide.

A template returns a dict:
  title, prompt          what the player reads
  right                  (label, value)
  reason                 why the right answer is right (the start of the explanation)
  wrongs                 three (label, value, mistake); value is a Fraction, text, or an interval
                         ('lt', x) / ('gt', x) for choices such as "Less than 1/2"
  moral                  one line
  params                 the drawn values, which check.py uses to count the outcomes itself
  prob                   True if every value is a probability (a wrong one over 1 is rejected)
  steps, outcomes        difficulty inputs: reasoning steps, and the size of the outcome space
"""
from fractions import Fraction as F
from math import comb, perm, ceil

WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve'}
ORD = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}


class Skip(Exception):
    """This draw can't make a clear puzzle; draw again."""


def need(cond, why):
    if not cond:
        raise Skip(why)


def w(n):
    return WORDS.get(n, str(n))


def cap(s):
    return s[0].upper() + s[1:]


def fr(x):
    x = F(x)
    return str(x.numerator) if x.denominator == 1 else f'{x.numerator}/{x.denominator}'


def pct(x):
    """'About 9%'. Refuses values too close to a rounding boundary, or that round to 0% or 100%."""
    v = F(x) * 100
    frac = v - int(v)
    need(abs(frac - F(1, 2)) > F(1, 10), 'too close to a rounding boundary')
    if v < F(1, 2):
        return 'Under 1%'
    n = round(float(v))
    need(n < 100, 'rounds to 100%')
    return f'About {n}%'


def num(x):
    """A number as a short decimal when it is one (3.5), else a fraction with its decimal."""
    x = F(x)
    if x.denominator == 1:
        return str(x.numerator)
    if 100 % x.denominator == 0:
        return f'{float(x):.2f}'.rstrip('0').rstrip('.')
    return f'{fr(x)} (about {float(x):.2f})'


def money(x):
    """A signed amount per game: '+$1.50', '−$0.50' or '$0'. Only whole cents."""
    x = F(x)
    cents = x * 100
    need(cents.denominator == 1, 'not whole cents')
    c = int(cents)
    if c == 0:
        return '$0 (break even)'
    sign = '+' if c > 0 else '−'
    c = abs(c)
    amount = f'${c // 100}' if c % 100 == 0 else f'${c // 100}.{c % 100:02d}'
    return f'{sign}{amount}'


def die_name(m):
    return 'fair six-sided die' if m == 6 else f'fair {m}-sided die'


def dice_name(m):
    return 'fair six-sided dice' if m == 6 else f'fair {m}-sided dice'


def face_list(m):
    return f'1 to {m}'


# ---------------------------------------------------------------- basics: counting outcomes

def basics_all_same(r):
    kind = r.choice(['coin', 'die', 'spinner'])
    n = r.choice([2, 3, 4])
    if kind == 'coin':
        k, side = 2, r.choice(['heads', 'tails'])
        prompt = f'{cap(w(n))} fair coins are tossed. What is the chance all {w(n)} land {side}?'
        what = f'all {side}'
    elif kind == 'die':
        k, face = 6, r.randint(1, 6)
        prompt = f'{cap(w(n))} fair six-sided dice are rolled. What is the chance all {w(n)} show a {face}?'
        what = f'all {face}s'
    else:
        k = r.choice([3, 4, 5])
        prompt = f'A spinner has {w(k)} equal sections, one of them red. It is spun {w(n)} times. What is the chance it lands on red every time?'
        what = 'red every time'
    total = k ** n
    unordered = comb(n + k - 1, n)
    return {
        'title': 'All the same',
        'prompt': prompt,
        'right': (fr(F(1, total)), F(1, total)),
        'reason': f'Each try has {w(k)} equally likely results, so {w(n)} tries have {k}{sup(n)} = {total} equally likely outcomes, and just one is {what}.',
        'wrongs': [
            (fr(F(1, k)), F(1, k), 'that\'s a single try.'),
            (fr(F(1, unordered)), F(1, unordered), 'counted outcomes that differ only in order, like HT and TH, as one.'),
            (fr(F(1, k * n)), F(1, k * n), f'added {w(k)} outcomes per try, {k * n}, instead of multiplying, {total}.'),
        ],
        'moral': 'Outcomes multiply: list them in order before you count.',
        'params': {'k': k, 'n': n}, 'prob': True, 'steps': 1, 'outcomes': total,
    }


SUPS = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')


def sup(n):
    return str(n).translate(SUPS)


def power(base, n):
    """(1/6)³, or just (1/6) for a first power."""
    return base if n == 1 else f'{base}{sup(n)}'


def basics_at_least(r):
    m = r.choice([6, 8, 10, 12, 20])
    t = r.randint(2, m - 1)
    right = F(m - t + 1, m)
    return {
        'title': 'At least',
        'prompt': f'A {die_name(m)}, numbered {face_list(m)}, is rolled. What is the chance it shows {t} or more?',
        'right': (fr(right), right),
        'reason': (f'The faces {t}, {t + 1}, …, {m} make {m - t + 1} of the {m} equally likely faces.' if m - t + 1 > 6
                   else f'The faces {", ".join(str(i) for i in range(t, m + 1))} make {m - t + 1} of the {m} equally likely faces.'),
        'wrongs': [
            (fr(F(m - t, m)), F(m - t, m), f'left out {t} itself: "or more" includes it.'),
            (fr(F(1, m)), F(1, m), f'counted only the {t}.'),
            (fr(F(t - 1, m)), F(t - 1, m), f'counted the faces below {t} instead.'),
        ],
        'moral': '"Or more" includes the number itself: count the faces.',
        'params': {'m': m, 't': t}, 'prob': True, 'steps': 1, 'outcomes': m,
    }


def basics_dice_sum(r):
    m = r.choice([4, 6, 6, 8])
    s = r.randint(3, 2 * m - 1)
    ways = sum(1 for a in range(1, m + 1) for b in range(1, m + 1) if a + b == s)
    unordered = sum(1 for a in range(1, m + 1) for b in range(a, m + 1) if a + b == s)
    pairs = [(a, s - a) for a in range(1, m + 1) if 1 <= s - a <= m]
    shown = ', '.join(f'{a}+{b}' for a, b in pairs)
    right = F(ways, m * m)
    return {
        'title': 'The sum of two dice',
        'prompt': f'Two {dice_name(m)} are rolled. What is the chance the two numbers add up to {s}?',
        'right': (fr(right), right),
        'reason': f'There are {m} × {m} = {m * m} equally likely ordered outcomes, and {ways} of them add up to {s}: {shown}.',
        'wrongs': [
            (fr(F(1, 2 * m - 1)), F(1, 2 * m - 1), f'treated the {2 * m - 1} possible sums as equally likely: middle sums have more ways to happen.'),
            (fr(F(unordered, m * m)), F(unordered, m * m), 'counted pairs like 3+4 and 4+3 as one way, though they are two outcomes.'),
            (fr(F(unordered, m * (m + 1) // 2)), F(unordered, m * (m + 1) // 2), f'listed the {m * (m + 1) // 2} unordered pairs as if they were equally likely; doubles are less likely than mixed pairs.'),
        ],
        'moral': 'Count ordered outcomes: 3 then 4 and 4 then 3 are different rolls.',
        'params': {'m': m, 's': s}, 'prob': True, 'steps': 2, 'outcomes': m * m,
    }


# ---------------------------------------------------------------- complements: "at least one"

def comp_coins(r):
    n = r.choice([2, 3, 4, 5])
    kind = r.choice(['coin', 'even'])
    if kind == 'coin':
        side = r.choice(['heads', 'tails'])
        prompt = f'{cap(w(n))} fair coins are tossed. What is the chance at least one lands {side}?'
        none = f'none land {side}'
        one = 'that\'s one coin.'
        merged = f'counted outcomes by how many land {side}, as if HT and TH were one outcome.'
    else:
        prompt = f'{cap(w(n))} fair six-sided dice are rolled. What is the chance at least one shows an even number?'
        none = 'all are odd'
        one = 'that\'s one die.'
        merged = 'counted outcomes by how many dice are even, as if order didn\'t matter.'
    right = 1 - F(1, 2 ** n)
    return {
        'title': 'At least one',
        'prompt': prompt,
        'right': (fr(right), right),
        'reason': f'The only way to fail is that {none}, with chance (1/2){sup(n)} = 1/{2 ** n}. So the chance is 1 − 1/{2 ** n} = {fr(right)}.',
        'wrongs': [
            ('1/2', F(1, 2), one),
            (fr(F(1, 2 ** n)), F(1, 2 ** n), 'that\'s the chance that every one does, not at least one.'),
            (fr(F(n, n + 1)), F(n, n + 1), merged),
        ],
        'moral': '"At least one" is easiest as 1 minus "none".',
        'params': {'n': n, 'kind': kind}, 'prob': True, 'steps': 2, 'outcomes': 2 ** n,
    }


def comp_dice(r):
    m = r.choice([4, 6, 6, 8, 10, 12])
    n = r.choice([2, 3, 4])
    face = r.randint(1, m)
    right = 1 - F(m - 1, m) ** n
    return {
        'title': 'At least one',
        'prompt': f'{cap(w(n))} {dice_name(m)} are rolled. What is the chance at least one shows a {face}?',
        'right': (fr(right), right),
        'reason': f'Each die misses the {face} with chance {m - 1}/{m}, so all {w(n)} miss with chance ({m - 1}/{m}){sup(n)} = {fr(F(m - 1, m) ** n)}. At least one {face} is 1 − that = {fr(right)}.',
        'wrongs': [
            (fr(F(n, m)), F(n, m), f'added 1/{m} for each die, which counts the rolls with two {face}s more than once.'),
            (fr(F(1, m) ** n), F(1, m) ** n, f'that\'s every die showing a {face}.'),
            (fr(F(1, m)), F(1, m), 'that\'s one die.'),
        ],
        'moral': '"At least one" is 1 minus "none", not a sum.',
        'params': {'m': m, 'n': n, 'face': face}, 'prob': True, 'steps': 2, 'outcomes': m ** n,
    }


TRIES = [
    ('A basketball player makes each long shot with chance {p}, independently. She takes {n} shots. What is the chance she makes at least one?', 'shot'),
    ('A seed sprouts with chance {p}, independently of the others. You plant {n} seeds. What is the chance at least one sprouts?', 'seed'),
    ('A website is down on a given day with chance {p}, independently of other days. What is the chance it is down at least once in {n} days?', 'day'),
    ('Each email you send gets a reply with chance {p}, independently. You send {n} emails. What is the chance of at least one reply?', 'email'),
]


def comp_tries(r):
    k = r.randint(3, 10)
    n = r.randint(2, 6)
    p = F(1, k)
    text, unit = r.choice(TRIES)
    right = 1 - (1 - p) ** n
    return {
        'title': 'At least once',
        'prompt': text.format(p=fr(p), n=w(n)),
        'right': (fr(right), right),
        'reason': f'Each {unit} fails with chance {k - 1}/{k}, so all {w(n)} fail with chance ({k - 1}/{k}){sup(n)}. At least one success is 1 − ({k - 1}/{k}){sup(n)} = {fr(right)}.',
        'wrongs': [
            (fr(n * p), n * p, f'added 1/{k} for each {unit}, which counts outcomes with two successes twice.'),
            (fr(p ** n), p ** n, f'that\'s every {unit} succeeding.'),
            (fr(1 - p ** n), 1 - p ** n, 'that\'s "not every one succeeds", which isn\'t "at least one succeeds".'),
        ],
        'moral': 'Chances of separate tries don\'t add: work out "none" and subtract.',
        'params': {'k': k, 'n': n}, 'prob': True, 'steps': 3, 'outcomes': k ** n,
    }


# ---------------------------------------------------------------- independence

def ind_coin_streak(r):
    n = r.randint(3, 8)
    side = r.choice(['heads', 'tails'])
    other = 'tails' if side == 'heads' else 'heads'
    return {
        'title': 'On a streak',
        'prompt': f'A fair coin has landed {side} {w(n)} times in a row. What is the chance the next toss lands {side}?',
        'right': ('1/2', F(1, 2)),
        'reason': 'The coin has no memory: every toss is still 1/2, whatever came before.',
        'wrongs': [
            (f'Less than 1/2: {other} is due', ('lt', F(1, 2)), 'the gambler\'s fallacy: nothing makes the coin "owe" you a result.'),
            (f'More than 1/2: {side} is on a roll', ('gt', F(1, 2)), 'the hot-hand fallacy: a fair coin has no streaks to keep up.'),
            (fr(F(1, 2 ** (n + 1))), F(1, 2 ** (n + 1)), f'that\'s the chance of {w(n + 1)} {side} in a row, seen from before the first toss.'),
        ],
        'moral': 'Independent tosses don\'t remember the past.',
        'params': {'n': n}, 'prob': True, 'steps': 1, 'outcomes': 2,
    }


def ind_drought(r):
    m = r.choice([4, 6, 6, 8])
    face = r.randint(1, m)
    n = r.randint(2, 4)
    run = F(m - 1, m) ** n
    return {
        'title': 'Overdue?',
        'prompt': f'A {die_name(m)} has been rolled {w(n)} times without a {face}. What is the chance the next roll is a {face}?',
        'right': (fr(F(1, m)), F(1, m)),
        'reason': f'Each roll is independent: the next one shows a {face} with chance 1/{m}, whatever happened before.',
        'wrongs': [
            (f'More than 1/{m}: a {face} is overdue', ('gt', F(1, m)), 'the gambler\'s fallacy: the die doesn\'t keep track.'),
            (f'Less than 1/{m}: {face}s are cold today', ('lt', F(1, m)), 'a streak fallacy: a fair die has no hot or cold spells.'),
            (fr(run), run, f'that\'s the chance of the whole run of {w(n)} rolls with no {face}, not of the next roll.'),
        ],
        'moral': 'A fair die is never "due".',
        'params': {'m': m, 'face': face, 'n': n}, 'prob': True, 'steps': 1, 'outcomes': m,
    }


PAIRS = [
    ('Two machines break down independently. On a given day, machine A breaks down with chance {a} and machine B with chance {b}. What is the chance both break down that day?', 'both break down'),
    ('Two friends in different cities each check the weather. The chance of rain is {a} in one city and {b} in the other, independently. What is the chance it rains in both?', 'rain in both'),
    ('A quiz has two independent bonus questions. You guess the first right with chance {a} and the second with chance {b}. What is the chance you get both?', 'get both'),
]


def ind_both(r):
    a = F(r.randint(1, 4), r.choice([5, 6, 8, 10]))
    b = F(r.randint(1, 4), r.choice([3, 4, 5, 10]))
    need(a < 1 and b < 1 and a != b, 'same or certain')
    text, _ = r.choice(PAIRS)
    right = a * b
    return {
        'title': 'Both',
        'prompt': text.format(a=fr(a), b=fr(b)),
        'right': (fr(right), right),
        'reason': f'For independent events, "both" multiplies: {fr(a)} × {fr(b)} = {fr(right)}.',
        'wrongs': [
            (fr(a + b), a + b, 'added the chances: adding is for "either", and even then only without overlap.'),
            (fr((a + b) / 2), (a + b) / 2, 'averaged them.'),
            (fr(a + b - a * b), a + b - a * b, 'that\'s the chance of at least one of them, not both.'),
        ],
        'moral': '"Both" for independent events multiplies; it never adds.',
        'params': {'a': [a.numerator, a.denominator], 'b': [b.numerator, b.denominator]}, 'prob': True, 'steps': 1, 'outcomes': a.denominator * b.denominator,
    }


def ind_no_replace(r):
    kind = r.choice(['bag', 'bag', 'cards'])
    if kind == 'bag':
        red = r.randint(2, 6)
        blue = r.randint(2, 8)
        n = red + blue
        prompt = f'A bag holds {red} red and {blue} blue marbles. You draw two without putting the first back. What is the chance both are red?'
        thing = 'red marble'
    else:
        red, n, name = r.choice([(4, 52, 'aces'), (13, 52, 'hearts'), (12, 52, 'face cards'), (26, 52, 'red cards')])
        prompt = f'Two cards are dealt from a shuffled standard 52-card deck. What is the chance both are {name}?'
        thing = name[:-1]
    right = F(red, n) * F(red - 1, n - 1)
    return {
        'title': 'Without putting it back',
        'prompt': prompt,
        'right': (fr(right), right),
        'reason': f'The first is a {thing} with chance {red}/{n}. Then {red - 1} of the {n - 1} left are, so: {red}/{n} × {red - 1}/{n - 1} = {fr(right)}.',
        'wrongs': [
            (fr(F(red, n) ** 2), F(red, n) ** 2, 'treated the draws as independent, but the first draw changes what\'s left.'),
            (fr(F(red * (red - 1), n * n)), F(red * (red - 1), n * n), 'took one fewer for the second draw on top, but forgot there is one fewer in all.'),
            (fr(F(red - 1, n - 1)), F(red - 1, n - 1), 'that\'s only the second draw, once the first is known to match.'),
        ],
        'moral': 'Without replacement, the second draw depends on the first.',
        'params': {'red': red, 'n': n}, 'prob': True, 'steps': 2, 'outcomes': n * (n - 1),
    }


# ---------------------------------------------------------------- addition: "or"

def add_die(r):
    m = r.choice([6, 8, 10, 12])
    parity = r.choice(['even', 'odd'])
    t = r.randint(2, m - 2)
    above = r.choice([True, False])
    A = [i for i in range(1, m + 1) if i % 2 == (0 if parity == 'even' else 1)]
    B = [i for i in range(1, m + 1) if (i > t if above else i < t)]
    both = [i for i in A if i in B]
    union = sorted(set(A) | set(B))
    need(both and len(union) < m, 'no overlap, or everything')
    bdesc = f'greater than {t}' if above else f'less than {t}'
    right = F(len(union), m)
    bigger = max(len(A), len(B))
    return {
        'title': 'This or that',
        'prompt': f'A {die_name(m)}, numbered {face_list(m)}, is rolled. What is the chance it is {parity} or {bdesc}?',
        'right': (fr(right), right),
        'reason': f'{cap(parity)}: {len(A)} faces. {cap(bdesc)}: {len(B)} faces. {len(both)} {"is" if len(both) == 1 else "are"} both ({", ".join(map(str, both))}), so together {len(A)} + {len(B)} − {len(both)} = {len(union)} of {m}.',
        'wrongs': [
            (fr(F(len(A) + len(B), m)), F(len(A) + len(B), m), f'added them, counting {", ".join(map(str, both))} twice.'),
            (fr(F(len(both), m)), F(len(both), m), f'that\'s {parity} and {bdesc}, not "or".'),
            (fr(F(bigger, m)), F(bigger, m), 'counted only one of the two events.'),
        ],
        'moral': 'P(A or B) = P(A) + P(B) − P(A and B).',
        'params': {'m': m, 'parity': parity, 't': t, 'above': above}, 'prob': True, 'steps': 2, 'outcomes': m,
    }


SUITS = ['hearts', 'diamonds', 'clubs', 'spades']
RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
CARD_A = [('a heart', 'suit', 'hearts'), ('a spade', 'suit', 'spades'), ('red', 'color', 'red'), ('black', 'color', 'black')]
CARD_B = [('a face card (jack, queen or king)', 'face', None), ('an ace', 'rank', 'A'), ('a king or a queen', 'kq', None), ('a number card from 2 to 5', 'low', None)]


def card_test(kind, arg):
    if kind == 'suit':
        return lambda s, k: s == arg
    if kind == 'color':
        return lambda s, k: (s in ('hearts', 'diamonds')) == (arg == 'red')
    if kind == 'face':
        return lambda s, k: k in ('J', 'Q', 'K')
    if kind == 'rank':
        return lambda s, k: k == arg
    if kind == 'kq':
        return lambda s, k: k in ('K', 'Q')
    if kind == 'low':
        return lambda s, k: k in ('2', '3', '4', '5')
    raise ValueError(kind)


DECK = [(s, k) for s in SUITS for k in RANKS]


def add_cards(r):
    adesc, akind, aarg = r.choice(CARD_A)
    bdesc, bkind, barg = r.choice(CARD_B)
    fa, fb = card_test(akind, aarg), card_test(bkind, barg)
    nA = sum(fa(*c) for c in DECK)
    nB = sum(fb(*c) for c in DECK)
    nAB = sum(fa(*c) and fb(*c) for c in DECK)
    right = F(nA + nB - nAB, 52)
    return {
        'title': 'This or that',
        'prompt': f'One card is drawn from a shuffled standard 52-card deck. What is the chance it is {adesc} or {bdesc}?',
        'right': (fr(right), right),
        'reason': f'{cap(adesc)}: {nA} cards. {cap(bdesc.split(" (")[0])}: {nB} cards. {nAB} are both, so {nA} + {nB} − {nAB} = {nA + nB - nAB} of 52.',
        'wrongs': [
            (fr(F(nA + nB, 52)), F(nA + nB, 52), f'added {nA} + {nB}, counting the {nAB} cards that are both twice.'),
            (fr(F(nAB, 52)), F(nAB, 52), 'that\'s "and", not "or".'),
            (fr(F(max(nA, nB), 52)), F(max(nA, nB), 52), 'counted only one of the two.'),
        ],
        'moral': 'For "or", subtract what you counted twice.',
        'params': {'a': [akind, aarg], 'b': [bkind, barg]}, 'prob': True, 'steps': 2, 'outcomes': 52,
    }


def add_two_dice(r):
    s = r.randint(8, 11)
    kind = r.choice(['doubles', 'six'])
    if kind == 'doubles':
        bdesc, bshort, btest = 'both dice show the same number', 'are doubles', (lambda a, b: a == b)
    else:
        bdesc, bshort, btest = 'the first die shows a 6', 'have a 6 on the first die', (lambda a, b: a == 6)
    outs = [(a, b) for a in range(1, 7) for b in range(1, 7)]
    nA = sum(a + b >= s for a, b in outs)
    nB = sum(btest(a, b) for a, b in outs)
    nAB = sum(a + b >= s and btest(a, b) for a, b in outs)
    right = F(nA + nB - nAB, 36)
    return {
        'title': 'This or that',
        'prompt': f'Two fair six-sided dice are rolled. What is the chance the sum is {s} or more, or {bdesc}?',
        'right': (fr(right), right),
        'reason': f'Of the 36 ordered outcomes, {nA} have a sum of {s} or more and {nB} {bshort}; {nAB} are both. So {nA} + {nB} − {nAB} = {nA + nB - nAB} of 36.',
        'wrongs': [
            (fr(F(nA + nB, 36)), F(nA + nB, 36), f'added them, counting the {nAB} outcomes that are both twice.'),
            (fr(F(nAB, 36)), F(nAB, 36), 'that\'s both at once, not either one.'),
            (fr(F(max(nA, nB), 36)), F(max(nA, nB), 36), 'counted only one of the two.'),
        ],
        'moral': 'When two events overlap, "or" counts the overlap once.',
        'params': {'s': s, 'kind': kind}, 'prob': True, 'steps': 3, 'outcomes': 36,
    }


# ---------------------------------------------------------------- conditional: "given that"

COND_GIVEN = [
    ('even', 'even numbers', lambda x, t: x % 2 == 0),
    ('odd', 'odd numbers', lambda x, t: x % 2 == 1),
    ('a multiple of 3', 'multiples of 3', lambda x, t: x % 3 == 0),
]


def cond_die(r):
    m = r.choice([6, 8, 10, 12, 20])
    gdesc, gplural, gtest = r.choice(COND_GIVEN)
    t = r.randint(2, m - 2)
    above = r.choice([True, False])
    qdesc = f'greater than {t}' if above else f'less than {t}'
    faces = range(1, m + 1)
    G = [x for x in faces if gtest(x, t)]
    Q = [x for x in faces if (x > t if above else x < t)]
    GQ = [x for x in G if x in Q]
    need(GQ and len(GQ) < len(G), 'certain or impossible')
    right = F(len(GQ), len(G))
    listed = ', '.join(map(str, G)) if len(G) <= 7 else f'{G[0]}, {G[1]}, …, {G[-1]}'
    return {
        'title': 'Given that',
        'prompt': f'A {die_name(m)}, numbered {face_list(m)}, is rolled. You\'re told the result is {gdesc}. What is the chance it is {qdesc}?',
        'right': (fr(right), right),
        'reason': f'Only the {len(G)} {gplural} count now ({listed}), and {len(GQ)} of them {"is" if len(GQ) == 1 else "are"} {qdesc}: {len(GQ)}/{len(G)}' + (f' = {fr(right)}.' if right.denominator != len(G) else '.'),
        'wrongs': [
            (fr(F(len(Q), m)), F(len(Q), m), 'ignored what you were told: that\'s for any roll.'),
            (fr(F(len(GQ), len(Q))), F(len(GQ), len(Q)), f'turned it around: that\'s the chance it is {gdesc}, given it is {qdesc}.'),
            (fr(F(len(GQ), m)), F(len(GQ), m), f'that\'s the chance it is both {gdesc} and {qdesc}, out of every roll.'),
        ],
        'moral': '"Given that" shrinks the world to the cases you were told about.',
        'params': {'m': m, 'g': gdesc, 't': t, 'above': above}, 'prob': True, 'steps': 2, 'outcomes': m,
    }


def cond_dice(r):
    s = r.randint(4, 10)
    k = r.randint(max(1, s - 6), min(6, s - 1))
    ways = sum(1 for a in range(1, 7) if 1 <= s - a <= 6)
    right = F(1, ways)
    pairs = ', '.join(f'{a}+{s - a}' for a in range(1, 7) if 1 <= s - a <= 6)
    return {
        'title': 'Given the sum',
        'prompt': f'Two fair six-sided dice are rolled, a red one and then a blue one. The sum is {s}. What is the chance the red die shows {k}?',
        'right': (fr(right), right),
        'reason': f'Only the {ways} equally likely outcomes with sum {s} are left: {pairs} (red first). Exactly one has a red {k}.',
        'wrongs': [
            ('1/6', F(1, 6), f'turned it around: that\'s the chance the sum is {s} given a red {k}, or the red die with no information.'),
            ('1/36', F(1, 36), 'that\'s the chance of this exact roll before you knew the sum.'),
            (fr(F(ways, 36)), F(ways, 36), f'that\'s the chance of a sum of {s}, which you already know happened.'),
        ],
        'moral': 'Once you know something, count only the outcomes that fit it.',
        'params': {'s': s, 'k': k}, 'prob': True, 'steps': 2, 'outcomes': 36,
    }


TABLES = [
    ('students', 'drink coffee daily', 'passed the exam', 'Among the students who drink coffee daily, what fraction passed the exam?', 'passed, among the coffee drinkers', 'drank coffee, among those who passed'),
    ('patients', 'took the new drug', 'recovered within a week', 'Among the patients who took the new drug, what fraction recovered within a week?', 'recovered, among those who took the drug', 'took the drug, among those who recovered'),
    ('runners', 'trained with a coach', 'finished under four hours', 'Among the runners who trained with a coach, what fraction finished under four hours?', 'finished under four hours, among the coached runners', 'had a coach, among those who finished under four hours'),
    ('customers', 'used a coupon', 'bought again within a month', 'Among the customers who used a coupon, what fraction bought again within a month?', 'bought again, among coupon users', 'used a coupon, among those who bought again'),
]


def cond_table(r):
    group, adesc, bdesc, question, want, reversed_ = r.choice(TABLES)
    N = r.choice([100, 120, 150, 200, 240, 300])
    a = r.randrange(N // 5, N * 3 // 5, 5)
    b = r.randrange(N // 5, N * 3 // 5, 5)
    ab = r.randrange(5, min(a, b), 5)
    need(a != b and a + b - ab <= N, 'counts don\'t fit')
    right = F(ab, a)
    return {
        'title': 'Which way round?',
        'prompt': f'Of {N} {group}, {a} {adesc} and {b} {bdesc}; {ab} did both. {question}',
        'right': (fr(right), right),
        'reason': f'Look only at the {a} who {adesc}: {ab} of them {bdesc}, so {ab}/{a} = {fr(right)}.',
        'wrongs': [
            (fr(F(ab, b)), F(ab, b), f'turned it around: that\'s the fraction who {reversed_.split(",")[0]}, {reversed_.split(", ", 1)[1]}.'),
            (fr(F(ab, N)), F(ab, N), f'divided by all {N}: that\'s the fraction who did both.'),
            (fr(F(b, N)), F(b, N), f'ignored the "among": that\'s the fraction of all {N}.'),
        ],
        'moral': 'P(A given B) and P(B given A) are different questions.',
        'params': {'N': N, 'a': a, 'b': b, 'ab': ab}, 'prob': True, 'steps': 2, 'outcomes': N,
    }


def cond_at_least_one(r):
    kind = r.choice(['coins', 'coins', 'dice'])
    if kind == 'coins':
        n = r.choice([2, 3, 4])
        prompt = f'{cap(w(n))} fair coins are tossed, and you\'re told at least one landed heads. What is the chance all {w(n)} landed heads?'
        total, left = 2 ** n, 2 ** n - 1
        right = F(1, left)
        reason = f'Of the {total} equally likely outcomes, only all tails is ruled out, leaving {left}. One of them is all heads: 1/{left}.'
        wrongs = [
            (fr(F(1, total)), F(1, total), 'ignored what you were told: that\'s before you knew anything.'),
            (fr(F(1, 2 ** (n - 1))), F(1, 2 ** (n - 1)), 'treated the known head as one particular coin, but you don\'t know which one it was.'),
            (fr(F(1, n)), F(1, n), 'counted outcomes by how many heads, as if those were equally likely.'),
        ]
        params, outcomes = {'kind': kind, 'n': n}, total
    else:
        m = r.choice([4, 6, 8])
        face = r.randint(1, m)
        left = 2 * m - 1
        prompt = f'Two {dice_name(m)} are rolled, and you\'re told at least one shows a {face}. What is the chance both show a {face}?'
        right = F(1, left)
        reason = f'Of the {m * m} ordered outcomes, {left} have at least one {face}: {m} with a {face} on the first die, plus {m} on the second, minus the double {face}, which was counted twice. One of the {left} is the double {face}: 1/{left}.'
        wrongs = [
            (fr(F(1, m * m)), F(1, m * m), 'ignored what you were told: that\'s before you knew anything.'),
            (fr(F(1, m)), F(1, m), 'treated the known one as a particular die, but you don\'t know which one it was.'),
            ('1/2', F(1, 2), 'thought the other die either matches or doesn\'t, as if those were equally likely.'),
        ]
        params, outcomes = {'kind': kind, 'm': m, 'face': face}, m * m
    return {
        'title': 'At least one, given',
        'prompt': prompt, 'right': (fr(right), right), 'reason': reason, 'wrongs': wrongs,
        'moral': '"At least one" isn\'t "this one": count every outcome that fits.',
        'params': params, 'prob': True, 'steps': 3, 'outcomes': outcomes,
    }


# ---------------------------------------------------------------- expectation

def exp_die(r):
    lo = r.choice([0, 1, 1, 1, 2, 5, 10])
    m = r.choice([4, 6, 8, 10, 12, 20])
    hi = lo + m - 1
    right = F(lo + hi, 2)
    need(right.denominator == 2, 'the average is a face')
    named = f'a {die_name(m)} numbered {lo} to {hi}' if lo != 1 else f'a {die_name(m)}, numbered {face_list(m)}'
    return {
        'title': 'The average roll',
        'prompt': f'You roll {named} many times. What is the average roll, in the long run?',
        'right': (num(right), right),
        'reason': f'Every face is equally likely, so the average is the middle of {lo} and {hi}: ({lo} + {hi})/2 = {num(right)}.',
        'wrongs': [
            (num(F(hi, 2)), F(hi, 2), f'took half the largest face, as if the faces started at 0.'),
            (f'{right + F(1, 2)}, since it must be a face', right + F(1, 2), 'an average needn\'t be a number you can roll.'),
            (str(hi), F(hi), 'gave the largest face.'),
        ],
        'moral': 'An expected value can be a number you never roll.',
        'params': {'lo': lo, 'hi': hi}, 'prob': False, 'steps': 1, 'outcomes': m,
    }


def exp_sum(r):
    m = r.choice([4, 6, 6, 8])
    n = r.choice([2, 3, 4])
    right = F(n * (m + 1), 2)
    return {
        'title': 'The average total',
        'prompt': f'You roll {w(n)} {dice_name(m)} and add them up. What is the average total, in the long run?',
        'right': (num(right), right),
        'reason': f'Averages add: each die averages (1 + {m})/2 = {num(F(m + 1, 2))}, so {w(n)} dice average {n} × {num(F(m + 1, 2))} = {num(right)}.',
        'wrongs': [
            (num(F(m + 1, 2)), F(m + 1, 2), 'that\'s one die.'),
            (num(F(n * m, 2)), F(n * m, 2), f'took the middle of 0 and {m} for each die, but the faces start at 1.'),
            (str(n * m), F(n * m), 'that\'s the largest possible total.'),
        ],
        'moral': 'The average of a sum is the sum of the averages.',
        'params': {'m': m, 'n': n}, 'prob': False, 'steps': 2, 'outcomes': m ** n,
    }


def exp_game(r):
    m = r.choice([6, 6, 8, 10])
    face_count = r.randint(1, 3)
    prize = r.choice([5, 6, 8, 10, 12, 15, 20])
    cost = r.choice([1, 2, 3, 4, 5])
    p = F(face_count, m)
    E = prize * p - cost
    need(prize > cost, 'the prize must beat the cost')
    win = f'a {m}' if face_count == 1 else (f'a {m - 1} or {m}' if face_count == 2 else f'{m - 2} or more')
    return {
        'title': 'Worth playing?',
        'prompt': f'A game costs ${cost} to play. You roll a {die_name(m)}, numbered {face_list(m)}, and win ${prize} if it shows {win}. What do you gain per game on average, after paying?',
        'right': (money(E), E),
        'reason': f'You win ${prize} with chance {fr(p)}, worth {money(prize * p).lstrip("+")} a game on average, and always pay ${cost}: {money(prize * p).lstrip("+")} − ${cost} = {money(E)}.',
        'wrongs': [
            (money(prize * p), prize * p, 'forgot the cost of playing.'),
            (money(prize - cost), F(prize - cost), 'that\'s what you gain when you win, as if you always did.'),
            (money((prize - cost) * p), (prize - cost) * p, 'took off the cost only when you win, but you pay every time.'),
        ],
        'moral': 'Average over every outcome, losses included.',
        'params': {'m': m, 'faces': face_count, 'prize': prize, 'cost': cost}, 'prob': False, 'steps': 2, 'outcomes': m,
    }


WAITS = [
    ('You roll a fair six-sided die until it shows a 6. On average, how many rolls does it take, counting the last one?', 6, 'roll'),
    ('A spinner has {k} equal sections, one red. You spin until it lands on red. On average, how many spins does it take, counting the last one?', None, 'spin'),
    ('Each lottery scratch card wins with chance 1/{k}, independently. You buy cards until one wins. On average, how many cards do you buy, counting the winner?', None, 'card'),
]


def exp_wait(r):
    text, fixed, unit = r.choice(WAITS)
    k = fixed or r.randint(3, 12)
    p = F(1, k)
    median = next(n for n in range(1, 10000) if 1 - (1 - p) ** n >= F(1, 2))
    return {
        'title': 'How long a wait?',
        'prompt': text.format(k=k),
        'right': (str(k), F(k)),
        'reason': f'Each {unit} succeeds with chance 1/{k}, so the wait averages {k} {unit}s. (If E is the average, E = 1 + ({k - 1}/{k})E: one {unit}, then the same wait again if it misses.)',
        'wrongs': [
            (num(F(k, 2)), F(k, 2), 'assumed success comes halfway, on average, but nothing stops a long run of misses.'),
            (str(k - 1), F(k - 1), f'counted only the misses, not the last {unit}.'),
            (str(median), F(median), f'that\'s when you\'re more likely than not to have succeeded: the typical wait is shorter than the average, because a few waits are very long.'),
        ],
        'moral': 'Chance 1 in k means k tries on average, though often fewer.',
        'params': {'k': k}, 'prob': False, 'steps': 3, 'outcomes': k,
    }


# ---------------------------------------------------------------- Bayes

def bayes_bags(r):
    na, nb = r.sample([4, 5, 6, 8, 10, 12], 2)
    ra = r.randint(1, na - 1)
    rb = r.randint(1, nb - 1)
    pa, pb = F(ra, na), F(rb, nb)
    right = pa / (pa + pb)
    return {
        'title': 'Which bag?',
        'prompt': f'Bag A holds {na} marbles, {ra} of them red. Bag B holds {nb} marbles, {rb} of them red. You toss a coin to pick a bag, then draw a marble: it\'s red. What is the chance you picked bag A?',
        'right': (fr(right), right),
        'reason': f'A red marble from A has chance 1/2 × {ra}/{na} = {fr(pa / 2)}; from B, 1/2 × {rb}/{nb} = {fr(pb / 2)}. A\'s share of the red draws: {fr(pa / 2)} ÷ ({fr(pa / 2)} + {fr(pb / 2)}) = {fr(right)}.',
        'wrongs': [
            (fr(pa), pa, 'turned it around: that\'s the chance of red, given bag A.'),
            ('1/2', F(1, 2), 'ignored the red marble: that\'s before you drew.'),
            (fr(F(ra, ra + rb)), F(ra, ra + rb), 'counted red marbles as if every marble were equally likely, but a marble in the smaller bag is more likely to be drawn.'),
        ],
        'moral': 'Weigh each way the evidence could have happened.',
        'params': {'na': na, 'ra': ra, 'nb': nb, 'rb': rb}, 'prob': True, 'steps': 3, 'outcomes': na * nb * 2,
    }


def counts_base(*probs):
    """The smallest group, 1,000 to 1,000,000 people, in which every count is whole."""
    for base in (1000, 10000, 100000, 1000000):
        if all((base * p).denominator == 1 for p in probs):
            return base
    raise Skip('no whole counts')


def bayes_test(r):
    N = r.choice([20, 25, 50, 100])
    sens = F(r.choice([80, 85, 90, 95, 98, 99]), 100)
    fp = F(r.choice([2, 3, 5, 8, 9, 10]), 100)
    prev = F(1, N)
    post = prev * sens / (prev * sens + (1 - prev) * fp)
    base = counts_base(prev * sens, (1 - prev) * fp)
    sick, tp, healthy, fpos = (int(x) for x in (base * prev, base * prev * sens, base * (1 - prev), base * (1 - prev) * fp))
    return {
        'title': 'A positive test',
        'prompt': f'A condition affects 1 in {N} people. A test catches {int(sens * 100)}% of cases, but also flags {int(fp * 100)}% of healthy people. You test positive. About how likely are you to have it?',
        'right': (pct(post), post),
        'reason': f'Think of {base:,} people: {sick:,} have it and {tp:,} of them test positive; {healthy:,} don\'t, and {fpos:,} of them test positive. So {tp:,} of the {tp + fpos:,} positives have it: {pct(post).lower()}.',
        'wrongs': [
            (pct(sens), sens, 'turned it around: that\'s the chance someone who has it tests positive.'),
            (pct(1 - fp), 1 - fp, 'that\'s the chance a healthy person tests negative.'),
            (pct(prev), prev, 'ignored the test result: that\'s the chance before the test.'),
        ],
        'moral': 'A positive test means less than it seems when the condition is rare: think in counts.',
        'params': {'N': N, 'sens': int(sens * 100), 'fp': int(fp * 100)}, 'prob': True, 'steps': 4, 'outcomes': 4,
    }


def bayes_machines(r):
    share = F(r.choice([20, 25, 30, 40, 60, 70, 75, 80]), 100)
    da = F(r.choice([1, 2, 3, 4, 5, 6, 8]), 100)
    db = F(r.choice([1, 2, 3, 4, 5, 6, 8]), 100)
    need(da != db, 'same defect rate')
    post = share * da / (share * da + (1 - share) * db)
    base = counts_base(share * da, (1 - share) * db)
    return {
        'title': 'Which machine?',
        'prompt': f'Machine A makes {int(share * 100)}% of a factory\'s parts, and {int(da * 100)}% of its parts are faulty. Machine B makes the rest, and {int(db * 100)}% of its parts are faulty. A part is faulty. About how likely is it that machine A made it?',
        'right': (pct(post), post),
        'reason': f'Of {base:,} parts, A makes {int(base * share):,} with {int(base * share * da):,} faulty, and B makes {int(base * (1 - share)):,} with {int(base * (1 - share) * db):,} faulty. A made {int(base * share * da):,} of the {int(base * (share * da + (1 - share) * db)):,} faulty parts: {pct(post).lower()}.',
        'wrongs': [
            (pct(da), da, 'turned it around: that\'s the chance a part from A is faulty.'),
            (pct(share), share, 'ignored that the part is faulty: that\'s A\'s share of all parts.'),
            (pct(share * da), share * da, 'that\'s the share of all parts that are both from A and faulty.'),
        ],
        'moral': 'To reason backwards from evidence, compare the ways it could have arisen.',
        'params': {'share': int(share * 100), 'da': int(da * 100), 'db': int(db * 100)}, 'prob': True, 'steps': 4, 'outcomes': 4,
    }


# ---------------------------------------------------------------- birthdays: pairs, not people

PAIR_TEXT = [
    ('{k} people meet, and every two of them shake hands once. How many handshakes are there?', 'handshakes'),
    ('{k} teams play a round robin: every team plays every other team once. How many games are there?', 'games'),
    ('{k} people are in a room. How many different pairs of people can be made?', 'pairs'),
]


def bday_pairs(r):
    k = r.randint(4, 30)
    text, unit = r.choice(PAIR_TEXT)
    right = comb(k, 2)
    return {
        'title': 'Count the pairs',
        'prompt': text.format(k=cap(w(k)) if k <= 12 else str(k)),
        'right': (str(right), F(right)),
        'reason': f'Each of the {k} pairs up with {k - 1} others, which counts every pair twice: {k} × {k - 1} ÷ 2 = {right}.',
        'wrongs': [
            (str(k), F(k), 'counted people, not pairs.'),
            (str(k * (k - 1)), F(k * (k - 1)), 'counted each pair twice, once from each side.'),
            (str(k - 1), F(k - 1), 'counted only one person\'s pairs.'),
        ],
        'moral': 'Pairs grow much faster than people: that\'s why shared birthdays are common.',
        'params': {'k': k}, 'prob': False, 'steps': 1, 'outcomes': k,
    }


def bday_dice(r):
    m = r.choice([6, 6, 8, 10, 12])
    n = r.choice([3, 4])
    right = 1 - F(perm(m, n), m ** n)
    return {
        'title': 'Any two the same',
        'prompt': f'{cap(w(n))} {dice_name(m)} are rolled. What is the chance at least two of them show the same number?',
        'right': (fr(right), right),
        'reason': f'All different has chance {m}/{m} × {m - 1}/{m} × … = {fr(F(perm(m, n), m ** n))}, so at least two match with chance 1 − that = {fr(right)}.',
        'wrongs': [
            (fr(F(n - 1, m)), F(n - 1, m), 'compared one die with the others, but any two can match.'),
            (fr(F(comb(n, 2), m)), F(comb(n, 2), m), f'added 1/{m} for each of the {comb(n, 2)} pairs, which counts some outcomes twice.'),
            (fr(F(1, m ** (n - 1))), F(1, m ** (n - 1)), 'that\'s all of them matching.'),
        ],
        'moral': 'Any two can match: count the pairs, not the dice.',
        'params': {'m': m, 'n': n}, 'prob': True, 'steps': 3, 'outcomes': m ** n,
    }


def bday_month(r):
    d, thing, assume = r.choice([
        (12, 'birth month', 'Assume every month is equally likely.'),
        (7, 'day of the week they were born on', 'Assume every day of the week is equally likely.'),
        (10, 'last digit of their phone number', 'Assume every digit is equally likely.'),
        (24, 'hour of the day they were born in', 'Assume every hour is equally likely.'),
    ])
    n = r.randint(3, 5)
    right = 1 - F(perm(d, n), d ** n)
    return {
        'title': 'Any two the same',
        'prompt': f'{cap(w(n))} people meet. What is the chance at least two share a {thing}? {assume}',
        'right': (pct(right), right),
        'reason': f'All different has chance {d}/{d} × {d - 1}/{d} × … ({w(n)} factors) = {fr(F(perm(d, n), d ** n))}, so at least two share with chance 1 − that, {pct(right).lower()}.',
        'wrongs': [
            (pct(F(n - 1, d)), F(n - 1, d), 'compared one person with the others, not every pair.'),
            (pct(F(comb(n, 2), d)), F(comb(n, 2), d), f'added 1/{d} for each of the {comb(n, 2)} pairs, counting overlaps twice.'),
            (pct(F(1, d)), F(1, d), 'that\'s for two particular people.'),
        ],
        'moral': 'Count the pairs, not the people.',
        'params': {'d': d, 'n': n}, 'prob': True, 'steps': 3, 'outcomes': d ** n,
    }


def bday_classic(r):
    k = r.randint(10, 27)
    right = 1 - F(perm(365, k), 365 ** k)
    yours = 1 - F(364, 365) ** (k - 1)
    return {
        'title': 'The birthday problem',
        'prompt': f'There are {k} people in a room. What is the chance at least two share a birthday? Ignore leap years, and assume every day is equally likely.',
        'right': (pct(right), right),
        'reason': f'There are {comb(k, 2)} pairs to match, not {k} people. All different has chance 365/365 × 364/365 × … × {366 - k}/365, so at least one shared birthday is 1 − that, {pct(right).lower()}.',
        'wrongs': [
            (pct(yours), yours, 'compared one person with everyone else: that\'s the chance someone shares one particular birthday, such as yours.'),
            (pct(F(comb(k, 2), 365)), F(comb(k, 2), 365), f'added 1/365 for each of the {comb(k, 2)} pairs, counting overlaps twice.'),
            (pct(F(1, 365)), F(1, 365), 'that\'s for two particular people.'),
        ],
        'moral': 'Count the pairs, not the people.',
        'params': {'k': k}, 'prob': True, 'steps': 3, 'outcomes': 365,
    }


# ---------------------------------------------------------------- distributions: binomial counts

def dist_orders(r):
    n = r.randint(3, 7)
    k = r.randint(2, n - 1)
    right = comb(n, k)
    return {
        'title': 'How many orders?',
        'prompt': f'A coin is tossed {w(n)} times. In how many different orders can exactly {w(k)} heads come up? (HHT and HTH count as different.)',
        'right': (str(right), F(right)),
        'reason': f'Choose which {w(k)} of the {w(n)} tosses are heads: {n} × … × {n - k + 1} ÷ ({k} × … × 1) = {right}.' if k > 2 else f'Choose which two of the {w(n)} tosses are heads: {n} × {n - 1} ÷ 2 = {right}.',
        'wrongs': [
            (str(perm(n, k)), F(perm(n, k)), 'counted the heads as if they were different from each other, so every order was counted several times.'),
            ('1', F(1), 'thought there\'s only one way to get them.'),
            (str(n), F(n), 'counted the places for a single head.'),
        ],
        'moral': 'Count the orders: they\'re the binomial coefficient.',
        'params': {'n': n, 'k': k}, 'prob': False, 'steps': 2, 'outcomes': 2 ** n,
    }


def dist_coins(r):
    n = r.randint(3, 6)
    k = r.randint(1, n - 1)
    right = F(comb(n, k), 2 ** n)
    return {
        'title': 'Exactly so many',
        'prompt': f'{cap(w(n))} fair coins are tossed. What is the chance exactly {w(k)} land heads?',
        'right': (fr(right), right),
        'reason': f'Each order of heads and tails has chance 1/{2 ** n}, and {comb(n, k)} orders have exactly {w(k)} heads: {comb(n, k)}/{2 ** n} = {fr(right)}.',
        'wrongs': [
            (fr(F(1, 2 ** n)), F(1, 2 ** n), f'counted only one order, but {comb(n, k)} orders give {w(k)} heads.'),
            (fr(F(k, n)), F(k, n), 'that\'s the share of the coins, not a chance.'),
            (fr(F(1, n + 1)), F(1, n + 1), f'treated the {w(n + 1)} possible head counts as equally likely.'),
        ],
        'moral': 'A binomial chance needs its order factor.',
        'params': {'n': n, 'k': k}, 'prob': True, 'steps': 2, 'outcomes': 2 ** n,
    }


def dist_dice(r):
    n = r.choice([3, 4, 5])
    k = r.randint(1, n - 1)
    face = r.randint(1, 6)
    p, q = F(1, 6), F(5, 6)
    right = comb(n, k) * p ** k * q ** (n - k)
    return {
        'title': 'Exactly so many',
        'prompt': f'{cap(w(n))} fair six-sided dice are rolled. What is the chance exactly {w(k)} of them {"shows" if k == 1 else "show"} a {face}?',
        'right': (fr(right), right),
        'reason': f'One particular order has chance {power("(1/6)", k)} × {power("(5/6)", n - k)}, and there are {comb(n, k)} orders: {comb(n, k)} × {power("(1/6)", k)} × {power("(5/6)", n - k)} = {fr(right)}.',
        'wrongs': [
            (fr(p ** k * q ** (n - k)), p ** k * q ** (n - k), f'counted only one order, but {comb(n, k)} orders give {w(k)} {face}{"" if k == 1 else "s"}.'),
            (fr(comb(n, k) * p ** k), comb(n, k) * p ** k, f'forgot that the other dice must not show a {face}.'),
            (fr(p ** k), p ** k, 'forgot both the order factor and the other dice.'),
        ],
        'moral': 'Exactly k: the order factor, the hits, and the misses.',
        'params': {'n': n, 'k': k}, 'prob': True, 'steps': 3, 'outcomes': 6 ** n,
    }


def dist_shots(r):
    p = r.choice([F(3, 4), F(4, 5), F(2, 3), F(7, 10), F(9, 10), F(3, 5)])
    n = r.choice([3, 4, 5])
    k = r.randint(1, n - 1)
    q = 1 - p
    right = comb(n, k) * p ** k * q ** (n - k)
    need(right >= F(5, 100), 'too unlikely to read clearly in percent')
    return {
        'title': 'Free throws',
        'prompt': f'A player makes each free throw with chance {fr(p)}, independently. She takes {w(n)}. About how likely is it that she makes exactly {w(k)}?',
        'right': (pct(right), right),
        'reason': f'One order has chance {power(f"({fr(p)})", k)} × {power(f"({fr(q)})", n - k)}, and {comb(n, k)} orders give {w(k)} {"make" if k == 1 else "makes"}: {comb(n, k)} × that = {fr(right)}, {pct(right).lower()}.',
        'wrongs': [
            (pct(p ** k * q ** (n - k)), p ** k * q ** (n - k), f'counted only one order, but {comb(n, k)} orders give {w(k)} {"make" if k == 1 else "makes"}.'),
            (pct(p ** k), p ** k, 'forgot that the other throws must be misses, and the order factor.'),
            (pct(F(k, n)), F(k, n), 'that\'s the share of throws made, not the chance of making exactly that many.'),
        ],
        'moral': 'Exactly k: the order factor, the hits, and the misses.',
        'params': {'p': [p.numerator, p.denominator], 'n': n, 'k': k}, 'prob': True, 'steps': 3, 'outcomes': 2 ** n,
    }


# ---------------------------------------------------------------- Sunday capstones: several ideas at once

def cap_two_tests(r):
    N = r.choice([50, 100, 200, 250])
    sens = F(r.choice([90, 95, 98, 99]), 100)
    fp = F(r.choice([2, 4, 5, 8, 10]), 100)
    prev = F(1, N)
    one = prev * sens / (prev * sens + (1 - prev) * fp)
    two = prev * sens ** 2 / (prev * sens ** 2 + (1 - prev) * fp ** 2)
    base = counts_base(prev * sens ** 2, (1 - prev) * fp ** 2)
    return {
        'title': 'Two positive tests',
        'prompt': f'A condition affects 1 in {N} people. A test catches {int(sens * 100)}% of cases and flags {int(fp * 100)}% of healthy people, and a second run of the test is independent of the first. You test positive twice. About how likely are you to have it?',
        'right': (pct(two), two),
        'reason': f'Of {base:,} people, {int(base * prev):,} have it and {int(base * prev * sens ** 2):,} of them test positive twice; of the {int(base * (1 - prev)):,} who don\'t, {int(base * (1 - prev) * fp ** 2):,} do. So {pct(two).lower()}. One positive alone gives {pct(one).lower()}.',
        'wrongs': [
            (pct(one), one, 'ignored the second test: that\'s after one positive.'),
            (pct(sens ** 2), sens ** 2, 'turned it around: that\'s the chance someone who has it tests positive twice.'),
            (pct(prev), prev, 'ignored both results: that\'s before any test.'),
        ],
        'moral': 'Independent evidence multiplies: a second positive can change everything.',
        'params': {'N': N, 'sens': int(sens * 100), 'fp': int(fp * 100)}, 'prob': True, 'steps': 5, 'outcomes': 8,
    }


def cap_de_mere(r):
    m = r.choice([4, 6, 6, 8])
    n = r.randint(2, 5)
    face = r.randint(1, m)
    ask = r.choice(['more', 'less'])
    first = 1 - F(m - 1, m) ** n
    second = 1 - F(m * m - 1, m * m) ** (m * n)
    need(first != second, 'equal')
    more = 'the first' if first > second else 'the second'
    less = 'the second' if more == 'the first' else 'the first'
    answer = more if ask == 'more' else less
    other = less if answer == more else more
    labels = {'the first': f'At least one {face} in {w(n)} rolls', 'the second': f'At least one double {face} in {m * n} rolls of two dice'}
    return {
        'title': 'A gambler\'s question',
        'prompt': f'Using {dice_name(m)}, which is {ask} likely: at least one {face} in {w(n)} rolls of one die, or at least one double {face} in {m * n} rolls of a pair of dice?',
        'right': (labels[answer], answer),
        'reason': f'At least one {face} in {w(n)} rolls: 1 − ({m - 1}/{m}){sup(n)} ≈ {float(first):.3f}. At least one double {face} in {m * n} rolls: 1 − ({m * m - 1}/{m * m}){sup(m * n)} ≈ {float(second):.3f}. Adding chances makes them look equal ({n}/{m} = {m * n}/{m * m}), but repeated tries overlap.',
        'wrongs': [
            (labels[other], other, f'trusted that {m} times as many tries make up for a chance {m} times smaller, but the overlaps grow too.'),
            ('They\'re equally likely', 'equal', f'added the chances: {n} × 1/{m} = {m * n} × 1/{m * m}, but chances of repeated tries don\'t add.'),
            ('You can\'t tell without rolling', 'unknown', 'chances can be worked out exactly, without any rolling.'),
        ],
        'moral': '"At least one" never adds up: compare 1 minus "none".',
        'params': {'m': m, 'n': n, 'ask': ask}, 'prob': False, 'steps': 5, 'outcomes': m * m,
    }


def cap_expect_vs_chance(r):
    m = r.choice([4, 6, 6, 8, 10])
    n = r.randint(2, min(m, 6))
    face = r.randint(1, m)
    right = 1 - F(m - 1, m) ** n
    exactly_one = n * F(1, m) * F(m - 1, m) ** (n - 1)
    return {
        'title': 'An average isn\'t a chance',
        'prompt': f'You roll {w(n)} {dice_name(m)}. The average number of {face}s you get is {num(F(n, m))}. What is the chance you get at least one {face}?',
        'right': (fr(right), right),
        'reason': f'None has chance ({m - 1}/{m}){sup(n)}, so at least one has 1 − ({m - 1}/{m}){sup(n)} = {fr(right)}. The average, {n}/{m}, also counts the rolls with two or more {face}s extra times, so it\'s larger.',
        'wrongs': [
            (fr(F(n, m)), F(n, m), f'took the average number of {face}s as a chance, but rolls with several {face}s count more than once in it.'),
            (fr(exactly_one), exactly_one, f'that\'s exactly one {face}.'),
            (fr(F(1, m) ** n), F(1, m) ** n, f'that\'s every die showing a {face}.'),
        ],
        'moral': 'The average number of hits isn\'t the chance of a hit.',
        'params': {'m': m, 'n': n}, 'prob': True, 'steps': 4, 'outcomes': m ** n,
    }


SPACES = [(12, 'birth month', 'birth months', 'Assume every month is equally likely.'),
          (7, 'birth weekday', 'birth weekdays', 'Assume every day of the week is equally likely.'),
          (365, 'birthday', 'birthdays', 'Ignore leap years, and assume every day is equally likely.')]


def cap_yours(r):
    d, thing, things, assume = r.choice(SPACES)
    ask = r.choice(['yours', 'any'])
    n_yours = next(n for n in range(1, 10000) if 1 - F(d - 1, d) ** n > F(1, 2))
    n_any = next(n for n in range(2, d + 2) if 1 - F(perm(d, n), d ** n) > F(1, 2))
    half = ceil(F(d, 2))
    if ask == 'yours':
        prompt = f'How many other people must you ask before the chance that at least one shares your {thing} is more than 1/2? {assume}'
        right, reason = n_yours, f'Each person misses your {thing} with chance {d - 1}/{d}, and 1 − ({d - 1}/{d}){sup(n_yours)} is the first to pass 1/2. Matching yours needs one particular match; any two matching has far more pairs to work with.'
        wrongs = [(str(n_any), F(n_any), f'that\'s the group size where any two share a {thing}; matching yours is much harder.'),
                  (str(half), F(half), f'took half of the {d} {things}, but people can repeat {things}, so it takes more.'),
                  (str(d), F(d), f'thought you need as many people as {things}.')]
    else:
        prompt = f'How many people must be in a group before the chance that at least two share a {thing} is more than 1/2? {assume}'
        right, reason = n_any, f'With {n_any} people there are {comb(n_any, 2)} pairs, and the chance all {things} differ first drops below 1/2 there.'
        wrongs = [(str(n_yours), F(n_yours), f'that\'s for someone to match one particular {thing}, such as yours; any two is easier.'),
                  (str(half), F(half), f'took half of the {d} {things}, but count the pairs, not the people.'),
                  (str(d + 1), F(d + 1), 'that makes a match certain; more than 1/2 needs far fewer.')]
    return {
        'title': 'Yours, or any two?',
        'prompt': prompt, 'right': (str(right), F(right)), 'reason': reason, 'wrongs': wrongs,
        'moral': 'Matching you is rare; matching each other is common.',
        'params': {'d': d, 'ask': ask}, 'prob': False, 'steps': 5, 'outcomes': d,
    }


def cap_given_sum(r):
    m = r.choice([4, 6, 6, 8])
    face = r.randint(1, m)
    outs = [(a, b) for a in range(1, m + 1) for b in range(1, m + 1) if face in (a, b)]
    right = F(sum(a + b for a, b in outs), len(outs))
    fixed = face + F(m + 1, 2)
    return {
        'title': 'Given one, the average',
        'prompt': f'Two {dice_name(m)} are rolled, and you\'re told at least one shows a {face}. What is their average total, given that?',
        'right': (num(right), right),
        'reason': f'{len(outs)} ordered outcomes have a {face}; their totals add up to {sum(a + b for a, b in outs)}, so the average is {num(right)}. Holding one die at {face} counts the double {face} twice.',
        'wrongs': [
            (num(fixed), fixed, f'fixed which die shows the {face}, but it could be either, and the double {face} is one outcome, not two.'),
            (num(F(m + 1)), F(m + 1), 'ignored what you were told: that\'s the average of any roll.'),
            (str(2 * face), F(2 * face), f'assumed both show a {face}.'),
        ],
        'moral': 'Condition first, then average over what\'s left.',
        'params': {'m': m, 'face': face}, 'prob': False, 'steps': 4, 'outcomes': m * m,
    }


# ---------------------------------------------------------------- the catalog

TEMPLATES = {
    # key: (concept, level, make)
    'basics-all-same': ('basics', 1, basics_all_same),
    'basics-at-least': ('basics', 1, basics_at_least),
    'basics-dice-sum': ('basics', 2, basics_dice_sum),
    'comp-coins': ('complements', 1, comp_coins),
    'comp-dice': ('complements', 2, comp_dice),
    'comp-tries': ('complements', 3, comp_tries),
    'ind-coin-streak': ('independence', 1, ind_coin_streak),
    'ind-drought': ('independence', 1, ind_drought),
    'ind-both': ('independence', 2, ind_both),
    'ind-no-replace': ('independence', 3, ind_no_replace),
    'add-die': ('addition', 1, add_die),
    'add-cards': ('addition', 2, add_cards),
    'add-two-dice': ('addition', 3, add_two_dice),
    'cond-die': ('conditional', 1, cond_die),
    'cond-dice': ('conditional', 2, cond_dice),
    'cond-table': ('conditional', 2, cond_table),
    'cond-at-least-one': ('conditional', 3, cond_at_least_one),
    'exp-die': ('expectation', 1, exp_die),
    'exp-sum': ('expectation', 2, exp_sum),
    'exp-game': ('expectation', 2, exp_game),
    'exp-wait': ('expectation', 3, exp_wait),
    'bayes-bags': ('bayes', 2, bayes_bags),
    'bayes-test': ('bayes', 3, bayes_test),
    'bayes-machines': ('bayes', 3, bayes_machines),
    'bday-pairs': ('birthday', 1, bday_pairs),
    'bday-dice': ('birthday', 2, bday_dice),
    'bday-month': ('birthday', 2, bday_month),
    'bday-classic': ('birthday', 3, bday_classic),
    'dist-orders': ('distributions', 1, dist_orders),
    'dist-coins': ('distributions', 2, dist_coins),
    'dist-dice': ('distributions', 3, dist_dice),
    'dist-shots': ('distributions', 3, dist_shots),
    # Sunday capstones mix several ideas; in Unlimited they are filed as "mixed", level 3.
    'cap-two-tests': ('mixed', 4, cap_two_tests),
    'cap-de-mere': ('mixed', 4, cap_de_mere),
    'cap-expect-vs-chance': ('mixed', 4, cap_expect_vs_chance),
    'cap-yours': ('mixed', 4, cap_yours),
    'cap-given-sum': ('mixed', 4, cap_given_sum),
}

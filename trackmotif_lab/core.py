"""Exact census models for compositional gate-track generalisation.

Toy formalisation inspired by the abstract of arXiv:2612.38358
(TrackMotif).  A track is a sequence of heading changes ("turns")
between consecutive gates.  A primitive is a short window of turns
(2 or 3 gates' worth); a track is *covered* by a primitive family when
every window of the track belongs to the family.  All counts and
probabilities are exact ``Fraction`` values; floats appear only where
explicitly labelled.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
from functools import lru_cache
from math import comb

# Turn alphabets, in units of 45 degrees (T5) / 90 degrees (A3).
T5 = (-2, -1, 0, 1, 2)
A3 = (-1, 0, 1)


def net_turn_feasible(window, limit=2):
    """Primitive whose net heading change stays within ``limit`` units."""
    return abs(sum(window)) <= limit


def count_covered_tracks(alphabet, window_len, feasible, m):
    """Number of length-``m`` turn sequences whose every window is feasible.

    Dynamic programming over the last ``window_len - 1`` symbols, so the
    count is exact for arbitrarily long tracks.
    """
    if m < window_len:
        return len(alphabet) ** m
    states = {}
    for w in product(alphabet, repeat=window_len):
        if feasible(w):
            states[w[1:]] = states.get(w[1:], 0) + 1
    for _ in range(m - window_len):
        new = {}
        for suffix, c in states.items():
            for a in alphabet:
                w = suffix + (a,)
                if feasible(w):
                    new[w[1:]] = new.get(w[1:], 0) + c
        states = new
    return sum(states.values())


def family_size(alphabet, window_len, feasible):
    return sum(1 for w in product(alphabet, repeat=window_len) if feasible(w))


@lru_cache(maxsize=None)
def _track_window_groups(m=6):
    """Group A3 tracks of ``m`` turns by the set of triples they use."""
    tracks = list(product(A3, repeat=m))
    groups = Counter(
        frozenset(s[i:i + 3] for i in range(m - 2)) for s in tracks
    )
    return tracks, groups


def greedy_k_coverage(k, m=6):
    """Tracks covered after greedily adding ``k`` triples to the family.

    A track counts only when *all* of its triples are in the family, so
    coverage is a threshold phenomenon, not a linear one.
    """
    tracks, groups = _track_window_groups(m)
    triples = list(product(A3, repeat=3))
    chosen = set()
    for _ in range(k):
        cand = max(
            (t for t in triples if t not in chosen),
            key=lambda t: sum(n for g, n in groups.items() if g <= chosen | {t}),
        )
        chosen.add(cand)
    covered = sum(n for g, n in groups.items() if g <= chosen)
    return covered, Fraction(covered, len(tracks)), frozenset(chosen)


@lru_cache(maxsize=None)
def _triple_track_masks(m=6):
    """For each triple, a bitmask of tracks that use it at least once."""
    tracks = list(product(A3, repeat=m))
    triples = list(product(A3, repeat=3))
    index = {t: i for i, t in enumerate(triples)}
    masks = [0] * len(triples)
    for ti, s in enumerate(tracks):
        for w in {s[i:i + 3] for i in range(m - 2)}:
            masks[index[w]] |= 1 << ti
    return tracks, triples, masks


def exact_k_coverage(k, m=6):
    """Best possible coverage with ``k`` triples (brute force, small k).

    A track is uncovered iff it uses a triple outside the chosen set,
    so coverage is a bitmask union over the complement.
    """
    tracks, triples, masks = _triple_track_masks(m)
    full = (1 << len(tracks)) - 1
    best = 0
    for combo in combinations(range(len(triples)), k):
        chosen = set(combo)
        uncovered = 0
        for i in range(len(triples)):
            if i not in chosen:
                uncovered |= masks[i]
        best = max(best, bin(full & ~uncovered).count("1"))
    return best, Fraction(best, len(tracks))


def symmetric_family_coverage(limit, m=6):
    """Coverage of the family {triples with |net turn| <= limit} on A3."""
    fam = {t for t in product(A3, repeat=3) if abs(sum(t)) <= limit}
    tracks = list(product(A3, repeat=m))
    covered = sum(
        1 for s in tracks if all(s[i:i + 3] in fam for i in range(m - 2))
    )
    return len(fam), covered, Fraction(covered, len(tracks))


def velocity_aliasing(radius, gyro_sign=False):
    """Indistinguishable states when velocity is not observed.

    Observation: lateral offset ``o`` of the next gate.  Hidden state:
    lateral velocity ``v``.  Optimal action ``a = clamp(o - v)``.
    Returns (states, majority-policy accuracy, ambiguous fraction).
    With ``gyro_sign=True`` the observation also carries sign(v), a toy
    stand-in for the gyroscope channel.
    """
    obs = defaultdict(list)
    for o in range(-radius, radius + 1):
        for v in range(-radius, radius + 1):
            a = max(-radius, min(radius, o - v))
            key = (o, (v > 0) - (v < 0)) if gyro_sign else o
            obs[key].append(a)
    total = sum(len(x) for x in obs.values())
    accuracy = sum(max(Counter(x).values()) for x in obs.values())
    ambiguous = sum(len(x) for x in obs.values() if len(set(x)) > 1)
    return total, Fraction(accuracy, total), Fraction(ambiguous, total)


def switch_success(p_error, n_gates):
    """P(no switch error at all) over ``n_gates`` gate passages."""
    return (1 - p_error) ** n_gates


def switch_markov(p_error, n_gates):
    """Switch offset random walk with absorbing failure at |offset| >= 2.

    Each gate: correct advance with prob ``1 - p``, early/late advance
    with prob ``p/2`` each.  Returns (survival, P(end at offset 0),
    failure) as exact Fractions.
    """
    dist = {0: Fraction(1)}
    failure = Fraction(0)
    for _ in range(n_gates):
        new = defaultdict(Fraction)
        for d, pr in dist.items():
            new[d] += pr * (1 - p_error)
            for dd in (d - 1, d + 1):
                if abs(dd) >= 2:
                    failure += pr * p_error / 2
                else:
                    new[dd] += pr * p_error / 2
        dist = dict(new)
    return sum(dist.values()), dist.get(0, Fraction(0)), failure


def distractor_probability(n_distractors, layout_cue=Fraction(0)):
    """P(policy aims at the true gate) among distractors.

    With probability ``layout_cue`` the given track layout identifies
    the gate; otherwise the policy picks the angularly nearest of the
    ``n_distractors + 1`` visible gates, uniformly ranked.
    """
    return layout_cue + (1 - layout_cue) * Fraction(1, n_distractors + 1)


def frames_per_gate(spacing_m, speed_mps, fps=15):
    """Policy frames between gates (fps is a lab assumption)."""
    return Fraction(spacing_m * fps, 1) / speed_mps


def latency_distance(speed_mps, latency_frames, fps=15):
    """Distance travelled during ``latency_frames`` policy frames."""
    return speed_mps * latency_frames / fps


def drift_distribution(m):
    """Heading error after ``m`` turns, per-turn error in {-1,0,1}
    with probabilities (1/4, 1/2, 1/4).  Exact distribution."""
    dist = Counter({0: Fraction(1)})
    for _ in range(m):
        new = Counter()
        for k, v in dist.items():
            new[k - 1] += v * Fraction(1, 4)
            new[k] += v * Fraction(1, 2)
            new[k + 1] += v * Fraction(1, 4)
        dist = new
    return dict(dist)


def ood_turn_probability(m, j):
    """P(exactly ``j`` of ``m`` turns are out of the training range).

    Turns uniform over {-3..3} (135-degree steps); training covers
    |turn| <= 2, so 2 of 7 symbols are out of distribution.
    """
    return Fraction(comb(m, j) * 2 ** j * 5 ** (m - j), 7 ** m)


def abstract_stats():
    """Arithmetic on the numbers stated in the abstract itself."""
    return {
        "gates_per_trial": Fraction(190, 40),
        "rule_of_three_fail_per_gate": Fraction(3, 190),
        "rule_of_three_fail_per_trial": Fraction(3, 40),
        # 95% upper bound for a failure prob. with 0 failures in 190
        # independent trials (float, labelled as such).
        "upper95_fail_per_gate_float": 1 - 0.05 ** (1 / 190),
    }

"""Print the census tables behind the README (exact Fractions)."""
import time
from fractions import Fraction

from trackmotif_lab.core import (
    A3,
    T5,
    abstract_stats,
    count_covered_tracks,
    distractor_probability,
    drift_distribution,
    exact_k_coverage,
    family_size,
    frames_per_gate,
    greedy_k_coverage,
    latency_distance,
    net_turn_feasible,
    ood_turn_probability,
    switch_markov,
    switch_success,
    symmetric_family_coverage,
    velocity_aliasing,
)


def main():
    t0 = time.time()

    print("== 1. Primitive family size (net turn <= 2 units of 45 deg) ==")
    for wlen in (2, 3):
        print(f" window {wlen}: {family_size(T5, wlen, net_turn_feasible)}"
              f"/{5 ** wlen}")

    print("== 2. Covered tracks, T5 alphabet ==")
    for wlen in (2, 3):
        for m in range(wlen, 13):
            c = count_covered_tracks(T5, wlen, net_turn_feasible, m)
            print(f" window {wlen} m={m}: {c} = {Fraction(c, 5 ** m)}")

    print("== 3. Covered tracks, A3 alphabet (|net| <= 1) ==")
    for wlen in (2, 3):
        feas = lambda w: abs(sum(w)) <= 1
        for m in range(wlen, 15):
            c = count_covered_tracks(A3, wlen, feas, m)
            print(f" window {wlen} m={m}: {c} = {Fraction(c, 3 ** m)}")

    print("== 4. Greedy k-triple coverage of 6-turn A3 tracks ==")
    for k in range(1, 28):
        covered, frac, _ = greedy_k_coverage(k)
        print(f" k={k}: {covered}/729 = {frac}")

    print("== 5. Exact best k-triple coverage (k <= 6) ==")
    for k in range(1, 7):
        covered, frac = exact_k_coverage(k)
        print(f" k={k}: {covered}/729 = {frac}")

    print("== 6. Symmetric families |net| <= s on A3, 6-turn tracks ==")
    for s in range(4):
        fam, covered, frac = symmetric_family_coverage(s)
        print(f" s={s}: family {fam}/27, tracks {covered}/729 = {frac}")

    print("== 7. Velocity aliasing (no state estimate) ==")
    for r in (1, 2, 3):
        total, acc, amb = velocity_aliasing(r)
        _, acc_g, _ = velocity_aliasing(r, gyro_sign=True)
        print(f" R={r}: states {total}, majority acc {acc},"
              f" ambiguous {amb}, +gyro-sign acc {acc_g}")

    print("== 8. Learned switch errors ==")
    for p in (Fraction(1, 100), Fraction(1, 50), Fraction(1, 20),
              Fraction(1, 10)):
        for n in (5, 10, 19, 40):
            print(f" p={p} N={n}: no-error {float(switch_success(p, n)):.4f}")
    for p in (Fraction(1, 20), Fraction(1, 10), Fraction(1, 5)):
        for n in (5, 10, 19, 40):
            survive, end0, fail = switch_markov(p, n)
            print(f" markov p={p} N={n}: survive {float(survive):.4f},"
                  f" end-offset-0 {float(end0):.4f}, fail {float(fail):.4f}")

    print("== 9. Distractor gates ==")
    for d in range(0, 7):
        print(f" D={d}: P(true gate nearest) {distractor_probability(d)}")
    for d in (1, 2, 3, 5):
        for q in (Fraction(1, 2), Fraction(4, 5), Fraction(9, 10)):
            print(f" D={d} layout-cue q={q}: {distractor_probability(d, q)}")

    print("== 10. Frames per gate / latency (fps=15 lab assumption) ==")
    for s in (1, 2, 3, 4):
        for v in (Fraction(7, 5), Fraction(14, 5), Fraction(21, 5)):
            print(f" spacing {s} m, speed {v} m/s: {frames_per_gate(s, v)} frames")
    for frames in (1, 2, 3, 5):
        print(f" latency {frames} frames at 14/5 m/s:"
              f" {latency_distance(Fraction(14, 5), frames)} m")

    print("== 11. Heading drift and OOD turns ==")
    for m in range(1, 13):
        dist = drift_distribution(m)
        within = dist.get(-1, 0) + dist[0] + dist.get(1, 0)
        print(f" m={m}: P(exact heading) {dist[0]}, P(|err|<=1) {within}")
    for m in (6, 8, 10):
        for j in range(4):
            print(f" OOD m={m} j={j}: {ood_turn_probability(m, j)}")

    print("== 12. Abstract arithmetic ==")
    for key, value in abstract_stats().items():
        print(f" {key}: {value}")

    print(f"total {time.time() - t0:.2f} s")


if __name__ == "__main__":
    main()

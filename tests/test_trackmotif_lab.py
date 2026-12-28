import unittest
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


class TestPrimitiveCoverage(unittest.TestCase):
    def test_family_sizes_t5(self):
        self.assertEqual(family_size(T5, 2, net_turn_feasible), 19)
        self.assertEqual(family_size(T5, 3, net_turn_feasible), 85)

    def test_covered_tracks_t5_triples(self):
        counts = [count_covered_tracks(T5, 3, net_turn_feasible, m)
                  for m in range(3, 13)]
        self.assertEqual(counts, [85, 325, 1209, 4555, 17139, 64525,
                                  242945, 914775, 3444461, 12969769])

    def test_covered_tracks_t5_pairs(self):
        counts = [count_covered_tracks(T5, 2, net_turn_feasible, m)
                  for m in range(2, 13)]
        self.assertEqual(counts, [19, 75, 295, 1161, 4569, 17981, 70763,
                                  278483, 1095951, 4313041, 16973681])

    def test_pair_triple_crossover(self):
        # Short tracks: the triple family covers more (one window).
        # From m=6 the pair constraint is weaker and covers more.
        for m in range(3, 6):
            self.assertLess(
                count_covered_tracks(T5, 2, net_turn_feasible, m),
                count_covered_tracks(T5, 3, net_turn_feasible, m))
        for m in range(6, 13):
            self.assertGreater(
                count_covered_tracks(T5, 2, net_turn_feasible, m),
                count_covered_tracks(T5, 3, net_turn_feasible, m))

    def test_a3_counts(self):
        feas = lambda w: abs(sum(w)) <= 1
        self.assertEqual(family_size(A3, 3, feas), 19)
        self.assertEqual(count_covered_tracks(A3, 3, feas, 6), 239)
        self.assertEqual(count_covered_tracks(A3, 2, feas, 6), 239)
        self.assertEqual(count_covered_tracks(A3, 3, feas, 14), 197911)
        self.assertEqual(count_covered_tracks(A3, 2, feas, 14), 275807)


class TestKCovers(unittest.TestCase):
    def test_greedy_curve(self):
        expected = {1: 1, 3: 4, 6: 26, 9: 72, 12: 116, 17: 239,
                    21: 396, 26: 648, 27: 729}
        for k, covered in expected.items():
            self.assertEqual(greedy_k_coverage(k)[0], covered, f"k={k}")

    def test_greedy_matches_exact_up_to_6(self):
        for k in range(1, 7):
            self.assertEqual(greedy_k_coverage(k)[0],
                             exact_k_coverage(k)[0], f"k={k}")

    def test_symmetric_families(self):
        self.assertEqual(symmetric_family_coverage(0),
                         (7, 7, Fraction(7, 729)))
        self.assertEqual(symmetric_family_coverage(1),
                         (19, 239, Fraction(239, 729)))
        self.assertEqual(symmetric_family_coverage(2),
                         (25, 569, Fraction(569, 729)))
        self.assertEqual(symmetric_family_coverage(3),
                         (27, 729, Fraction(1)))


class TestAliasingAndSwitch(unittest.TestCase):
    def test_velocity_aliasing(self):
        self.assertEqual(velocity_aliasing(1),
                         (9, Fraction(5, 9), Fraction(1)))
        self.assertEqual(velocity_aliasing(2),
                         (25, Fraction(11, 25), Fraction(1)))
        self.assertEqual(velocity_aliasing(3),
                         (49, Fraction(19, 49), Fraction(1)))

    def test_gyro_sign_helps(self):
        self.assertEqual(velocity_aliasing(2, gyro_sign=True)[1],
                         Fraction(19, 25))
        self.assertEqual(velocity_aliasing(3, gyro_sign=True)[1],
                         Fraction(31, 49))

    def test_switch_success(self):
        self.assertEqual(switch_success(Fraction(1, 10), 5),
                         Fraction(59049, 100000))
        self.assertAlmostEqual(
            float(switch_success(Fraction(1, 20), 19)), 0.3774, places=3)

    def test_switch_markov(self):
        survive, end0, fail = switch_markov(Fraction(1, 10), 19)
        self.assertEqual(survive + fail, 1)
        self.assertAlmostEqual(float(survive), 0.6803, places=3)
        self.assertAlmostEqual(float(end0), 0.2985, places=3)
        # Recovery beats the no-error-at-all requirement.
        self.assertGreater(survive, switch_success(Fraction(1, 10), 19))


class TestDistractorsAndTiming(unittest.TestCase):
    def test_distractors(self):
        self.assertEqual(distractor_probability(3), Fraction(1, 4))
        self.assertEqual(distractor_probability(3, Fraction(4, 5)),
                         Fraction(17, 20))
        self.assertEqual(distractor_probability(0), Fraction(1))

    def test_frames_and_latency(self):
        self.assertEqual(frames_per_gate(2, Fraction(14, 5)),
                         Fraction(75, 7))
        self.assertEqual(frames_per_gate(1, Fraction(14, 5)),
                         Fraction(75, 14))
        self.assertEqual(latency_distance(Fraction(14, 5), 3),
                         Fraction(14, 25))


class TestDriftOodAbstract(unittest.TestCase):
    def test_drift(self):
        dist = drift_distribution(6)
        self.assertEqual(sum(dist.values()), 1)
        self.assertEqual(dist[0], Fraction(231, 1024))
        self.assertEqual(drift_distribution(12)[0],
                         Fraction(676039, 4194304))

    def test_ood(self):
        self.assertEqual(ood_turn_probability(8, 0),
                         Fraction(390625, 5764801))
        total = sum(ood_turn_probability(8, j) for j in range(9))
        self.assertEqual(total, 1)

    def test_abstract_stats(self):
        stats = abstract_stats()
        self.assertEqual(stats["gates_per_trial"], Fraction(19, 4))
        self.assertEqual(stats["rule_of_three_fail_per_gate"],
                         Fraction(3, 190))
        self.assertAlmostEqual(stats["upper95_fail_per_gate_float"],
                               0.0156, places=3)


if __name__ == "__main__":
    unittest.main()

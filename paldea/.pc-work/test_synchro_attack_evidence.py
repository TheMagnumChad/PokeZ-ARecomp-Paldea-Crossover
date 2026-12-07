"""Synthetic cases for the same predicate used to qualify imported attacks."""
import unittest

from Synchro_attack_evidence import check_imported_attack


def ranged_sample(distance, slot="a1"):
    lines = []
    for role, handle, x in (("trainer", "b2", 0), ("controlled", "a1", distance), ("slot", slot, distance)):
        pose = f"{x:.1f},0.0,0.0"
        lines.append(f"[synchro-body] f3670 {role} handle={handle} p={pose} m={pose}")
    return "\n".join(lines)


class ImportedAttackTest(unittest.TestCase):
    hit = "[synchro-preview] f3700 wild damage=2"

    def test_hit_window_and_damage(self):
        check_imported_attack(self.hit, "912w", False)
        for frame, damage in ((3670, 2), (3810, 2), (3700, 1)):
            with self.subTest(frame=frame, damage=damage), self.assertRaisesRegex(ValueError, "connect"):
                check_imported_attack(f"[synchro-preview] f{frame} wild damage={damage}", "912w", False)

    def test_dash_window_and_distance(self):
        for frame, dx, passes in ((3729, 0.6, True), (3730, 0.6, False), (3710, 0.5, False)):
            log = f"{self.hit}\n[dash-accepted] f{frame} xyz={dx},0.0,0.0"
            with self.subTest(frame=frame, dx=dx):
                if passes:
                    check_imported_attack(log, "912h", True)
                else:
                    with self.assertRaisesRegex(ValueError, "dash"):
                        check_imported_attack(log, "912h", True)

    def test_ranged_actor_identity_and_separation(self):
        check_imported_attack(self.hit + "\n" + ranged_sample(80), "906l", False)
        for sample in ("", ranged_sample(79.9), ranged_sample(90, slot="c3")):
            with self.subTest(sample=sample), self.assertRaisesRegex(ValueError, "ranged"):
                check_imported_attack(self.hit + "\n" + sample, "906l", False)

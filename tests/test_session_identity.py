import unittest

from dugout_india.collectors.session_identity import (
    ShowIdentity,
    classify_slot_change,
)


def show(session="S1", event="E1", venue="cinema-1"):
    return ShowIdentity(
        venue_id=venue,
        show_date="2026-12-24",
        starts_at="2026-12-24T18:30:00+05:30",
        provider_session_id=session,
        provider_event_id=event,
    )


class ShowIdentityTests(unittest.TestCase):
    def test_same_slot_has_same_slot_key(self):
        self.assertEqual(show("S1").slot_key, show("S2").slot_key)

    def test_session_revision_changes_revision_key(self):
        self.assertNotEqual(show("S1").revision_key, show("S2").revision_key)

    def test_event_revision_changes_revision_key(self):
        self.assertNotEqual(show(event="E1").revision_key, show(event="E2").revision_key)

    def test_different_venue_is_a_different_slot(self):
        self.assertNotEqual(show().slot_key, show(venue="cinema-2").slot_key)

    def test_classifies_transitions(self):
        original = show()
        self.assertEqual(classify_slot_change(None, original), "added")
        self.assertEqual(classify_slot_change(original, show()), "unchanged")
        self.assertEqual(classify_slot_change(original, show("S2")), "replaced")
        self.assertEqual(classify_slot_change(original, None), "removed")

    def test_rejects_comparison_of_different_slots(self):
        with self.assertRaises(ValueError):
            classify_slot_change(show(), show(venue="other"))

    def test_rejects_timezone_free_start(self):
        with self.assertRaises(ValueError):
            ShowIdentity("v", "2026-12-24", "2026-12-24T18:30:00", "s", "e")

    def test_rejects_missing_session_identity(self):
        with self.assertRaises(ValueError):
            ShowIdentity("v", "2026-12-24", "2026-12-24T18:30:00+05:30", "", "e")


if __name__ == "__main__":
    unittest.main()

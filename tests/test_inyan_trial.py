"""Check the exact scope of the optional Hebrew candidate."""
import unittest
from scripts.build_hebrew_font import rabbinic_rules


class InyanTrialTest(unittest.TestCase):
    def test_only_demonstrative_overrides_removed(self):
        normal = list(rabbinic_rules())
        trial = list(rabbinic_rules(inyan_trial=True))
        removed = {((), word, ("זה",)) for word in ("ענין", "בענין")}
        self.assertEqual(len(normal) - len(trial), 2)
        self.assertEqual(trial, [(k, v) for k, v in normal if k not in removed])
        self.assertEqual(removed, {k for k, _ in normal} - {k for k, _ in trial})
        for word, nouns in (("ענין", "הדבר הכתוב המצוה הפרשה"), ("בענין", "המצוה הפרשה")):
            for noun in nouns.split():
                self.assertIn(((), word, (noun,)), dict(trial))

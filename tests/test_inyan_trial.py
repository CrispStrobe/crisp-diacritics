"""Verify that ענין/בענין keep construct patah only before nouns, not demonstrative זה."""
import unittest
from scripts.build_hebrew_font import rabbinic_rules


class InyanTrialTest(unittest.TestCase):
    def test_demonstrative_overrides_removed_and_noun_constructs_retained(self):
        rules = dict(rabbinic_rules())
        for word in ("ענין", "בענין"):
            self.assertNotIn(((), word, ("זה",)), rules)
        for word, nouns in (("ענין", "הדבר הכתוב המצוה הפרשה"), ("בענין", "המצוה הפרשה")):
            for noun in nouns.split():
                self.assertIn(((), word, (noun,)), rules)
        self.assertEqual(list(rabbinic_rules()), list(rabbinic_rules(inyan_trial=True)))

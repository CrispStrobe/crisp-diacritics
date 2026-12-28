import unittest
from sequence_review import stats, review, outside_brackets


class ReviewTests(unittest.TestCase):
    def test_blank_is_unknown_and_braces_are_only_cues(self):
        q = stats('كَتَبَ {علم} عِلْمٌ')
        self.assertEqual(q['words'],3)
        self.assertEqual(q['marked_words'],2)
        self.assertEqual(q['internal_positions'],6)
        self.assertEqual(q['observed_internal_vowels'],4)
        self.assertEqual(q['observed_final_vowels'],2)
        self.assertEqual(q['unknown_internal_positions'],2)
        self.assertEqual(q['unknown_final_positions'],1)
        self.assertTrue(q['bracketed_quote_cue'])
        self.assertFalse(q['other_editorial_cue'])

    def test_balanced_nested_brackets_and_unicode_offsets(self):
        text = 'قبل {آية «مثال»} بعد ﴿نص﴾ آخر'
        self.assertEqual([text[a:b] for a,b in outside_brackets(text)], ['قبل ', ' بعد ', ' آخر'])
        self.assertEqual(outside_brackets('قبل {نص» بعد'), [])
        self.assertEqual(outside_brackets('قبل {غير مغلق'), [])

    def test_no_fitting_or_ineligible_licence(self):
        with self.assertRaisesRegex(ValueError,'held-out'):
            review(None,{'al-baghawi':{'split':'train','licence':'CC-BY-4.0'}})


if __name__ == '__main__':
    unittest.main()

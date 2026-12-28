"""Reproducible, non-independent reader stress panel checks."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from eval_greek_vetera_commentaries import sample

class VeteraCommentaryTest(unittest.TestCase):
    def test_midpoint_sampling(self):
        self.assertEqual(sample(list(range(10)),3),[1,5,8])
        self.assertEqual(sample([1,2],250),[1,2])
        self.assertEqual(sample([],250),[])
        with self.assertRaises(ValueError):sample([1],0)
    def test_report(self):
        r=json.loads((ROOT/'experiments/greek-vetera-commentaries.json').read_bytes())
        self.assertEqual(len(r['works']),20)
        self.assertIn('Not independent',r['provenance'])
        self.assertEqual(sum(w['current']['words'] for w in r['works']),101435)
        self.assertEqual(sum(w['current']['both_words'] for w in r['works']),34991)
        self.assertEqual(sum(w['current']['both_exact']-w['baseline']['both_exact'] for w in r['works']),1325)
        for w in r['works']:
            self.assertIn(w['licence'],('CC-BY-4.0','CC-BY-SA-4.0'))
            for field in ('words','both_words','supplied_words','excluded_tokens'):
                self.assertEqual(w['current'][field],w['baseline'][field])
            self.assertEqual(w['current']['conflicts'],0)
            for field in ('bare_exact','both_exact'):
                self.assertGreaterEqual(w['current'][field],w['baseline'][field])
if __name__=='__main__':unittest.main()

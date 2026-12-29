"""End-to-end tests for the native C++17 Crisp Arud metre scanner (arud/scan.cpp)."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which("c++") or shutil.which("g++"), "C++17 compiler not installed")
class ArudCliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="crisp_arud_test_")
        cls.out_dir = Path(cls._tmp.name)
        subprocess.run(["bash", "arud/build.sh", str(cls.out_dir)], cwd=ROOT, check=True)
        cls.binary = cls.out_dir / "crisp-arud"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def scan(self, lines):
        proc = subprocess.run(
            [str(self.binary)],
            input="\n".join(lines) + "\n",
            text=True,
            capture_output=True,
            check=True,
        )
        return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]

    def test_exact_metres_separators_and_diagnostics(self):
        tawil = "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"
        tawil_spaces = tawil.replace(" # ", "   ")
        basit = "الْخَيْلُ وَاللَّيْلُ وَالْبَيْدَاءُ تَعْرِفُنِي # وَالسَّيْفُ وَالرُّمْحُ وَالْقِرْطَاسُ وَالْقَلَمُ"
        bare = "قفا نبك من ذكرى حبيب ومنزل # بسقط اللوى بين الدخول فحومل"
        broken = "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِيَا"
        no_sep = "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ"

        rows = self.scan([tawil, tawil_spaces, basit, bare, broken, no_sep])
        self.assertEqual(len(rows), 6)

        self.assertEqual(rows[0]["status"], "exact")
        self.assertEqual(rows[0]["matches"][0]["name"], "الطويل")
        self.assertEqual(rows[1]["status"], "exact")
        self.assertEqual(rows[1]["matches"][0]["name"], "الطويل")
        self.assertEqual(rows[0]["first"], rows[1]["first"])
        self.assertEqual(rows[0]["second"], rows[1]["second"])

        self.assertEqual(rows[2]["status"], "exact")
        self.assertEqual(rows[2]["matches"][0]["name"], "البسيط")

        self.assertEqual(rows[3]["status"], "needs_vowels")

        self.assertNotEqual(rows[4]["status"], "exact")
        self.assertTrue(rows[4]["review"])

        self.assertEqual(rows[5]["status"], "separator")


if __name__ == "__main__":
    unittest.main()

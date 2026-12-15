import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from tutorial_words import align, blocks, highlight, layout, prepare, replace_phrases


class TutorialWords(unittest.TestCase):
    def test_numbers(self):
        examples = {
            "1250": "one thousand two hundred fifty",
            "₱1,250.50": "one thousand two hundred fifty pesos and fifty centavos",
            "₱1.01": "one peso and one centavo",
            "₱0.990": "zero point nine nine zero pesos",
            "−12.75": "negative twelve point seven five",
            "15%": "fifteen percent",
            "00125": "zero zero one two five",
            "CP-004771": "C P zero zero four seven seven one",
            "2026-12-15": "December fifteenth two thousand twenty six",
        }
        for text, speech in examples.items():
            with self.subTest(text=text):
                self.assertEqual(prepare(text), ([text], [speech]))
        with self.assertRaises(ValueError):
            prepare("12/05/2026")

    def test_timing_and_pauses(self):
        tokens, spoken = prepare("Halaga ₱1,250.")
        events = [dict(text=t, offset=i*10000000, duration=5000000)
                  for i, t in enumerate("Halaga one thousand two hundred fifty pesos".split())]
        words = align(tokens, spoken, events)
        self.assertEqual(words[-1], dict(text="₱1,250.", start=1, end=6.5))
        active, pause, amount = list(highlight(words, 0.1))
        self.assertIn("00D7FF&}Halaga", active)
        self.assertNotIn("00D7FF", pause)
        self.assertIn("0:00:01.10,0:00:06.60", amount)
        self.assertIn("00D7FF&}₱1,250.", amount)
        self.assertEqual(layout(words), "Halaga ₱1,250.")
        with self.assertRaises(ValueError):
            align(tokens, spoken, events[:-1])

    def test_caption_replacement_and_wrapping(self):
        words = [dict(text=t, start=i, end=i+1)
                 for i, t in enumerate(("one peso, one peso. " + "example " * 40).split())]
        result = list(blocks(replace_phrases(words, {"one peso": "₱1"})))
        self.assertEqual(layout(result[0]), "₱1, ₱1.")
        self.assertEqual(result[0][1]["start"], 2)
        self.assertTrue(all(len(layout(b).splitlines()) <= 2 for b in result))

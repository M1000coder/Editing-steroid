import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
from editsteroid import (keep_segments, parse_srt, write_srt, group_words,
    script_to_cues, srt_to_ass, transcript_similarity, atempo_chain,
    storyboard, PRESETS)

SRT = """1
00:00:00,000 --> 00:00:02,000
Your phone is stealing your sleep tonight

2
00:00:02,000 --> 00:00:03,500
Here is the fix
"""

class TestKeepSegments(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(keep_segments(10.0, [(2.0, 4.0)], pad=0.0),
                         [(0.0, 2.0), (4.0, 10.0)])
    def test_pad_protects_words(self):
        keep = keep_segments(10.0, [(2.0, 4.0)], pad=0.1)
        self.assertAlmostEqual(keep[0][1], 2.1)
        self.assertAlmostEqual(keep[1][0], 3.9)
    def test_open_ended_silence(self):
        self.assertEqual(keep_segments(10.0, [(8.0, None)], pad=0.0), [(0.0, 8.0)])
    def test_tiny_segments_dropped(self):
        self.assertEqual(keep_segments(10.0, [(0.1, 9.9)], pad=0.0), [])

class TestCaptions(unittest.TestCase):
    def test_parse_roundtrip(self):
        cues = parse_srt(SRT)
        self.assertEqual(len(cues), 2)
        self.assertEqual(parse_srt(write_srt(cues))[1]["text"], "Here is the fix")
    def test_group_words_max3(self):
        cues = group_words(parse_srt(SRT), 3)
        self.assertTrue(all(len(c["text"].split()) <= 3 for c in cues))
        self.assertAlmostEqual(cues[0]["start"], 0.0)
    def test_script_to_cues_monotonic(self):
        cues = script_to_cues("one two three four five six seven", wpm=165)
        self.assertTrue(all(cues[i]["end"] <= cues[i+1]["start"] + 1e-9
                            for i in range(len(cues) - 1)))
    def test_ass_has_style_and_dialogue(self):
        ass = srt_to_ass(group_words(parse_srt(SRT)))
        self.assertIn("Style: Default", ass)
        self.assertIn("Dialogue: 0,", ass)
        self.assertIn("PlayResY: 1920", ass)
    def test_transcript_similarity(self):
        self.assertGreater(transcript_similarity(
            "your phone is stealing your sleep tonight here is the fix", SRT), 0.9)
        self.assertLess(transcript_similarity("completely different words here", SRT), 0.5)

class TestMisc(unittest.TestCase):
    def test_atempo_chain_bounds(self):
        for f in (0.25, 0.5, 1.5, 2.0, 4.0):
            parts = [float(p.split("=")[1]) for p in atempo_chain(f).split(",")]
            self.assertTrue(all(0.5 <= x <= 2.0 for x in parts))
            prod = 1.0
            for x in parts: prod *= x
            self.assertAlmostEqual(prod, f, places=3)
    def test_storyboard_timing(self):
        data = storyboard("Hook line here now.\n\nSecond scene with more words inside it.")
        self.assertEqual(len(data["scenes"]), 2)
        self.assertGreater(data["total_s"], data["scenes"][0]["end_s"])
    def test_presets(self):
        self.assertEqual(PRESETS["tiktok"], (1080, 1920))
        self.assertEqual(PRESETS["youtube"], (1920, 1080))

if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from game.ranking import load_ranking, save_score


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "ranking.json"

    def test_scores_are_persisted_sorted_and_limited(self):
        self.assertEqual(load_ranking(self.path), [])
        for score in [30, 10, 50, 20, 40, 60]:
            save_score(self.path, " Jogador ", score)

        entries = load_ranking(self.path)
        self.assertEqual([entry["score"] for entry in entries], [60, 50, 40, 30, 20])
        self.assertTrue(all(entry["name"] == "Jogador" for entry in entries))

    def test_invalid_file_is_not_overwritten(self):
        for content in ['{', json.dumps([{"name": "A", "score": -1}])]:
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    save_score(self.path, "Jogador", 10)
                self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_rejects_empty_name_and_invalid_score(self):
        for name, score in [("  ", 10), ("Jogador", -1), ("Jogador", True)]:
            with self.subTest(name=name, score=score):
                with self.assertRaises(ValueError):
                    save_score(self.path, name, score)
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()

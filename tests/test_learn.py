import io
import unittest
from contextlib import redirect_stdout

from star_toy.cli import main
from star_toy.learn import ELECTIONS


class RunoffLessonTests(unittest.TestCase):
    def lesson(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["learn", *args]), 0)
        return output.getvalue()

    def test_predict_before_reveal(self):
        prompt = self.lesson()
        self.assertIn("--reveal", prompt)
        self.assertNotIn("wins", prompt)
        self.assertNotIn("A  A  B", prompt)
        self.assertNotIn("=  =  B", prompt)

    def test_same_totals_different_winners(self):
        for rows in ELECTIONS.values():
            self.assertEqual(list(map(sum, zip(*rows))), [10, 11])
        answer = self.lesson("--reveal")
        self.assertIn("X   A  A  B   A 2, B 1, no preference 0. A wins.", answer)
        self.assertIn("Y   =  =  B   A 0, B 1, no preference 2. B wins.", answer)

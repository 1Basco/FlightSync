import unittest
import numpy as np
from cena import compare, verify


class Matching(unittest.TestCase):
    def test_delayed_start(self):
        x = np.random.default_rng(9).normal(size=(1600,48))
        y = x[45:]
        score, gap, lag = compare(x,y)
        self.assertEqual(lag,180)
        self.assertEqual(verify(x,y,lag)["lag"],180)
        self.assertEqual(compare(y,x)[2],-180)

    def test_short_recording(self):
        self.assertIsNone(compare(np.zeros((100,48)),np.zeros((100,48))))

    def test_unrelated(self):
        x,y = np.random.default_rng(8).normal(size=(2,1300,48))
        self.assertLess(compare(x,y)[0],.24)

import math
import unittest

from derivatives_recon.pricing import Option, black_scholes


class PricingTests(unittest.TestCase):
    def test_known_call_price_and_greeks(self):
        result = black_scholes(Option("TEST", "call", 100, 100, 1, 0.2, 0.05))
        self.assertTrue(math.isclose(result.price, 10.4505835722, rel_tol=1e-9))
        self.assertTrue(math.isclose(result.delta, 0.6368306512, rel_tol=1e-9))
        self.assertGreater(result.gamma, 0)
        self.assertGreater(result.vega, 0)

    def test_put_call_parity(self):
        call = black_scholes(Option("C", "call", 100, 105, .75, .25, .03, .01)).price
        put = black_scholes(Option("P", "put", 100, 105, .75, .25, .03, .01)).price
        expected = 100 * math.exp(-.01 * .75) - 105 * math.exp(-.03 * .75)
        self.assertTrue(math.isclose(call - put, expected, abs_tol=1e-10))

    def test_expiry_and_invalid_input(self):
        self.assertEqual(black_scholes(Option("C", "call", 110, 100, 0, .2, .03)).price, 10)
        with self.assertRaises(ValueError):
            black_scholes(Option("C", "call", -1, 100, 1, .2, .03))

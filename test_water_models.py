import unittest
from datetime import datetime, timedelta

import numpy as np

from examples.extrapola_producao_pocos import (
    parse_water_model,
    water_fraction,
    water_rate,
)


class WaterModelTests(unittest.TestCase):
    def test_parses_smoothcon_before_smoothstep(self):
        self.assertEqual(parse_water_model("SmoothCon"), "smoothcon")
        self.assertEqual(parse_water_model("Smoothstep"), "smoothstep")

    def test_smoothcon_adds_input_water_rate_to_smoothstep_result(self):
        start = datetime(2027, 1, 1)
        dates = np.array([
            start,
            start + timedelta(days=365),
            start + timedelta(days=730),
        ], dtype=object)
        base_well = {
            "start_date": start,
            "L": 0.6,
            "qw": 12.5,
        }
        smoothstep = {**base_well, "modelo": "smoothstep"}
        smoothcon = {**base_well, "modelo": "smoothcon"}
        q = np.array([100.0, 100.0, 100.0])

        np.testing.assert_allclose(
            water_fraction(smoothcon, dates),
            water_fraction(smoothstep, dates),
        )
        np.testing.assert_allclose(
            water_rate(smoothcon, q, dates),
            water_rate(smoothstep, q, dates) + 12.5,
        )

    def test_smoothcon_uses_active_resolved_input_water_rate(self):
        start = datetime(2027, 1, 1)
        change = start + timedelta(days=365)
        dates = np.array([start, change, change + timedelta(days=365)], dtype=object)
        well = {
            "start_date": start,
            "modelo": "smoothcon",
            "L": 0.6,
            "qw": 2.0,
            "resolved_dates": dates.tolist(),
            "resolved_qw": [2.0, 7.0, 7.0],
        }

        expected_curve = water_rate(
            {key: value for key, value in well.items() if key != "resolved_qw"},
            np.ones(3),
            dates,
        )
        actual = water_rate(well, np.ones(3), dates)

        np.testing.assert_allclose(
            actual - expected_curve,
            [0.0, 5.0, 5.0],
        )


if __name__ == "__main__":
    unittest.main()

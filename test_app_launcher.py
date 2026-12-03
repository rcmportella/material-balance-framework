import sys
import unittest
from pathlib import Path

from Petroleum_Engineering_Apps import (
    get_applications,
    parse_application_argument,
)


class ApplicationLauncherTests(unittest.TestCase):
    def test_catalog_contains_all_desktop_applications(self):
        applications = get_applications(Path(__file__).resolve().parent)

        self.assertEqual(
            [application.name for application in applications],
            [
                'Oil Material Balance',
                'Gas P/Z Analysis',
                'PVT Table Generator',
                'Relative Permeability (Corey)',
                'Initial Pressure & Temperature',
                'Production Decline',
                'Well Production Viewer',
                'Operations Scheduler',
            ],
        )
        self.assertTrue(
            all(application.command[:2] == (
                sys.executable,
                str(Path(__file__).resolve().parent / 'Petroleum_Engineering_Apps.py'),
            ) for application in applications)
        )

    def test_catalog_uses_internal_application_dispatch(self):
        applications = get_applications(Path(__file__).resolve().parent)

        self.assertEqual(
            [application.command[-1] for application in applications],
            [application.key for application in applications],
        )
        self.assertTrue(
            all(application.command[-2] == '--app' for application in applications)
        )

    def test_parse_application_argument(self):
        self.assertIsNone(parse_application_argument([]))
        self.assertEqual(
            parse_application_argument(['--app', 'oil_balance']),
            'oil_balance',
        )
        with self.assertRaisesRegex(ValueError, 'Usage:'):
            parse_application_argument(['--unknown'])


if __name__ == '__main__':
    unittest.main()
import unittest
from importlib.metadata import version

import nmea_gps_emulator


class TestPackageVersion(unittest.TestCase):
    """Tests for the public package version."""

    def test_version_matches_metadata(self) -> None:
        """
        Check the public version against the installed distribution.

        Both values should follow the version determined by Hatch.
        """
        self.assertEqual(nmea_gps_emulator.__version__, version("nmea-gps-emulator"))

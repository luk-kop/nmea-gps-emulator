import unittest
from datetime import datetime, timedelta
from unittest import mock

from nmea_gps_emulator.nmea_gps import Gpgga, Gpgll, GpgsvGroup, Gphdt, Gprmc, Gpzda, NmeaMsg
from nmea_gps_emulator.validators import parse_position


class TestNmeaGps(unittest.TestCase):
    """Tests for NMEA sentences."""

    def setUp(self) -> None:
        self.time: datetime = datetime(2021, 3, 9, 12, 9, 44, 855497)
        self.speed: float = 12.3
        self.course: float = 123.1
        self.altitude: float = 15.2
        self.position: dict[str, str] = {
            "latitude_value": "5425.123",
            "latitude_direction": "N",
            "longitude_value": "01832.664",
            "longitude_direction": "E",
        }

    def test_position_update_with_known_distance(self) -> None:
        """One nautical mile east at the equator spans 0.998 minutes on WGS84."""
        gps = NmeaMsg(parse_position("0000N 00000E"), altitude=0, speed=60, heading=90)
        gps.position_update(gps.utc_date_time - timedelta(minutes=1))
        self.assertIn(",0000.000,N,00000.998,E,", str(gps.gprmc))

    def test_position_consistency_over_multiple_updates(self) -> None:
        """Short steps along the equator must preserve even sub-resolution movement."""
        for speed in (1, 5, 12):
            with self.subTest(speed=speed):
                gps = NmeaMsg(parse_position("0000N 00000E"), altitude=0, speed=speed, heading=90)
                reference = NmeaMsg(gps.position.copy(), altitude=0, speed=speed, heading=90)
                reference.position_update(reference.utc_date_time - timedelta(minutes=1))
                for _ in range(60):
                    previous = gps.utc_date_time
                    gps.utc_date_time += timedelta(seconds=1)
                    gps.position_update(previous)
                self.assertEqual(gps.position, reference.position)

    def test_position_crosses_hemispheres(self) -> None:
        """Three nautical miles northeast cross both the equator and Greenwich."""
        gps = NmeaMsg(parse_position("0001S 00001W"), altitude=0, speed=60, heading=45)
        gps.position_update(gps.utc_date_time - timedelta(minutes=3))
        self.assertIn(",0001.132,N,00001.118,E,", str(gps.gprmc))

    def test_heading_wraparound(self) -> None:
        """Turn through north in either direction and stop at the target."""
        for start, target, step in [(350, 10, 3), (10, 350, -3)]:
            with self.subTest(start=start):
                gps = NmeaMsg(self.position, altitude=0, speed=0, heading=start)
                gps.heading_targeted = target
                for tick in range(1, 7):
                    next(gps)
                    self.assertEqual(gps.heading, (start + tick * step) % 360)
                next(gps)
                self.assertEqual(gps.heading, target)

    def test_checksum(self) -> None:
        """Test NMEA checksum calculation."""
        test_data = "GPRMC,095940.000,A,5432.216088,N,01832.664132,E,0.019,0.00,130720,,,A"
        check_sum = NmeaMsg.check_sum(test_data)
        self.assertEqual(check_sum, "59")

    def test_gprmc_str(self) -> None:
        """Test GPRMC sentence string representation."""
        expected = "$GPRMC,120944.000,A,5425.123,N,01832.664,E,12.300,123.1,090321,,,A*56\r\n"
        test_obj = Gprmc(
            utc_date_time=self.time,
            position=self.position,
            sog=self.speed,
            cmg=self.course,
        )
        self.assertEqual(test_obj.__str__(), expected)

    def test_gpgga_str(self) -> None:
        """Test GPGGA sentence string representation."""
        expected = "$GPGGA,120944.00,5425.123,N,01832.664,E,1,12,0.92,15.2,M,32.5,M,,*66\r\n"
        test_obj = Gpgga(
            sats_count=12,
            utc_date_time=self.time,
            position=self.position,
            altitude=self.altitude,
        )
        self.assertEqual(test_obj.__str__(), expected)

    def test_gpzda_str(self) -> None:
        """Test GPZDA sentence string representation."""
        expected = "$GPZDA,120944.000,09,03,2021,0,0*57\r\n"
        test_obj = Gpzda(utc_date_time=self.time)
        self.assertEqual(test_obj.__str__(), expected)

    def test_gphdt_str(self) -> None:
        """Test GPHDT sentence string representation."""
        expected = "$GPHDT,123.1,T*34\r\n"
        test_obj = Gphdt(heading=self.course)
        self.assertEqual(test_obj.__str__(), expected)

    def test_gpgll_str(self) -> None:
        """Test GPGLL sentence string representation."""
        expected = "$GPGLL,5425.123,N,01832.664,E,120944.000,A,A*59\r\n"
        test_obj = Gpgll(utc_date_time=self.time, position=self.position)
        self.assertEqual(test_obj.__str__(), expected)

    @mock.patch("random.randint")
    @mock.patch("random.sample")
    def test_gpgsv_group(self, mock_random_sample: mock.MagicMock, mock_random_randint: mock.MagicMock) -> None:
        """Test GPGSV group sentence generation."""
        expected = (
            "$GPGSV,4,1,15,20,80,349,89,30,80,349,89,10,80,349,89,21,80,349,89*7B\r\n"
            "$GPGSV,4,2,15,03,80,349,89,02,80,349,89,19,80,349,89,08,80,349,89*7A\r\n"
            "$GPGSV,4,3,15,12,80,349,89,26,80,349,89,24,80,349,89,22,80,349,89*7B\r\n"
            "$GPGSV,4,4,15,09,80,349,89,01,80,349,89,25,80,349,89*45\r\n"
        )
        mock_random_sample.return_value = [
            "20",
            "30",
            "10",
            "21",
            "03",
            "02",
            "19",
            "08",
            "12",
            "26",
            "24",
            "22",
            "09",
            "01",
            "25",
        ]
        mock_random_randint.side_effect = lambda x, y: y - 10
        test_obj = GpgsvGroup()
        self.assertEqual(test_obj.__str__(), expected)


if __name__ == "__main__":
    unittest.main()

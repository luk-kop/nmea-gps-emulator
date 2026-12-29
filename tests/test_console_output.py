"""Console output for interactive sessions and runtime failures."""

import logging
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import product
from unittest.mock import Mock, patch

import serial

from nmea_gps_emulator.__main__ import main
from nmea_gps_emulator.custom_thread import NmeaSerialThread, NmeaStreamThread, run_telnet_server_thread
from nmea_gps_emulator.main import Menu
from nmea_gps_emulator.nmea_gps import NmeaMsg
from nmea_gps_emulator.types import SerialConfig
from nmea_gps_emulator.utils import serial_config_input
from nmea_gps_emulator.validators import parse_position


class TestConsoleOutput(unittest.TestCase):
    """Check user-visible output across emulator modes."""

    def test_menu_exit(self) -> None:
        """
        Keep menu choices visible and filter exit messages through CLI logging.

        Exercise both the Quit option and keyboard interruption.
        """
        self.addCleanup(logging.root.setLevel, logging.root.level)
        exits = [("4", "Exiting..."), (KeyboardInterrupt, "Closing...")]
        for quiet, (choice, message) in product((True, False), exits):
            args = ["emulator", "--quiet"] if quiet else ["emulator"]
            with (
                self.subTest(quiet=quiet, choice=choice),
                redirect_stdout(StringIO()) as out,
                redirect_stderr(StringIO()) as err,
                patch("sys.argv", args),
                patch("builtins.input", side_effect=[choice]),
                patch.object(logging.root, "handlers", []),
            ):
                with self.assertRaises(SystemExit) as exc:
                    main()
                self.assertEqual(exc.exception.code, 0)
                self.assertIn("4. Quit", out.getvalue())
                self.assertEqual("####" in out.getvalue(), not quiet)
                self.assertNotIn(message, out.getvalue())
                self.assertEqual(err.getvalue().count(message), int(not quiet))

    def test_worker_failure(self) -> None:
        """
        Report a stopped worker once and exit with an error.

        Check both session loops without starting a worker.
        """
        menu = Menu()
        for loop in (menu._headless_loop, menu._interactive_loop):
            with self.subTest(loop=loop.__name__), redirect_stdout(StringIO()) as out:
                with self.assertLogs(level=logging.ERROR) as logs, self.assertRaises(SystemExit) as exc:
                    loop()
                self.assertEqual(exc.exception.code, 1)
                self.assertEqual(out.getvalue(), "")
                self.assertEqual(logs.output, ["ERROR:root:NMEA thread terminated unexpectedly"])

    def test_transport_failure(self) -> None:
        """
        Report each failed transport once with its cause and relevant guidance.

        Simulate failures without opening sockets or serial devices.
        """
        for transport in ("bind", "tcp", "udp", "serial"):
            with self.subTest(transport=transport):
                gps = NmeaMsg(parse_position("5430N 01920E"), altitude=0, speed=0, heading=0)
                with (
                    redirect_stdout(StringIO()) as out,
                    self.assertLogs(level=logging.ERROR) as logs,
                    patch("nmea_gps_emulator.custom_thread.exit_script", side_effect=SystemExit),
                    patch("socket.socket") as factory,
                    patch("serial.Serial", side_effect=serial.SerialException("test failure")),
                    self.assertRaises(SystemExit),
                ):
                    sock = factory.return_value.__enter__.return_value
                    error = OSError(1, "test failure")
                    if transport == "bind":
                        sock.bind.side_effect = error
                        run_telnet_server_thread("127.0.0.1", 3000, gps)
                    elif transport == "serial":
                        config = SerialConfig(port="COM1", baudrate=9600, bytesize=8, parity="N", stopbits=1, timeout=1)
                        NmeaSerialThread(config, nmea_object=gps).run()
                    else:
                        sock.connect.side_effect = error if transport == "tcp" else None
                        sock.sendto.side_effect = error
                        NmeaStreamThread(transport, 3000, "127.0.0.1", nmea_object=gps).run()
                self.assertEqual(out.getvalue(), "")
                self.assertEqual(len(logs.records), 1)
                message = logs.records[0].getMessage()
                self.assertIn("test failure", message)
                if transport == "bind":
                    self.assertIn("IP/port", message)
                elif transport == "serial":
                    self.assertIn("permissions", message)

    def test_serial_defaults(self) -> None:
        """
        Use the displayed default when the user presses Enter.

        Include a platform that uses the fallback port.
        """
        for system, port in (("Windows", "COM1"), ("Linux", "/dev/ttyUSB0"), ("Darwin", "/dev/ttyUSB0")):
            with (
                self.subTest(system=system),
                redirect_stdout(StringIO()) as out,
                patch("platform.system", return_value=system),
                patch("serial.tools.list_ports.comports", return_value=[Mock(device=port)]),
                patch("builtins.input", side_effect=["", ""]),
            ):
                self.assertEqual(serial_config_input()["port"], port)
                self.assertIn(f"Default: {port}", out.getvalue())

"""Tests for TCP server socket setup and client sessions."""

import socket
import unittest
from unittest.mock import Mock, call, patch

from nmea_gps_emulator.custom_thread import NmeaSrvThread, NmeaStreamThread, run_telnet_server_thread
from nmea_gps_emulator.nmea_gps import NmeaMsg
from nmea_gps_emulator.validators import parse_position


class TestTcpServerSocketSetup(unittest.TestCase):
    """Tests for TCP server socket setup and quick restarts."""

    def test_reuseaddr_is_set_before_bind(self) -> None:
        """SO_REUSEADDR is enabled before binding the TCP server socket."""
        sock = Mock()
        sock.__enter__ = Mock(return_value=sock)
        sock.__exit__ = Mock(return_value=None)
        sock.accept.side_effect = KeyboardInterrupt

        with (
            patch("nmea_gps_emulator.custom_thread.socket.socket", return_value=sock),
            self.assertRaises(KeyboardInterrupt),
        ):
            run_telnet_server_thread("0.0.0.0", 3000, Mock())

        sock.setsockopt.assert_called_once_with(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind.assert_called_once_with(("0.0.0.0", 3000))
        self.assertLess(
            sock.mock_calls.index(call.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)),
            sock.mock_calls.index(call.bind(("0.0.0.0", 3000))),
        )


class TestTcpStream(unittest.TestCase):
    """Tests for outbound TCP streaming."""

    def test_tcp_stream_sends_complete_sentence(self) -> None:
        """A short socket write must not truncate the sentence."""
        gps = NmeaMsg(parse_position("5430N 01920E"), altitude=0, speed=0, heading=0)
        worker = NmeaStreamThread("tcp", 3000, "127.0.0.1", nmea_object=gps)
        received = bytearray()

        def short_write(data: bytes) -> int:
            received.extend(data[:5])
            return min(5, len(data))

        with (
            patch("nmea_gps_emulator.custom_thread.socket.socket") as socket_factory,
            patch("nmea_gps_emulator.custom_thread.time.sleep", side_effect=StopIteration),
            self.assertRaises(StopIteration),
        ):
            conn = socket_factory.return_value.__enter__.return_value
            conn.send.side_effect = short_write
            conn.sendall.side_effect = received.extend
            worker.run()
        self.assertEqual(received, str(gps.gga).encode())


class TestTcpClientSession(unittest.TestCase):
    """Tests for navigation updates and TCP client shutdown."""

    def setUp(self) -> None:
        self.gps = NmeaMsg(parse_position("5430N 01920E"), altitude=0, speed=3.0, heading=3.0)
        self.conn = Mock(spec=socket.socket)
        # End the session on the first write, after one navigation update.
        self.conn.sendall.side_effect = BrokenPipeError
        self.worker = NmeaSrvThread(self.gps, conn=self.conn)

    def test_speed_can_be_set_to_zero(self) -> None:
        self.worker.set_speed(0.0)
        self.worker.run()
        self.assertEqual(self.gps.gprmc.sog, 0.0)
        self.assertEqual(self.gps.gprmc.cmg, 3.0)

    def test_heading_can_be_set_to_zero(self) -> None:
        self.worker.set_heading(0.0)
        self.worker.run()
        self.assertEqual(self.gps.gprmc.cmg, 0.0)
        self.assertEqual(self.gps.gprmc.sog, 3.0)

    def test_tcp_client_disconnect(self) -> None:
        self.worker.run()
        self.conn.sendall.assert_called_once()
        self.conn.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()

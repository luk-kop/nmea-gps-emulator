"""Shared type definitions for the NMEA GPS Emulator."""

from dataclasses import dataclass, field
from typing import TypedDict


@dataclass
class CliConfig:
    """Parsed CLI configuration passed to the Menu controller."""

    mode: str
    position: dict[str, str]
    speed: float
    heading: float
    altitude: float
    ip: str
    port: int
    protocol: str
    serial_port: str | None
    baudrate: int
    headless: bool
    # Explicit navigation options override menu defaults, even when set to zero.
    provided: frozenset[str] = field(default_factory=frozenset)


class SerialConfig(TypedDict):
    """Serial port settings shared by CLI and interactive sessions."""

    port: str
    baudrate: int
    bytesize: int
    parity: str
    stopbits: int
    timeout: int

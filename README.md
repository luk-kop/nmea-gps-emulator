# NMEA-GPS Emulator

[![Python >=3.12](https://img.shields.io/badge/python-%3E%3D3.12-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/github/license/luk-kop/nmea-gps-emulator)](LICENSE)
[![CI](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/ci.yml/badge.svg)](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/ci.yml)
[![CI Multi-Platform](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/ci-multiplatform.yml/badge.svg)](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/ci-multiplatform.yml)
[![CodeQL](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/codeql.yml/badge.svg)](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/codeql.yml)
[![Release](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/release.yml/badge.svg)](https://github.com/luk-kop/nmea-gps-emulator/actions/workflows/release.yml)
[![codecov](https://codecov.io/gh/luk-kop/nmea-gps-emulator/branch/main/graph/badge.svg)](https://codecov.io/gh/luk-kop/nmea-gps-emulator)
[![uv](https://img.shields.io/badge/dev%20workflow-uv-DE5FE9)](https://docs.astral.sh/uv/)

**NMEA-GPS Emulator** simulates a moving GPS receiver for testing applications that consume NMEA 0183 data. Choose a transport from the interactive menu or configure it on the command line.

- **TCP server** listens for up to 10 simultaneous clients.
- **TCP stream** connects to a listening TCP server.
- **UDP stream** sends datagrams to a destination address and port.
- **Serial** writes to a physical or virtual serial port.

***

## Table of Contents

- [Quick Start](#quick-start)
- [Features](#features)
- [How It Works](#how-it-works)
- [Getting Started](#getting-started)
- [Running the Application](#running-the-application)
- [Command-line Options](#command-line-options)
- [Contributing](#contributing)

***

## Quick Start

From a checkout with [uv](https://docs.astral.sh/uv/) installed, start a local TCP server moving east at 10.5 knots.

```bash
uv run python -m nmea_gps_emulator --mode tcp-server --headless --speed 10.5 --heading 90
```

In a second terminal, connect with OpenBSD netcat to see the NMEA sentences.

```bash
nc 127.0.0.1 2020
```

For UDP, stop the TCP example with Ctrl+C in both terminals. Start the receiver first.

```bash
nc -u -l 127.0.0.1 5000
```

Then start the emulator in the other terminal.

```bash
uv run python -m nmea_gps_emulator --mode stream --protocol udp --port 5000 --headless --speed 5
```

## Features

- Generates standard NMEA 0183 sentences for a simulated moving GPS receiver.
- Supports interactive setup and direct startup for all four transports.
- Accepts startup parameters for position, speed, heading, altitude, network target, protocol, serial port, and baudrate.
- Allows runtime speed and heading changes after transmission starts, unless `--headless` is enabled.
- Supports `--headless` foreground execution for supervisors, containers, and scripts that should not read from stdin after startup.
- Provides `--quiet` and `--verbose` output modes for automation and troubleshooting.
- Validates CLI inputs at startup, including compact GPS position format, heading, speed, IPv4 address, port, serial requirements, and baudrate choices.
- Updates position every second using WGS84 geodetic calculations from `pyproj`.
- Sends a complete NMEA sentence batch every second with checksums and simulated satellite/fix data.

Supported NMEA sentence types

```text
GPGGA - Global Positioning System Fix Data
GPGLL - Position data: position fix, time of position fix, and status
GPRMC - Recommended minimum specific GPS/Transit data
GPGSA - GPS DOP and active satellites
GPGSV - GPS Satellites in view
GPHDT - True Heading
GPVTG - Track made good and ground speed
GPZDA - Date & Time
```

Example batch

```text
$GPGGA,173124.00,5430.000,N,01921.029,E,1,09,0.92,15.2,M,32.5,M,,*6C
$GPGSA,A,3,22,11,27,01,03,02,10,21,19,,,,1.56,0.92,1.25*02
$GPGSV,4,1,15,26,25,138,53,16,25,091,67,01,51,238,77,02,45,085,41*79
$GPGSV,4,2,15,03,38,312,01,30,68,187,37,11,22,049,44,09,67,076,71*77
$GPGSV,4,3,15,10,14,177,12,19,86,235,37,21,84,343,95,22,77,040,66*79
$GPGSV,4,4,15,08,50,177,60,06,81,336,46,27,63,209,83*4C
$GPGLL,5430.000,N,01921.029,E,173124.000,A,A*59
$GPRMC,173124.000,A,5430.000,N,01921.029,E,10.500,90.0,051121,,,A*65
$GPHDT,90.0,T*0C
$GPVTG,90.0,T,,M,10.5,N,19.4,K*51
$GPZDA,173124.000,05,11,2021,0,0*50
```

***

## How It Works

The emulator simulates realistic GPS receiver behavior through several key components:

### Application Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI as __main__.py
    participant Menu as Menu Controller
    participant GPS as NmeaMsg
    participant Worker as Mode Worker
    participant Target as Serial Port / Network Peer

    User->>CLI: nmea-gps-emulator [args...]
    CLI->>CLI: Parse & validate arguments
    CLI->>Menu: Menu(cli_config=config)

    alt Interactive mode (--mode interactive, default)
        Menu->>User: Display menu, select mode (1-4)
        Menu->>User: Prompt for position, heading, speed
        Note over Menu,User: Enter accepts CLI or menu defaults. Altitude is applied directly.
        User->>Menu: Provide parameters
        Menu->>User: Prompt for selected mode configuration
        Note over Menu,User: Serial port, TCP server bind, or stream target
    else Direct-start mode (serial / tcp-server / stream)
        Menu->>Menu: Start mode directly from cli_config
    end

    Menu->>GPS: Create NmeaMsg(position, altitude, speed, heading)
    Menu->>Worker: Start serial, stream, or TCP listener thread

    alt Headless mode (--headless)
        Menu->>Worker: Monitor worker health without stdin prompts
    else Runtime input enabled
        User->>Menu: Change speed / heading
        Menu->>GPS: Update parameters
    end

    opt TCP server mode
        Target->>Worker: Connect as TCP client
        Worker->>Worker: Start per-client sender thread
    end

    loop Every second
        Worker->>GPS: Request next sentence batch
        GPS->>GPS: Update position (geodetic calc)
        GPS->>GPS: Generate NMEA sentences
        Worker->>Target: Send NMEA data
    end
```

### Position Calculation

- Uses **pyproj** library for geodetic calculations on the WGS84 ellipsoid
- Calculates new positions based on current speed, heading, and time elapsed
- Keeps full precision between updates and rounds coordinates to three decimal places of minutes for NMEA output
- Updates position every second based on the unit's velocity vector

### NMEA Sentence Generation

- Generates 8 sentence types. With 15 simulated satellites, each batch contains 11 sentences, including 4 GPGSV sentences.
- Ends each sentence with a two-digit uppercase hexadecimal XOR checksum and CRLF (`\r\n`).
- Simulates realistic GPS data including:
  - Satellite information (GPGSV) with pseudo-random satellite positions and signal strengths
  - Dilution of Precision (DOP) values for position accuracy estimation
  - UTC timestamps from the system clock

### Threading Architecture

The main thread handles runtime input or monitors worker health in headless mode. Worker threads use locks to read and update navigation targets.

- **TCP server** starts a sender for each accepted client. The first active sender advances the shared GPS simulation. If a client disconnects, its sender stops and the server continues listening.
- **TCP stream** opens one outbound connection. A connection failure or broken connection stops the emulator. It does not reconnect automatically.
- **UDP stream** sends each sentence in a separate datagram. The sender does not require confirmation from a receiver.
- **Serial** writes sentences to the selected port using 8 data bits, no parity and 1 stop bit (8N1).

### Data Transmission

Each sender aims to transmit one batch per second, with a 50 ms delay between sentences. Position updates use elapsed time and the current speed and heading. During runtime changes, speed adjusts by up to 3 knots and heading by up to 3 degrees per update.

***

## Getting Started

Below instructions will get you a copy of the project up and running on your local machine.

### Requirements

**Python 3.12 or higher is required.** If your system has an older Python version, you can use [pyenv](https://github.com/pyenv/pyenv) to install and manage multiple Python versions:

```bash
# Install Python 3.12 with pyenv
pyenv install 3.12
pyenv local 3.12  # Set Python 3.12 for this project
```

Development workflows use [uv](https://docs.astral.sh/uv/) for dependency syncing and command execution:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Python third party packages:

- [pyproj](https://pypi.org/project/pyproj/)
- [pyserial](https://pypi.org/project/pyserial/)
- [psutil](https://pypi.org/project/psutil/)

Serial mode requires access to a physical or virtual serial port. A direct connection between two RS-232 computers typically uses a null modem cable.

On Linux, check the device permissions with `ls -l /dev/ttyUSB0`. If the device belongs to the `dialout` group and your account is authorized to use it, add your account to that group and log out and back in.

```bash
sudo usermod -aG dialout "$USER"
```

### Installation

#### Option 1: Install from wheel file (Recommended)

Download the wheel file from the [releases page](https://github.com/luk-kop/nmea-gps-emulator/releases) and install it:

```bash
python -m pip install nmea_gps_emulator-*.whl
```

#### Option 2: Development installation

```bash
git clone https://github.com/luk-kop/nmea-gps-emulator.git
cd nmea-gps-emulator
uv sync --extra dev
```

Common development commands:

| Command | Description |
| --- | --- |
| `make help` | List available Makefile targets. |
| `make sync` | Create or update the uv environment with development dependencies. |
| `make test` | Run tests with coverage. |
| `make lint` | Run Ruff lint checks. |
| `make format` | Format Python files with Ruff. |
| `make format-check` | Check formatting without modifying files. |
| `make typecheck` | Run mypy. |
| `make check` | Run lint, format check, type check, and tests. |
| `make lock-check` | Check that `uv.lock` is up to date. |
| `make diff-check` | Check staged and unstaged changes for whitespace errors and conflict markers. |
| `make verify` | Run lock and diff checks, `make check`, build, and dependency audit before a PR. |
| `make audit` | Check installed dependencies for known vulnerabilities with `pip-audit`. |
| `make build` | Build source and wheel distributions. |
| `make run` | Run the emulator from the local uv environment. Pass CLI options with `ARGS="..."`. |
| `make clean` | Remove local virtual environments, build artifacts, caches and coverage files. |

Development run examples:

```bash
# Show CLI help
make run ARGS="--help"

# Start interactive mode with prompt defaults pre-seeded
make run ARGS='--position "4807N 01131E" --speed 12.5 --heading 90'

# Start TCP server mode
make run ARGS='--mode tcp-server --ip 0.0.0.0 --port 3000'

# Start TCP server mode without runtime stdin prompts
make run ARGS='--mode tcp-server --headless --ip 0.0.0.0 --port 3000'

# Send UDP stream data to a remote host
make run ARGS="--mode stream --protocol udp --ip 192.168.1.100 --port 5000"

# Run serial mode
make run ARGS="--mode serial --serial-port /dev/ttyUSB0 --baudrate 9600"
```

## Running the Application

### If installed from wheel file

```bash
nmea-gps-emulator
```

### If using development installation

```bash
uv run python -m nmea_gps_emulator
```

## Command-line Options

Omit `--mode` to open the setup menu. Select `tcp-server`, `stream` or `serial` to skip setup. Serial mode requires `--serial-port`. Add `--headless` to disable runtime input as well.

```bash
nmea-gps-emulator [OPTIONS]
```

### General options

| Option | Short | Description | Default |
| --- | --- | --- | --- |
| `--help` | `-h` | Show help message and exit | |
| `--quiet` | `-q` | Suppress informational messages (only show errors and user prompts) | |
| `--verbose` | `-v` | Enable verbose output with detailed debug information | |
| `--mode` | `-m` | Operating mode: `serial`, `tcp-server`, `stream`, `interactive` | `interactive` |
| `--headless` | | Disable runtime stdin prompts after startup. Requires `serial`, `tcp-server`, or `stream` mode | |

`--quiet` and `--verbose` are mutually exclusive and cannot be used together.

### Defaults by startup mode

The option tables below show CLI defaults for direct startup. Pressing Enter in the setup menu uses the following defaults unless overridden by a navigation option.

| Setting | Direct startup | Interactive menu |
| --- | --- | --- |
| Speed | 0 knots | 10.5 knots |
| Heading | 0° | 90° |
| TCP server bind address | `127.0.0.1` | `0.0.0.0` (all IPv4 interfaces) |
| Stream destination | `127.0.0.1` | `127.0.0.1` |
| Network port | 2020 | 10110 |
| Serial port | Required | `COM1` on Windows, `/dev/ttyUSB0` elsewhere, if detected |
| Serial baud rate | 4800 | 9600 |

In the menu, `--position`, `--heading` and `--speed` set the values accepted by pressing Enter, including explicit zeros. The position prompt shows a format example and keeps the configured coordinates hidden. The emulator applies `--altitude` directly without a prompt. The menu asks for network or serial settings separately. It also accepts baud rates of 300, 600, 1200, 2400, 14400 and 128000 in addition to the CLI choices.

### Navigation parameters

| Option | Short | Description | Default |
| --- | --- | --- | --- |
| `--position` | `-p` | GPS position in compact format, e.g. `5430N 01920E` | `5430N 01920E` |
| `--speed` | `-s` | Speed in knots (0-999) | `0.0` |
| `--heading` | `-c` | Course in degrees (0 ≤ heading < 360) | `0.0` |
| `--altitude` | `-a` | Altitude in meters | `15.2` |

The position format is `DDMMH DDDMMH` where `DD`/`DDD` are degrees, `MM` are minutes, and `H` is the hemisphere (`N`/`S` for latitude, `E`/`W` for longitude). Latitude ranges from `0000N` to `9000N`/`S`, longitude from `00000E` to `18000E`/`W`.

### Network parameters for `tcp-server` and `stream`

| Option | Description | Default |
| --- | --- | --- |
| `--ip` | IPv4 address (bind address for tcp-server, target for stream) | `127.0.0.1` |
| `--port` | Port number (1-65535) | `2020` |
| `--protocol` | Transport protocol: `tcp`, `udp` (stream mode only) | `tcp` |

### Serial parameters for `serial`

| Option | Description | Default |
| --- | --- | --- |
| `--serial-port` | Serial device path, e.g. `/dev/ttyUSB0` or `COM1` (required for serial mode) | |
| `--baudrate` | Baudrate: `4800`, `9600`, `19200`, `38400`, `57600`, `115200` | `4800` |

### Usage examples

```bash
# Interactive mode (default) - shows menu and prompts for all inputs
nmea-gps-emulator

# Quiet mode - keep the interactive prompts and suppress informational logs
nmea-gps-emulator --quiet

# Verbose mode - detailed diagnostic information for troubleshooting
nmea-gps-emulator --verbose

# TCP Server mode - listen on 0.0.0.0:3000 with custom position and speed
nmea-gps-emulator --mode tcp-server --ip 0.0.0.0 --port 3000 --position "4807N 01131E" --speed 12.5 --heading 90

# TCP Server mode without runtime stdin prompts, suitable for supervisors
nmea-gps-emulator --mode tcp-server --headless --ip 0.0.0.0 --port 3000

# UDP Stream mode - send to a remote host
nmea-gps-emulator --mode stream --ip 192.168.1.100 --port 5000 --protocol udp --speed 5.0

# TCP Stream mode with defaults
nmea-gps-emulator -m stream

# Serial mode - transmit on /dev/ttyUSB0 at 9600 baud
nmea-gps-emulator --mode serial --serial-port /dev/ttyUSB0 --baudrate 9600

# Serial mode on Windows
nmea-gps-emulator --mode serial --serial-port COM3

# Interactive mode pre-seeded with navigation parameters
nmea-gps-emulator --position "4807N 01131E" --speed 12.5 --heading 90
```

### Runtime controls

Direct startup skips the menu. A TCP server waits for a client before sending data. Press Enter at the runtime prompt to change heading and speed. Enter a speed of `0` to slow to a stop or a heading of `0` to turn north.

Use `--headless` with a direct startup mode to run in the foreground without reading stdin. Speed and heading stay fixed. Add `--quiet` separately to reduce logging.

### Argument validation

The parser checks types and option choices in every mode. Mode-specific checks apply only where relevant. For example, serial mode ignores the IP address, but an unsupported `--protocol` value still causes a parsing error.

- `--position` must match the compact GPS format (e.g. `5430N 01920E`)
- `--speed` must be between 0 and 999
- `--heading` accepts decimal values from 0 inclusive to 360 exclusive. Manual heading input accepts integers from 0 through 359.
- `--port` must be between 1 and 65535
- `--ip` must be a valid IPv4 address
- `--serial-port` is required when `--mode serial` is specified
- `--baudrate` must be one of: 4800, 9600, 19200, 38400, 57600, 115200
- `--headless` cannot be used with `--mode interactive`

### Output modes

Interactive menus, prompts and input validation feedback use standard output.
CLI argument errors and runtime logs use standard error. Runtime failures are reported once.

- **Default**: Shows informational messages including server status, client connections, and configuration details
- **Quiet mode** (`-q`): Shows interactive menus, prompts and errors. Hides the banner, informational messages and warnings.
- **Verbose mode** (`-v`): Displays detailed debug information including timing metrics, thread operations, and internal state changes. Useful for debugging and development

### Exit status

| Code | Meaning |
| --- | --- |
| 0 | Help displayed, Quit selected or Ctrl+C handled by the emulator |
| 1 | Validation failed after parsing, or the main loop detected a stopped worker |
| 2 | Argument parsing failed, for example due to an unknown option or invalid choice |

Some transport errors terminate the process directly. On POSIX systems this can result in SIGTERM instead of a numeric application exit code.

### Interactive menu

```text
Choose emulator option:
  1. NMEA Serial
  2. NMEA TCP Server
  3. NMEA TCP or UDP Stream
  4. Quit
>
```

***

## Contributing

Contributions are welcome. Run `make check` during development. Before opening a pull request,
run the full local verification. The dependency audit requires network access.

```bash
make verify
```

Keep individual files within the 10 MB limit enforced by CI. Pull requests must have a non-empty description and a semantic title such as `fix: validate serial mode` or `docs: update usage examples`. Branch names must follow the configured naming convention:

**Valid branch name prefixes:**

- `feature/` or `feat/` - New features
- `fix/` or `bugfix/` - Bug fixes
- `hotfix/` - Urgent fixes
- `docs/` - Documentation changes
- `chore/` - Maintenance tasks
- `refactor/` - Code refactoring
- `test/` - Test additions or modifications
- `ci/` - CI/CD changes
- `release/` - Release preparation
- `dependabot/` - Automated dependency updates

**Example:** `feature/add-nmea-sentence` or `fix/serial-port-timeout`

Pull requests that do not follow these rules will be rejected by CI validation.

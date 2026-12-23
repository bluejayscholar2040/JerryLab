
# Python Network Diagnostics Automation

Version: 1.0

## Project Objective

Develop an automated network diagnostics tool using
Python to perform connectivity tests, DNS resolution,
performance measurements, and report generation.

## Features

- Automated ICMP connectivity testing
- DNS hostname resolution
- Network latency measurements
- Error and timeout handling
- Timestamped diagnostic reporting
- Local text file generation

## Technologies

- Python 3.13.13
- Android and Termux
- subprocess
- socket
- time
- datetime
- pathlib

## Installation and Usage

Run the following command from the project directory:

    python network_diagnostics.py

The program generates a file named:

    diagnostic-report.txt

## Verified Test Results

Test date: December 23, 2026

| Measurement | Result |
|---|---|
| Program execution | Successful |
| Packets transmitted | 4 |
| Packets received | 4 |
| Packet loss | 0% |
| Minimum latency | 21.084 ms |
| Average latency | 37.248 ms |
| Maximum latency | 51.902 ms |
| DNS lookup time | 35.95 ms |
| Report generation | Successful |

## Current Limitations

- Uses predefined public test destinations.
- Overwrites the previous diagnostic report.
- Failure-handling behavior requires further testing.
- DNS lookup timing may include cached responses.

## Future Development

- Custom network destinations
- Historical report storage
- CSV and JSON exports
- Automated performance analysis
- Interactive monitoring dashboard

## Skills Demonstrated

- AI-assisted Python development
- Network automation
- Functional programming structure
- Operating system integration
- Network performance analysis
- Software testing
- Technical documentation

## Development Methodology

Developed with AI assistance and manually implemented,
executed, and tested in a personal Android Termux
environment.

## Author

Jerry Williams

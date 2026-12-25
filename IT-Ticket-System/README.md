# JerryLab Service Desk v2.0

## Application Preview

![JerryLab Service Desk Dashboard](dashboard-preview.png)

## Overview

A full-stack IT support and incident management
application developed using Python, Flask, SQLite,
HTML, and CSS.

The project evolved from a command-line ticket
management system into a browser-based service desk.

## Features

- Technician authentication and session management
- Password hashing and CSRF protection
- Ticket creation, searching, and filtering
- Priority and incident status management
- Individual ticket detail pages
- Troubleshooting and resolution notes
- SQLite relational database storage
- Dynamic analytics and performance graphs
- Command-line reporting and management

## Local Installation

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local technician password:

```bash
python setup_account.py
```

Launch the local development server:

```bash
python -m flask --app app run --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 in a browser.

The default username is jerry. Use the password
created during account setup.

## Original Command-Line Application

```bash
python3 main.py
```

## Skills Demonstrated

- Full-stack software development
- Database design and SQL
- IT incident management
- Data analytics and visualization
- Authentication and basic web security
- Application troubleshooting and testing
- Technical documentation

## Development Methodology

AI-assisted development supported implementation,
learning, troubleshooting, and documentation.
The application was developed and tested locally
using macOS.

## Limitations

This is a single-user educational project using
simulated support incidents. It is intended for
local development, not public production deployment.

Private credentials and database contents are
excluded from the repository.

## Author

Jerry Williams
JerryLab IT and Technology Portfolio

https://bluejayscholar2040.github.io/

# JerryAssets — IT Asset Management System

## Project Overview

JerryAssets is an independently developed, AI-assisted
IT asset management application built with Python,
Flask, and SQLite.

The project simulates equipment management and
technical support workflows within an IT department.

## Features

- Equipment inventory management
- Asset registration and editing
- Employee and department assignments
- Equipment search and status filtering
- Inventory analytics dashboard
- Maintenance history tracking
- Warranty expiration monitoring
- Password authentication and session protection
- CSV inventory and maintenance reports
- Read-only Service Desk ticket integration
- Local background service deployment
- JerryHub dashboard integration

## Technologies

- Python
- Flask
- SQLite
- SQL
- HTML and CSS
- macOS LaunchAgents
- Git and GitHub

## Local Installation

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python setup_jerryassets.py
    python app.py

Open:

http://127.0.0.1:8007/

The setup process creates an empty inventory database
and prompts for local login credentials.

## Optional Integration

The ticket linking module expects a compatible
SQLite Service Desk database at:

    ~/JerryLab/IT-Ticket-System/tickets.db

The Service Desk database is accessed in read-only mode.

## Security and Development Scope

This application is designed for a single-user local
learning environment, not public production deployment.

Passwords, session secrets, databases, and private
records are excluded from this public repository.

## Skills Demonstrated

- IT asset management
- Relational database design
- Backend development
- Web application development
- Authentication and security
- Software testing
- Systems integration
- Technical documentation
- System administration

## Author

Jerry Williams

JerryLab | IT Support, Networking and Automation

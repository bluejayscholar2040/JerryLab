
# SSH Remote Access & Cross-Platform Administration

## Project Objective
Establish and verify remote terminal access between
Android and macOS using Secure Shell (SSH).

## Lab Environment
- Intel-based iMac
- macOS Monterey 12.7.6
- Android smartphone
- Termux
- OpenSSH
- Local wireless network

## Network Architecture

    Android (SSH Client)
            |
    Encrypted SSH Connection
            |
       Local Network
            |
       iMac (SSH Server)

## Implementation

1. Configured a mobile terminal environment using Termux.
2. Established SSH connectivity to the macOS workstation.
3. Accepted the server's ED25519 host key.
4. Authenticated using an authorized macOS user account.
5. Executed commands remotely.
6. Successfully terminated the SSH session.

## Test Results — December 22, 2026

| Measurement | macOS Client | Android Client |
|---|---|---|
| SSH version | 8.6p1 | 10.3p1 |
| Cryptographic library | LibreSSL 3.3.6 | OpenSSL 3.6.3 |
| Connectivity | Successful | Successful |
| Authentication | Successful | Successful |
| Command execution | Successful | Successful |
| Session termination | Successful | Successful |

## Remote System Verification

| Command | Result |
|---|---|
| whoami | Authorized user confirmed |
| hostname | Remote workstation identified |
| sw_vers | macOS Monterey 12.7.6 |
| pwd | Remote home directory confirmed |
| echo $SHELL | /bin/zsh |
| exit | Session successfully terminated |

## System Configuration

Changed the default login shell using:

    chsh -s /bin/zsh

Verified the configuration during a subsequent
SSH connection from Android.

## Security Observations

The Android SSH client reported that the connection
did not negotiate a post-quantum key exchange algorithm.

Future improvements:
- Evaluate SSH server upgrade options.
- Implement key-based authentication.
- Independently verify host key fingerprints.

## Skills Demonstrated
- Remote system administration
- Client-server architecture
- SSH authentication
- Network security fundamentals
- Android and macOS interoperability
- Unix shell configuration
- Technical troubleshooting
- Technical documentation

## Conclusion
Both SSH clients successfully authenticated and
executed commands on the macOS SSH server.

The Android test demonstrated successful cross-platform
remote administration from a separate device.

## Methodology
Tests were performed manually using personal lab
equipment. AI tools assisted with troubleshooting,
technical research, and documentation.

Sensitive network identifiers have been omitted.

## Author
Jerry Williams

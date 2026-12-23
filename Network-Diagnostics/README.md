### 1. [Network Diagnostics & Troubleshooting](./Network-Diagnostics/README.md)
[View Technical Test Results](./Network-Diagnostics/test-results-2026-12-22.md) 

## Project Objective
Perform systematic network diagnostics to identify network configuration, verify connectivity, test DNS resolution, and analyze packet routing.

## Lab Environment
- Intel-based iMac
- macOS Monterey 12.7.6
- Eero network
- Unix command-line interface

## Tools and Commands

| Command | Purpose |
|---|---|
| ifconfig | Inspect network interfaces |
| route -n get default | Identify the default gateway |
| ping | Test network connectivity |
| dig | Verify DNS resolution |
| traceroute | Analyze network routing |
| arp -a | Inspect the ARP table |

## Testing Procedure

### 1. Network Interface Identification
Used ifconfig to inspect available network interfaces and identify the active network interface.

### 2. Local Network Connectivity
Identified the default gateway and performed a ping test.

Result: 0% packet loss.

### 3. External Network Connectivity
Executed the following command:

    ping -c 4 8.8.8.8

Result: 0% packet loss, confirming external IP connectivity during testing.

### 4. DNS Resolution
Executed the following command:

    dig google.com

Results:
- DNS response status: NOERROR
- Query time: 39 milliseconds
- Successful hostname resolution

### 5. Network Routing
Executed the following command:

    traceroute 8.8.8.8

Results:
- Destination reached in 10 hops
- Intermediate hops 6 and 8 did not respond
- Final recorded response: 16.444 milliseconds

Intermediate timeouts did not prevent successful communication with the destination.

## Troubleshooting Conclusion
The tests confirmed successful local connectivity, external IP connectivity, DNS resolution, and routing at the time of testing.

## Skills Demonstrated
- TCP/IP networking
- DNS troubleshooting
- Network configuration analysis
- Command-line navigation
- Network latency analysis
- Logical reasoning
- Systematic troubleshooting
- Technical documentation

## AI-Assisted Learning
AI tools supported command selection, interpretation of results, and technical documentation. Network tests were performed manually in the lab environment.

## Author
Jerry Williams

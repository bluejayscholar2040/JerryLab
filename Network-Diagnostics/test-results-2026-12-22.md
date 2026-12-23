
# Network Diagnostic Test Results

Date: December 22, 2026
Platform: macOS Monterey

## Network Configuration

- Active interface: en1
- Subnet mask: 255.255.252.0
- CIDR notation: /22
- MTU: 1500 bytes
- Local IP addresses and MAC addresses withheld for privacy.

## External Connectivity Test

Command: ping -c 4 8.8.8.8

- Packets transmitted: 4
- Packets received: 4
- Packet loss: 0.0%
- Minimum latency: 14.737 ms
- Average latency: 14.945 ms
- Maximum latency: 15.406 ms
- Standard deviation: 0.274 ms

## DNS Resolution Test

Command: dig google.com

- Response status: NOERROR
- DNS answers: 6 IPv4 records
- Query time: 32 ms
- DNS resolution successful.

## Routing Test

Command: traceroute 8.8.8.8

- Destination reached at hop 9.
- Final destination response: 13.209 ms.
- Intermediate hops showed partial or complete probe timeouts.
- The destination remained reachable.

## Comparison with Previous Testing

| Measurement | Previous | Current |
|---|---:|---:|
| Packet loss | 0% | 0% |
| DNS query time | 39 ms | 32 ms |
| Destination hops | 10 | 9 |
| Final traceroute RTT | 16.444 ms | 13.209 ms |

## Conclusion

Testing confirmed successful external connectivity,
DNS resolution, and network routing.

Intermediate traceroute timeouts did not prevent
successful communication with the destination.

## Skills Demonstrated

- Network interface analysis
- IPv4 subnetting
- ICMP diagnostics
- DNS resolution
- Routing analysis
- Performance comparison
- Technical documentation

## Methodology

Tests were executed manually on a personal iMac.
AI-assisted tools supported interpretation and
documentation of the recorded results.

Sensitive network identifiers have been removed.

Author: Jerry Williams

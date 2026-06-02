# Security Policy

json-rescue parses untrusted text, so security reports are welcome.

## Supported versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

## Reporting a vulnerability

Please do not open a public issue for vulnerabilities. Email the maintainers with:

- a minimal reproduction,
- affected version or commit,
- expected impact,
- any suggested mitigation.

json-rescue does not execute JSON content and makes no network calls by default. Still,
callers should treat parsed content as untrusted input and validate it against their own
schemas before acting on it.

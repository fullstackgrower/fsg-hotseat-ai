# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.9.x   | :white_check_mark: |

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability in HotSeatAI, please report it responsibly.

### How to Report

**Please do NOT create a public GitHub issue for security vulnerabilities.**

Instead, use one of these methods:

1. **GitHub Private Vulnerability Reporting** (Preferred)
   - Go to the [Security tab](../../security) of this repository
   - Click "Report a vulnerability"
   - Fill out the form with details

2. **Email**
   - Send details to the repository owner via GitHub profile contact

### What to Include

When reporting a vulnerability, please include:

- Description of the vulnerability
- Steps to reproduce the issue
- Potential impact assessment
- Any suggested fixes (optional)
- Your contact information for follow-up

### What to Expect

- **Acknowledgment**: We will acknowledge receipt within 48 hours
- **Assessment**: We will assess the severity and impact
- **Updates**: We will keep you informed of our progress
- **Resolution**: We aim to resolve critical issues promptly
- **Credit**: With your permission, we will credit you in the release notes

### Scope

This security policy applies to:

- The HotSeatAI application (all platforms)
- Official releases from this repository
- The codebase in the `main` branch

### Out of Scope

The following are generally out of scope:

- Third-party dependencies (report to upstream projects)
- Self-hosted instances with custom modifications
- Social engineering attacks
- Physical security attacks

## Security Design

HotSeatAI is designed with privacy and security as core principles:

- **100% Local Processing**: All AI inference runs on your device
- **No Telemetry**: We do not collect any usage data
- **No Network Required**: After initial model download, works offline
- **No Cloud Storage**: All data stays on your machine
- **Open Source**: Full transparency - audit the code yourself

For detailed security information, see [docs/SECURITY.md](docs/SECURITY.md).

## Third-Party Dependencies

We regularly monitor dependencies for known vulnerabilities using:

- `npm audit` for JavaScript dependencies
- `pip-audit` for Python dependencies
- GitHub Dependabot alerts

## Security Updates

Security fixes are released as patch versions (e.g., 0.9.1) and announced in:

- GitHub Releases
- CHANGELOG.md

# HotSeat AI Documentation

Welcome to the HotSeat AI documentation. For the main project overview, see the [root README](../README.md).

## Documentation Index

| Document | Description |
|----------|-------------|
| [QUICK-START.md](QUICK-START.md) | Get up and running in minutes |
| [INSTALL.md](INSTALL.md) | Detailed installation instructions |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture and components |
| [LLM.md](LLM.md) | AI/LLM integration and interview flow |
| [SECURITY.md](SECURITY.md) | Privacy, security, and data handling |

## Quick Links

### Getting Started

- [System Requirements](QUICK-START.md#prerequisites)
- [Installation](QUICK-START.md#installation)
- [First Session](QUICK-START.md#your-first-interview-session)

### Technical Deep Dives

- [Architecture Overview](ARCHITECTURE.md#system-architecture)
- [Development Environment](ARCHITECTURE.md#development-environment)
- [Production Binary](ARCHITECTURE.md#production-binary)
- [Interview Engine States](LLM.md#interview-engine)
- [Question Generation](LLM.md#question-generator)
- [Response Analysis](LLM.md#response-analysis)

### Privacy & Security

- [Data Backup](SECURITY.md#data-backup--recovery)
- [Import/Export](SECURITY.md#import--export-security)
- [Platform Security](SECURITY.md#platform-security-settings)

## Diagrams

### SVG Diagrams (in [`diagrams/`](diagrams/))

- `architecture-overview.svg` - High-level system architecture
- `production-binary.svg` - Production build structure
- `question-generator-flow.svg` - Question generation pipeline

### Mermaid Diagrams (inline in docs)

- Development environment flowchart - in [ARCHITECTURE.md](ARCHITECTURE.md#development-environment)
- Interview session data flow - in [ARCHITECTURE.md](ARCHITECTURE.md#interview-session-flow)
- Real-time communication flow - in [ARCHITECTURE.md](ARCHITECTURE.md#real-time-communication)
- Data persistence flow - in [ARCHITECTURE.md](ARCHITECTURE.md#data-persistence)
- Interview engine state machine - in [LLM.md](LLM.md#state-machine)
- Response analysis flow - in [LLM.md](LLM.md#analysis-flow)

## Screenshots

Application screenshots for documentation are stored in [`screenshots/`](screenshots/).

See [screenshots/README.md](screenshots/README.md) for the list of required screenshots.

## Contributing to Documentation

When updating documentation:

1. Keep technical accuracy as the priority
2. Use diagrams (SVG) instead of ASCII art
3. Include code examples where helpful
4. Test all links before committing
5. Update the table of contents when adding new sections

## Support

- [GitHub Issues](https://github.com/fullstackgrower/fsg-hotseat-ai/issues) - Bug reports
- [GitHub Discussions](https://github.com/fullstackgrower/fsg-hotseat-ai/discussions) - Questions

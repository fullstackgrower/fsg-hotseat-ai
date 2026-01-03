# Changelog

All notable changes to HotSeatAI will be documented in this file.

## [Unreleased]

### Bug Fixes

- Convert icons to RGBA format and rebrand to HotSeatAI ([d5c7b30](https://github.com/fullstackgrower/hotseat-ai/commit/d5c7b307980cbff27f639b3403fedb4977699569))

### Features

- Hybrid CI with self-hosted macOS runners ([8f21792](https://github.com/fullstackgrower/hotseat-ai/commit/8f217926afece430bef5201f2789bc2979e8dd49))

## [0.1.2] - 2026-01-03

### Bug Fixes

- Add aiosqlite as hidden import for PyInstaller ([3fbd20b](https://github.com/fullstackgrower/hotseat-ai/commit/3fbd20b3ffe88d42e38767bb5b65d4ec635e7353))

### Features

- Add icon generation script and update app icons ([91bb09d](https://github.com/fullstackgrower/hotseat-ai/commit/91bb09d7d1f5ce168b2773b8fd1308282feee4e9))

### Miscellaneous

- Bump version to 0.1.2 and add version management ([c8afe1c](https://github.com/fullstackgrower/hotseat-ai/commit/c8afe1c5d880a1d5abc5644099948af5ea611943))

## [0.1.1] - 2026-01-03

### Bug Fixes

- Use bash shell for Install Python Dependencies step ([fc5f27f](https://github.com/fullstackgrower/hotseat-ai/commit/fc5f27f91c9f06b968e334bc6f873b767a9dd9e6))
- Exclude pywhispercpp on macOS due to dylib packaging issues ([51b9d3d](https://github.com/fullstackgrower/hotseat-ai/commit/51b9d3d432b17fba1426d087c017cd42b9f2fe61))
- Build pywhispercpp from source on macOS to fix dylib issues ([96cbe74](https://github.com/fullstackgrower/hotseat-ai/commit/96cbe74ee173e934461dff7e86a94b5c7f735a16))
- Strip pywhispercpp code signatures before PyInstaller on macOS ([00e648b](https://github.com/fullstackgrower/hotseat-ai/commit/00e648b19b8fd576366f118b2109425f4dc4ae85))
- Resolve PyInstaller relative import issue on Linux ([a064adb](https://github.com/fullstackgrower/hotseat-ai/commit/a064adbd473272138c356569301333c91f15e1b2))
- Download Ollama binary during CI build for each platform ([4d1243c](https://github.com/fullstackgrower/hotseat-ai/commit/4d1243c4880f17529152ba462ef56b0f7e757214))

### Features

- Add user-selectable storage location on first run ([1eb56cd](https://github.com/fullstackgrower/hotseat-ai/commit/1eb56cd6002c2bef18793a142e7dc77f891e9ff8))

## [0.1.0] - 2026-01-03

### Bug Fixes

- Replace git-cliff-action with simple git log changelog ([71fb915](https://github.com/fullstackgrower/hotseat-ai/commit/71fb9157c629cd823905475abec7a1243b0d97b7))
- Convert app icons to RGBA format for Linux builds ([ed4842a](https://github.com/fullstackgrower/hotseat-ai/commit/ed4842a289644a2a8f19d9f08c3a327b808e5b1b))
- Skip macOS code signing when certificates not configured ([286ca44](https://github.com/fullstackgrower/hotseat-ai/commit/286ca445882dc7f7857a017f5896a66c0caf2613))
- Remove Ollama from bundled binaries ([6143d09](https://github.com/fullstackgrower/hotseat-ai/commit/6143d09e5433bd3777c19d0ece505a0cd7638aa8))
- Downgrade Tauri CLI to v1 and run build from project root ([6b89187](https://github.com/fullstackgrower/hotseat-ai/commit/6b8918761718c707d9f45d594d8c0edbd2ecd661))
- Run Tauri build directly instead of using tauri-action ([e7e7433](https://github.com/fullstackgrower/hotseat-ai/commit/e7e7433e94fdb7d2d7b158bb1d846d7742e6c0e9))
- Fix CI build failures for shared types and binary rename ([c1645d2](https://github.com/fullstackgrower/hotseat-ai/commit/c1645d26d53b7cfb74a4496752556545774ae26b))
- Update macOS runners from deprecated macos-13 to macos-15 ([8755c73](https://github.com/fullstackgrower/hotseat-ai/commit/8755c7303bf0a29597f863342939d29014964705))
- Interview Session now respects theme preference ([5a88fda](https://github.com/fullstackgrower/hotseat-ai/commit/5a88fdaf070f614c4b8a40d73576b1524ba15253))
- Session scores display, UTC timestamps, and About page updates ([7f81c56](https://github.com/fullstackgrower/hotseat-ai/commit/7f81c5671ed3168c68a08d34a7294be8eacf4a2e))
- Correct FilesystemStorage import name ([0fb23ef](https://github.com/fullstackgrower/hotseat-ai/commit/0fb23ef7409030e9e796542253e2ead8b3d23fa2))
- Add All Sessions button and remove Nonverbal Communication divider ([c1468be](https://github.com/fullstackgrower/hotseat-ai/commit/c1468be107a5899ee3e510771edcfb9973c7e8a6))
- Align page content width with navigation bar ([a5d8ad7](https://github.com/fullstackgrower/hotseat-ai/commit/a5d8ad7e0341adbc823424975958604260202fc7))
- Interview engine improvements and UI enhancements ([3c7dce3](https://github.com/fullstackgrower/hotseat-ai/commit/3c7dce3b6c070500aa5bb33d08872e6d6646d370))
- MediaPipe upgrade, video analysis, and UI improvements ([54ffdb5](https://github.com/fullstackgrower/hotseat-ai/commit/54ffdb5b7a4933ead5fff23a9a69bb17d80bbc62))
- Resolve multiple interview session bugs and UI improvements ([8f7a3e6](https://github.com/fullstackgrower/hotseat-ai/commit/8f7a3e61bfa0e028a48c5b8dc9b34ba8799311dd))

### Documentation

- Add application screenshots ([682cc6e](https://github.com/fullstackgrower/hotseat-ai/commit/682cc6ebf387fed10fa0b62664af7dd241c305af))

### Features

- Add multi-platform release workflow with Tauri builds ([9202e93](https://github.com/fullstackgrower/hotseat-ai/commit/9202e93391961a0a04200286a37b95f0c996b1d2))
- Migrate job applications from localStorage to database ([4fe42bd](https://github.com/fullstackgrower/hotseat-ai/commit/4fe42bd020095fa51275d8a4fba506d4e295c286))
- Enhanced demo seed script with resume optimization and transcripts ([229e306](https://github.com/fullstackgrower/hotseat-ai/commit/229e30645188077bdca86ae1c305d485f32cba6e))
- Add demo user seed script for showcasing app functionality ([321c341](https://github.com/fullstackgrower/hotseat-ai/commit/321c341b09ee5283f9b6b65741835b9bda192184))
- Resume management improvements and PDF generation enhancements ([727aa4c](https://github.com/fullstackgrower/hotseat-ai/commit/727aa4ca21385d8484db19e716feeaf9850e2895))
- Add resume optimization, reports restructuring, and behavioral analytics ([531c7e8](https://github.com/fullstackgrower/hotseat-ai/commit/531c7e8175a1727fb2d11ed00aff8cfba81323c1))
- Add interview simulator with race condition fixes and responsive UI ([6e89af7](https://github.com/fullstackgrower/hotseat-ai/commit/6e89af77901bc7199958ff3dbf9e95dd2fc4d406))

### Miscellaneous

- Add security scanning and dependency management ([45fd7cb](https://github.com/fullstackgrower/hotseat-ai/commit/45fd7cb2407bd519e1ad714c2bc25769c6bb7d30))
- Update gitignore and prepare repo for GitHub ([57c0359](https://github.com/fullstackgrower/hotseat-ai/commit/57c035904d466e2fa2717a4446e240c1befc6bd2))

---
*Generated with [git-cliff](https://git-cliff.org)*

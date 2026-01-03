# Release Process

This document describes the release process for Hotseat AI, following semantic versioning and best practices.

## Version Numbering

We follow [Semantic Versioning](https://semver.org/):

```text
MAJOR.MINOR.PATCH
```

- **MAJOR**: Breaking changes, incompatible API changes
- **MINOR**: New features, backwards compatible
- **PATCH**: Bug fixes, backwards compatible

Examples:

- `1.0.0` → `1.0.1` (bug fix)
- `1.0.1` → `1.1.0` (new feature)
- `1.1.0` → `2.0.0` (breaking change)

## Pre-release Checklist

Before creating a release, ensure:

- [ ] All tests pass locally
- [ ] No high/critical security vulnerabilities (`npm audit`, `pip-audit`)
- [ ] Version numbers updated in:
  - [ ] `src-tauri/tauri.conf.json` (`package.version`)
  - [ ] `src-tauri/Cargo.toml` (`version`)
  - [ ] `frontend/package.json` (`version`)
  - [ ] `backend/src/__init__.py` (if applicable)
- [ ] Changelog is up to date (or will be auto-generated)
- [ ] All PRs for this release are merged to `main`

## Creating a Release

### Method 1: Git Tag (Recommended)

```bash
# 1. Ensure you're on main and up to date
git checkout main
git pull origin main

# 2. Update version numbers (see files above)
# Edit the version in tauri.conf.json, Cargo.toml, package.json

# 3. Commit version bump
git add -A
git commit -m "chore(release): bump version to 1.2.0"
git push origin main

# 4. Create and push tag
git tag -a v1.2.0 -m "Release v1.2.0"
git push origin v1.2.0
```

This triggers the release workflow automatically.

### Method 2: Manual Workflow Dispatch

1. Go to **Actions** → **Release Build**
2. Click **Run workflow**
3. Enter version (e.g., `1.2.0`)
4. Check "Mark as pre-release" if applicable
5. Click **Run workflow**

## What the Release Workflow Does

1. **Prepare**: Extracts version from tag or input
2. **Build Backend**: Creates Python binaries for all platforms using PyInstaller
3. **Build Tauri**: Creates desktop apps for:
   - macOS (Apple Silicon & Intel)
   - Windows (x64)
   - Linux (x64)
4. **Create Release**:
   - Collects all artifacts
   - Generates SHA256 checksums
   - Creates changelog from commits
   - Creates draft GitHub release

## Release Artifacts

Each release includes:

| Platform | File | Format |
|----------|------|--------|
| macOS (ARM) | `Hotseat-AI_X.X.X_aarch64.dmg` | Disk Image |
| macOS (Intel) | `Hotseat-AI_X.X.X_x64.dmg` | Disk Image |
| Windows | `Hotseat-AI_X.X.X_x64-setup.exe` | Installer |
| Windows | `Hotseat-AI_X.X.X_x64.msi` | MSI Package |
| Linux | `hotseat-ai_X.X.X_amd64.deb` | Debian Package |
| Linux | `hotseat-ai_X.X.X_amd64.AppImage` | AppImage |
| All | `checksums.txt` | SHA256 Checksums |

## Publishing the Release

After the workflow completes:

1. Go to **Releases** in GitHub
2. Find the draft release
3. Review the changelog and artifacts
4. Edit release notes if needed
5. Uncheck "Set as a pre-release" for stable releases
6. Click **Publish release**

## Code Signing (Optional)

### macOS Notarization

To enable macOS notarization, add these secrets:

| Secret | Description |
|--------|-------------|
| `APPLE_CERTIFICATE` | Base64-encoded .p12 certificate |
| `APPLE_CERTIFICATE_PASSWORD` | Certificate password |
| `APPLE_SIGNING_IDENTITY` | e.g., "Developer ID Application: Your Name" |
| `APPLE_ID` | Your Apple ID email |
| `APPLE_PASSWORD` | App-specific password |
| `APPLE_TEAM_ID` | Your team ID |

### Windows Code Signing

For Windows, you'll need an EV code signing certificate. Add:

| Secret | Description |
|--------|-------------|
| `WINDOWS_CERTIFICATE` | Base64-encoded .pfx certificate |
| `WINDOWS_CERTIFICATE_PASSWORD` | Certificate password |

## Tauri Auto-Update (Future)

To enable auto-updates, set these secrets:

| Secret | Description |
|--------|-------------|
| `TAURI_PRIVATE_KEY` | Private key for signing updates |
| `TAURI_KEY_PASSWORD` | Key password |

Generate keys with:

```bash
npx @tauri-apps/cli signer generate -w ~/.tauri/hotseat-ai.key
```

## Rollback Process

If a release has critical issues:

1. **Do NOT delete the release** (users may have downloaded it)
2. Create a new patch release with the fix
3. Update release notes to warn about the issue
4. Consider marking the bad release as "pre-release"

## Hotfix Process

For urgent fixes to a released version:

```bash
# Create hotfix branch from the release tag
git checkout -b hotfix/v1.2.1 v1.2.0

# Make fixes
git commit -m "fix: critical bug description"

# Merge to main
git checkout main
git merge hotfix/v1.2.1

# Tag and release
git tag -a v1.2.1 -m "Hotfix: critical bug description"
git push origin main v1.2.1
```

## Commit Message Convention

Use [Conventional Commits](https://www.conventionalcommits.org/) for automatic changelog generation:

```text
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types:

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Formatting
- `refactor`: Code restructuring
- `perf`: Performance improvement
- `test`: Tests
- `chore`: Maintenance

Examples:

```text
feat(interview): add pause/resume functionality
fix(video): resolve camera permission error on macOS
docs: update installation instructions
chore(deps): update Tauri to v1.6
```

## Troubleshooting

### Build Failures

1. Check the workflow logs for specific errors
2. Common issues:
   - Missing Linux dependencies (webkit2gtk, etc.)
   - Rust target not installed
   - npm/pip cache issues

### Artifact Issues

- If artifacts are missing, check the upload step logs
- Ensure file paths match the expected Tauri output structure

### Signing Failures

- Verify secrets are correctly set
- Check certificate expiration
- Ensure proper entitlements for macOS

# Security Information

This document covers security-related information for HotSeatAI, including platform-specific security settings, data privacy, backup recommendations, and import/export handling.

## Table of Contents

- [Platform Security Settings](#platform-security-settings)
- [App Permissions](#app-permissions)
- [Data Privacy](#data-privacy)
- [Data Backup & Recovery](#data-backup--recovery)
- [Import & Export Security](#import--export-security)
- [Network Security](#network-security)
- [Verifying the Application](#verifying-the-application)
- [Third-Party Dependencies](#third-party-dependencies)
- [Reporting Security Issues](#reporting-security-issues)

## Platform Security Settings

### macOS - Gatekeeper

> **Important for macOS Users**: Because HotSeatAI is not code-signed or notarized by Apple, you will encounter security warnings when opening the app. This is normal for independently distributed software and does not indicate the app is harmful.

When you first open HotSeatAI on macOS, you may encounter one of these warnings:

1. **"Cannot be opened because the developer cannot be verified"** - Standard Gatekeeper warning
2. **"HotSeatAI is damaged and can't be opened"** - Occurs when downloading from the internet (GitHub Releases)

#### "Damaged and Can't Be Opened" Error (Downloaded Apps)

If you downloaded HotSeatAI from GitHub Releases and see the **"damaged and can't be opened"** error, this is because macOS applies a quarantine flag to files downloaded from the internet. Since the app is not code-signed, Gatekeeper blocks it entirely.

**Fix: Remove the quarantine attribute**

Open Terminal and run:

```bash
# If the app is in your Applications folder:
xattr -cr /Applications/HotSeatAI.app

# Or if you're running it from the mounted DMG or another location:
xattr -cr /path/to/HotSeatAI.app
```

After running this command, the app will open normally.

> **Why this happens**: When you download a file from the internet, macOS adds a `com.apple.quarantine` extended attribute. Combined with no code signature, Gatekeeper reports the app as "damaged" rather than just "unverified."

#### "Developer Cannot Be Verified" Warning

If you see the standard verification warning instead of the "damaged" error:

**Method 1: Right-Click to Open (Recommended)**

1. Find HotSeatAI in your Applications folder
2. **Right-click** (or Control-click) on the app icon
3. Select **"Open"** from the context menu
4. Click **"Open"** in the dialog that appears

This only needs to be done once. Future launches will work normally.

**Method 2: System Settings**

1. Try to open the app normally (it will be blocked)
2. Open **System Settings** (or System Preferences on older macOS)
3. Go to **Privacy & Security**
4. Scroll down to the Security section
5. You'll see a message about HotSeatAI being blocked
6. Click **"Open Anyway"**
7. Enter your password if prompted

#### Why This Happens

macOS Gatekeeper protects your Mac by only allowing apps from identified developers or the App Store by default. Since HotSeatAI is distributed independently:

- The app is not code-signed with an Apple Developer certificate
- The app has not gone through Apple's notarization process
- Gatekeeper treats it as an unidentified (or "damaged") app

**The app is safe to use.** You can verify this by:

- Checking our [source code on GitHub](https://github.com/fullstackgrower/fsg-hotseat-ai)
- Building from source yourself (see [INSTALL.md](./INSTALL.md))
- Verifying checksums from the release page
- Scanning the app with antivirus software

### Windows - SmartScreen

On Windows, you may see a "Windows protected your PC" SmartScreen warning when first running HotSeatAI.

#### Bypassing SmartScreen

1. When the SmartScreen dialog appears, click **"More info"**
2. Click **"Run anyway"**

#### Why This Happens

Windows SmartScreen protects against unknown software. Since HotSeatAI is:

- Not signed with an Extended Validation (EV) code signing certificate
- Relatively new and not widely distributed

SmartScreen will flag it as potentially unsafe.

**The app is safe to use.** You can verify this by:

- Checking our source code on GitHub
- Building from source yourself
- Scanning with Windows Defender or other antivirus

### Linux

Linux typically doesn't have the same app verification systems. However:

#### AppImage Permissions

```bash
# Make the AppImage executable
chmod +x Hotseat-AI-*.AppImage

# Run the app
./Hotseat-AI-*.AppImage
```

#### DEB Package

```bash
# Install the package
sudo dpkg -i hotseat-ai_*.deb

# Fix any dependency issues
sudo apt-get install -f
```

## App Permissions

HotSeatAI requests the following system permissions:

### Required Permissions

| Permission | Purpose | When Requested |
|------------|---------|----------------|
| **Microphone** | Voice input during practice sessions | First session start |
| **File System** | Store sessions, models, and settings | App installation |

### Optional Permissions

| Permission | Purpose | When Requested |
|------------|---------|----------------|
| **Camera** | Body language and eye contact analysis | When enabling video in session settings |

### Revoking Permissions

**macOS:**

1. Open System Preferences > Privacy & Security
2. Select Microphone or Camera
3. Find HotSeatAI and toggle off

**Windows:**

1. Open Settings > Privacy
2. Select Microphone or Camera
3. Find HotSeatAI and toggle off

**Linux:**

- Permissions are typically granted per-session
- Use your desktop environment's privacy settings

## Data Privacy

### What Data is Stored

| Data Type | Location | Purpose |
|-----------|----------|---------|
| User profiles | Local database | Store name, role, preferences |
| Session recordings | Local audio files | Transcription and playback |
| Session transcripts | Local database | Analysis and history |
| AI models | Local files | Inference (speech, evaluation) |
| Video snapshots | Local images | Body language analysis |

### Where Data is Stored

Default locations:

- **macOS**: `~/Library/Application Support/hotseat-ai/`
- **Windows**: `%APPDATA%\hotseat-ai\`
- **Linux**: `~/.config/hotseat-ai/`

You can change this location in Settings > Storage.

### Data Not Collected

HotSeatAI does **NOT**:

- Send any data to external servers
- Include telemetry or analytics
- Require an internet connection after initial model download
- Share your data with third parties

### Deleting Your Data

**Delete specific sessions:**

1. Go to History
2. Select sessions to delete
3. Click Delete

**Delete all data:**

1. Uninstall the application
2. Delete the data folder manually:
   - macOS: `rm -rf ~/Library/Application\ Support/hotseat-ai/`
   - Windows: Delete `%APPDATA%\hotseat-ai\`
   - Linux: `rm -rf ~/.config/hotseat-ai/`

## Data Backup & Recovery

Your interview data is valuable - it contains your practice history, progress, and performance insights. We strongly recommend maintaining regular backups.

### Backup Recommendations

**What to Back Up:**

The HotSeatAI data folder contains all your personal data:

| Platform | Data Location |
|----------|---------------|
| macOS | `~/Library/Application Support/hotseat-ai/` |
| Windows | `%APPDATA%\hotseat-ai\` |
| Linux | `~/.config/hotseat-ai/` |

**Folder Contents:**

```
hotseat-ai/
├── hotseat.db          # SQLite database (profiles, sessions, reports)
├── sessions/           # Audio recordings and transcripts
│   └── {session-id}/   # Individual session files
├── models/             # Downloaded AI models (can be re-downloaded)
├── exports/            # User-exported files
└── config.json         # Application settings
```

**Backup Strategy:**

1. **Cloud Sync (Recommended)**

   Sync the entire `hotseat-ai` folder to a cloud service:
   - iCloud Drive (macOS)
   - OneDrive / Google Drive / Dropbox (all platforms)

   **Important:** Exclude the `models/` subfolder from sync to save bandwidth (models can be re-downloaded).

2. **Manual Backup**

   Periodically copy the data folder to an external drive:

   ```bash
   # macOS/Linux
   cp -r ~/Library/Application\ Support/hotseat-ai ~/Backup/hotseat-ai-$(date +%Y%m%d)

   # Windows (PowerShell)
   Copy-Item -Recurse "$env:APPDATA\hotseat-ai" "D:\Backup\hotseat-ai-$(Get-Date -Format yyyyMMdd)"
   ```

3. **Use Built-in Export**

   Export your profile data periodically:
   - Go to **Settings** → **Export Profile**
   - Downloads a ZIP containing all your data
   - Store securely in cloud or external drive

### Recovery

**From Cloud Backup:**

1. Ensure HotSeatAI is not running
2. Replace the data folder with your backup
3. Launch the app - your data will be restored

**From Export ZIP:**

1. Go to **Settings** → **Import Profile**
2. Select your exported ZIP file
3. Data will be merged with existing profile

### Sensitive Data Warning

Your HotSeatAI data may contain:

- Voice recordings of your interview responses
- Video snapshots (if body language analysis was enabled)
- Resume text and parsed data
- Performance reports with personal feedback

**Treat this data as sensitive.** Use encrypted storage for backups when possible.

---

## Import & Export Security

HotSeatAI allows you to export and import your profile data. Here's what you need to know about handling this data securely.

### Export Feature

**What Gets Exported:**

| Data Type | Included | Notes |
|-----------|----------|-------|
| Profile info | Yes | Name, target role, preferences |
| Session history | Yes | All completed sessions |
| Performance reports | Yes | Scores and feedback |
| Transcripts | Yes | Q&A pairs from sessions |
| Audio recordings | Optional | Enable "Include Audio" |
| Video snapshots | Optional | Enable "Include Snapshots" |
| Resume data | Yes | Parsed resume information |
| AI models | No | Can be re-downloaded |

**Export File Security:**

- Exports are ZIP files with no encryption by default
- Files contain personal data including voice recordings
- **Do not share export files publicly**
- Store exports in encrypted locations (encrypted disk, secure cloud)

**Recommended Practices:**

1. Enable password protection on the ZIP (using external tools) for long-term storage
2. Delete local export files after uploading to secure storage
3. Use secure transfer methods (encrypted email, secure share links) if sharing

### Import Feature

**Before Importing:**

1. **Verify Source**: Only import files you created or from trusted sources
2. **Check Contents**: Unzip and review before importing if uncertain
3. **Backup First**: Export your current data before importing to prevent data loss

**Import Behavior:**

- Profiles are merged (not replaced)
- Duplicate sessions are skipped
- Existing data is preserved

### Data Portability

Your data belongs to you. HotSeatAI supports full data portability:

- **Export anytime**: No restrictions on exporting your data
- **Standard formats**: SQLite database, JSON configs, standard media files
- **No vendor lock-in**: Data can be read by standard tools

---

## Network Security

### Outbound Connections

HotSeatAI only makes network requests for:

| Purpose | Destination | When |
|---------|-------------|------|
| Model downloads | huggingface.co, github.com | Initial setup, model updates |

After initial setup, the app works completely offline.

### Firewall Configuration

If you have a firewall:

- **Allow outbound HTTPS (port 443)** for initial model downloads
- After models are downloaded, you can block all traffic

## Verifying the Application

### Checking File Integrity

We provide SHA256 checksums for all releases. To verify:

**macOS/Linux:**

```bash
# Download the checksum file
curl -LO https://github.com/fullstackgrower/fsg-hotseat-ai/releases/download/vX.X.X/checksums.txt

# Verify the download
shasum -a 256 -c checksums.txt
```

**Windows (PowerShell):**

```powershell
# Get the hash of your downloaded file
Get-FileHash .\hotseat-ai-setup.msi

# Compare with the published checksum
```

### Building from Source

For maximum security, build the app yourself:

```bash
# Clone the repository
git clone https://github.com/fullstackgrower/fsg-hotseat-ai.git
cd fsg-hotseat-ai

# Review the code
# ... examine source files ...

# Build
./scripts/package.sh --release
```

## Reporting Security Issues

If you discover a security vulnerability:

1. **Do NOT** create a public GitHub issue
2. Use **GitHub's Private Vulnerability Reporting**:
   - Go to the [Security tab](../../security) of this repository
   - Click "Report a vulnerability"
   - Fill out the form with details
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Any suggested fixes

We take security seriously and will respond within 48 hours.

For our full security policy, see [SECURITY.md](../SECURITY.md) in the repository root.

## Third-Party Dependencies

HotSeatAI uses these major dependencies:

| Component | Purpose | Security Notes |
|-----------|---------|----------------|
| Tauri | Desktop framework | Rust-based, memory-safe |
| FastAPI | Backend API | Python, widely audited |
| SQLite | Database | Embedded, no network |
| Whisper.cpp | Speech-to-text | Local inference only |
| llama.cpp | LLM inference | Local inference only |
| MediaPipe | Vision analysis | Local processing only |

All AI processing happens locally using these libraries.

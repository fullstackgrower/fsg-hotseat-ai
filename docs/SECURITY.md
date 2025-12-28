# Security Information

This document covers security-related information for Hotseat AI, including platform-specific security settings and data privacy.

## Platform Security Settings

### macOS - Gatekeeper

When you first open Hotseat AI on macOS, you may see a warning that the app "cannot be opened because the developer cannot be verified." This is because we distribute the app independently, not through the Mac App Store.

#### Opening the App for the First Time

**Method 1: Right-Click to Open (Recommended)**

1. Find Hotseat AI in your Applications folder
2. **Right-click** (or Control-click) on the app icon
3. Select **"Open"** from the context menu
4. Click **"Open"** in the dialog that appears

This only needs to be done once. Future launches will work normally.

**Method 2: System Preferences**

1. Try to open the app normally (it will be blocked)
2. Open **System Preferences** (or System Settings on macOS Ventura+)
3. Go to **Privacy & Security**
4. Scroll down to the Security section
5. You'll see a message about Hotseat AI being blocked
6. Click **"Open Anyway"**
7. Enter your password if prompted

#### Why This Happens

macOS Gatekeeper protects your Mac by only allowing apps from identified developers or the App Store by default. Since Hotseat AI is distributed independently:

- We haven't paid Apple's $99/year developer fee for code signing
- The app hasn't gone through Apple's notarization process
- Gatekeeper treats it as an unidentified app

**The app is safe to use.** You can verify this by:
- Checking our source code on GitHub
- Building from source yourself
- Scanning the app with antivirus software

### Windows - SmartScreen

On Windows, you may see a "Windows protected your PC" SmartScreen warning when first running Hotseat AI.

#### Bypassing SmartScreen

1. When the SmartScreen dialog appears, click **"More info"**
2. Click **"Run anyway"**

#### Why This Happens

Windows SmartScreen protects against unknown software. Since Hotseat AI is:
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

Hotseat AI requests the following system permissions:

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
3. Find Hotseat AI and toggle off

**Windows:**
1. Open Settings > Privacy
2. Select Microphone or Camera
3. Find Hotseat AI and toggle off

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

Hotseat AI does **NOT**:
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

## Network Security

### Outbound Connections

Hotseat AI only makes network requests for:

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
curl -LO https://github.com/your-org/hotseat-ai/releases/download/vX.X.X/checksums.txt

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
git clone https://github.com/your-org/hotseat-ai.git
cd hotseat-ai

# Review the code
# ... examine source files ...

# Build
./scripts/package.sh --release
```

## Reporting Security Issues

If you discover a security vulnerability:

1. **Do NOT** create a public GitHub issue
2. Email security concerns to [security contact]
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Any suggested fixes

We take security seriously and will respond promptly.

## Third-Party Dependencies

Hotseat AI uses these major dependencies:

| Component | Purpose | Security Notes |
|-----------|---------|----------------|
| Tauri | Desktop framework | Rust-based, memory-safe |
| FastAPI | Backend API | Python, widely audited |
| SQLite | Database | Embedded, no network |
| Whisper.cpp | Speech-to-text | Local inference only |
| llama.cpp | LLM inference | Local inference only |
| MediaPipe | Vision analysis | Local processing only |

All AI processing happens locally using these libraries.

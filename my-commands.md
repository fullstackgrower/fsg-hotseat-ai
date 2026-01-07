## Serial connectivity to IOT devices:

  # Find and kill screen sessions
  screen -ls
  screen -X -S <session_id> quit

  # Or kill all screen sessions
  pkill screen

  # Or find what's using the port
  lsof /dev/tty.usbserial-1110


# Monitor serial output (adjust port as needed)
  screen /dev/cu.usbserial-1110 115200







  ⏺ This is a macOS Gatekeeper issue. Since the app isn't code-signed with an Apple Developer certificate, macOS quarantines it and shows this error.

  Quick fix to test locally:

  # Remove quarantine attribute from the app
  xattr -cr /Applications/Hotseat\ AI.app

  Or if you opened from the DMG without copying:
  xattr -cr /Volumes/Hotseat\ AI/Hotseat\ AI.app

  Alternative: Right-click the app → "Open" → Click "Open" in the dialog (bypasses Gatekeeper for that app).

  For proper distribution, you'll need to:
  1. Get an Apple Developer account ($99/year)
  2. Add code signing certificates to GitHub Secrets:
    - APPLE_CERTIFICATE - Base64-encoded .p12 certificate
    - APPLE_CERTIFICATE_PASSWORD
    - APPLE_SIGNING_IDENTITY - e.g., "Developer ID Application: Your Name (TEAMID)"
    - APPLE_ID, APPLE_PASSWORD, APPLE_TEAM_ID - for notarization

  The release workflow already has placeholders for these secrets - once configured, builds will be signed and notarized automatically.

# Safety and security

A fair question, since this is a free app from someone you don't know yet. You don't have to take my word for any of this. Found a security problem? See [SECURITY.md](../SECURITY.md).

## What the app does and doesn't do

- It's free and open source (MIT license). Every line of it is in this repository.
- It never asks for your YouTube or Google password and never uses cookies or browser data.
- It connects only to:
  - YouTube, logged out,
  - Google's Gemini service, with your own key,
  - GitHub, once a day, to read the newest version number (Settings → App to turn off),
  - Hugging Face, only if you use **Transcribe a recording**, once per speech model (it asks first).

  Recordings are transcribed on your PC and never uploaded. No telemetry, no ads, no account with me.
- No installer and no admin rights. It doesn't add itself to Windows startup, change the registry, or keep running after you close it. Its only files are the app folder and `%APPDATA%\StreamTimestamper`.
- Your Gemini key is encrypted with your Windows login (Windows DPAPI). Copying the settings file to another PC doesn't expose it, and it's removed from logs and error messages.
- It never updates itself. It only tells you when a new version is out.

## Why Windows or your antivirus may warn you

The app isn't code-signed (certificates cost money every year) and it's packaged with PyInstaller, which is common for Python apps. New unsigned apps like that get "not commonly downloaded" and "Windows protected your PC" warnings, and a few lesser-known engines on VirusTotal sometimes flag them with generic labels like "Malware", "Unsafe" or "BehavesLike". Those are guesses from how a file looks, not a match for a known virus. Microsoft Defender and the big engines (Kaspersky, ESET, Bitdefender, Sophos, CrowdStrike and others) report nothing on the releases.

Only download from this repository's Releases page, and never turn off your antivirus for any app. Unsure? Email me (address in the [README](../README.md#getting-help)) and I'll help.

## How the download is made

- The zip is built by GitHub's servers from the public code, not on my computer, and only after the automated tests, a security check of the libraries and a test launch of the built app all pass.
- GitHub records that it built the file from this code (a "build attestation").
- Each release lists SHA-256 checksums for the zip and for `StreamTimestamper.exe`, and `build-versions.txt` with the exact library versions inside.
- YouTube changes things every few weeks and yt-dlp (the part that talks to YouTube) follows within days. Once a day GitHub checks for a newer yt-dlp, and when one has been out for at least a day it builds and publishes a new version, with all the same checks.

## Check it yourself (pick any)

1. **Checksum:** in PowerShell, run `Get-FileHash .\StreamTimestamper-vX.Y.Z-windows.zip` and compare it with the `.sha256` file on the release page. They must match.
2. **VirusTotal without uploading:** paste the exe's checksum from the `-exe.sha256` file into the search box on virustotal.com.
3. **Build attestation:** `gh attestation verify <the zip> -R ardiberen/YT-Stream-Timestamper` (needs the free GitHub CLI).
4. **Version info:** right-click `StreamTimestamper.exe` → Properties → Details.
5. **Network:** open Windows Resource Monitor → Network while it runs to see everything it connects to.
6. **Read or build the code:** `core.py` is the engine and has no window code. See [DEVELOPERS.md](DEVELOPERS.md) to build it yourself.

## Technical details

**YouTube account safety**

- yt-dlp always runs with `--ignore-config --no-cookies --no-cookies-from-browser`, so a yt-dlp config file on the PC can't add a login.
- Pauses 20–40 s between videos, at most 20 videos per run, stops at once on YouTube's "not a bot" check or a 429 error (no retries), and warns before contacting YouTube again for 6 hours.
- Never requests machine-translated captions, a known 429 trigger. **Caption files only** mode never contacts YouTube.

**What's locked down**

- yt-dlp may only use its YouTube extractors, and pasted links are rebuilt from the video, playlist or channel ID, so a crafted link can't point it at another site.
- Caption downloads must be `https` on a YouTube/Google address (including after redirects) and are capped at 25 MB, like caption files you add.
- No code is downloaded at runtime. yt-dlp's challenge solver ships inside the app, and Deno runs it with no file, network or system permissions.
- Certificate checks are always on, using Windows' trusted certificates plus Mozilla's list. If a network intercepts the connection (some work, school or guest Wi-Fi does), the app stops and says so instead of sending anything.
- Stream captions are treated as untrusted text: Gemini is told to ignore any instructions inside them and never to add links.
- Result file names are cleaned (no folders, no `..`, no Windows device names like `CON`).

**Free Gemini keys and privacy:** under Google's terms, content sent with a free (unpaid) key may be used to improve Google's products and read by human reviewers. Don't use a free key on private, unlisted or members-only streams. Paid keys are treated differently; check Google's Gemini API terms.

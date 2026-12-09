# Code signing policy

**Status:** applied for. Until the application is approved, releases are not signed yet. This page says so until then.

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## What gets signed

- Only `StreamTimestamper.exe` from the Windows release zip on this repository's
  [Releases](https://github.com/ardiberen/YT-Stream-Timestamper/releases) page.
- Only builds made by GitHub Actions ([release.yml](../.github/workflows/release.yml)) from this public repository's
  source code, for a published release. Test builds and builds made on anyone's own PC are never signed.
- The other files in the app folder are the open-source parts the app is built from (Python, yt-dlp, Deno and
  their libraries). They are shipped as their projects release them.
- Windows shows **SignPath Foundation** as the publisher of signed releases.

## Team roles

- **Committers and reviewers:** [ardiberen](https://github.com/ardiberen)
- **Approvers:** [ardiberen](https://github.com/ardiberen)

Every signing request is approved by hand by an approver. Changes from other people are reviewed by a committer
before they're merged. Everyone with these roles uses two-factor login on GitHub and SignPath.

## Privacy policy

This program will not transfer any information to other networked systems unless specifically requested by the
user or the person installing or operating it.

What the app connects to, and when:

- **YouTube:** logged out, to read captions or download audio for the stream links the user pastes.
- **Google's Gemini API:** with the user's own API key, to find the timestamps. Only when the user chooses Gemini.
  With "AI chat (copy and paste)" nothing is sent to Gemini.
- **Hugging Face:** downloads a Whisper speech model once, after asking, when the user first transcribes a recording.
  Recordings are transcribed on the user's PC and never uploaded.
- **GitHub (api.github.com):** once a day, reads the newest version number to show an update notice. The user can
  turn this off in Settings → App. Nothing is downloaded or installed.
- **The AI chat site** (claude.ai by default) is opened in the user's own browser only when they click
  **Open AI chat**. The app doesn't send anything to it itself.

There is no telemetry, no ads and no account. [docs/SAFETY.md](SAFETY.md) has the details.

## Reporting a problem

See [SECURITY.md](../SECURITY.md).

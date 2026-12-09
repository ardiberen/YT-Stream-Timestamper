# Stream Timestamper

Makes timestamp lists for long YouTube streams, like call-in and debate shows. Paste a stream link and the app reads what was said, uses Google's Gemini AI to find the parts you care about (each caller, guest or topic), and gives you a list ready to paste into a YouTube comment or description:

```
Timestamps:

00:12:30 – Mike – Christian – Length: ~22 minutes – Fine-tuning argument

01:05:10 – Sarah – Muslim – Length: ~17 minutes – Prophecy and the Quran
```

Free, for Windows. An independent project, not affiliated with YouTube or Google.

## Download and install

You don't need a GitHub account for any of this.

1. **Download:** open the [latest release](https://github.com/ardiberen/YT-Stream-Timestamper/releases/latest), scroll down to **Assets**, and click `StreamTimestamper-v…-windows.zip`. The other files there are only for checking the download.
2. **Unzip:** right-click the zip → **Extract All…** → **Extract**. Keep the folder somewhere easy to find, like Documents.
3. **Open:** in that folder, double-click `StreamTimestamper.exe`.

Because the app is new and free, it isn't "code-signed" (that costs money each year), so Windows may warn you:

- Browser says the file "isn't commonly downloaded": choose **Keep** (or **Keep anyway**).
- Blue "Windows protected your PC" box: click **More info** → **Run anyway**.

Only do this for the file from the link above, and never turn off your antivirus. [Why the warnings happen, and how to check the file](docs/SAFETY.md). Free code signing through SignPath Foundation has been applied for: see the [code signing policy](docs/CODE-SIGNING.md).

## First-time setup

A setup guide opens the first time and takes about 5 minutes:

1. **Get a free Gemini API key** (the password that lets the app use Google's AI). The guide opens Google AI Studio for you: sign in with any Google account, click **Create API key**, copy it and paste it into the app. No credit card needed. A paid key works too and gets more requests.
2. **Pick a folder** for your timestamp lists.
3. **Tell it what to look for**, with a short guide and ready-made examples.

## How to use it

1. **Prompt** page: pick a preset (for example "Debate call-in show"), adjust what it should find, and click **Save as my preset**.
2. **Run** page: paste one or more stream links, or a whole channel, and press **Start**.
3. **Results** page: copy the list and paste it on YouTube. Skim it first: the AI can sometimes miss a segment or be a little off.

Stream just ended, or still live, and has no captions yet? Click **Transcribe a recording…** to make them on your PC instead of waiting. Gemini busy? Switch **Timestamps with** in the sidebar to **AI chat** and paste the app's text into any AI chat (Claude, ChatGPT…) instead. The [user guide](docs/USER-GUIDE.md) explains every feature and setting.

## Updating

When the app says a new version is out, download the new zip the same way, delete the old app folder and unzip the new one. Your settings, presets and results are kept. New versions come out automatically when YouTube changes something that would stop the app from working.

## Getting help

- Email: streamtimestamper.help@protonmail.com
- Or open an issue on the **Issues** tab above (needs a free GitHub account).

Please include the version number (bottom of the app's left sidebar), what you were doing, and the log: on the Run page click **Open log folder** and attach the newest `run-...txt` file. Never send your API key. Nobody needs it to help you, and I'll never ask for it.

## Is it safe?

- It's free and open source: all of its code is on this page.
- It never asks for your YouTube or Google password and never touches cookies or browser data. It reads YouTube the way a logged-out visitor would.
- Your Gemini key stays on your PC, encrypted.
- No installer, no admin rights, no ads, no tracking.
- Every download is built by GitHub's servers from the public code, after automated tests pass.
- With a free Gemini key, Google may use what's sent to improve its products, so don't use a free key on private or members-only streams.

Full details, and how to check the download yourself: [Safety and security](docs/SAFETY.md). For developers: [building and testing](docs/DEVELOPERS.md).

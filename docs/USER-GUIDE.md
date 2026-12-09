# User guide

Everything the app can do, page by page. New here? Start with the [README](../README.md).

- [The pages](#the-pages)
- [Transcribe a recording](#transcribe-a-recording)
- [Extra calls and host segments](#extra-calls-and-host-segments)
- [AI models and free limits](#ai-models-and-free-limits)
- [When Gemini is busy](#when-gemini-is-busy)
- [Other AI settings](#other-ai-settings)
- [Keeping your YouTube account safe](#keeping-your-youtube-account-safe)
- [Where your files are](#where-your-files-are)

## The pages

- **Prompt:** what the AI looks for and how each line looks. Pick a preset, describe what to find and what to skip, set a minimum length, and choose which columns each line has (name, a detail like "Stance", length, one-line summary). **Save as my preset** keeps it; tick **Start with this preset** to load it every time.
- **Run:** paste stream, playlist or channel links, or add caption files, then press **Start**. The two boxes next to Stop turn on [Extra calls and Host segments](#extra-calls-and-host-segments).
- **Results:** read and copy each list. Click any time to open the stream at that moment, or **Save clip list (.csv)** for a spreadsheet with links.
- **Queue:** streams that were still live or had no captions yet wait here and run on their own once YouTube has captions (checked about once an hour while the app is open). Add a channel or playlist to the **Backlog** to work through its old streams a few a day, so free limits last.
- **Settings:** your key, models, YouTube safety limits, and everything below. The AI model and backup model can also be changed right in the left sidebar.

## Transcribe a recording

YouTube can take hours to make captions after a long stream. Click **Transcribe a recording…** on the Run page:

- With links in the box, it can transcribe **those links**: it downloads just each stream's audio (logged out, smallest version), transcribes it on your PC, then finds the timestamps. The audio is deleted afterwards.
- Or choose **a recording you already have** (an OBS file or any video/audio file).
- Untick **Also find the timestamps** to make transcripts only. That needs no Gemini key; press Start on them later.

Good to know:

- Choose the speech model in the Transcribe window: **base** is faster, **small** is more accurate with names. On a modest 4-core PC, base does a 7-hour stream in about 20 minutes; small takes about twice as long.
- It saves as it goes (10 minutes at a time), so if you press Stop or close the app it continues where it stopped next time.
- Transcripts are kept as `.srt` files in the `Transcripts` folder inside your output folder. Running the same link again reuses them.
- Right after a stream ends, YouTube sometimes gives out only part of the recording. The app notices when the audio is clearly too short and puts the stream on the waiting list instead.
- Made a transcript with another Whisper tool? Add its `.srt`, `.vtt`, `.json` or `.tsv` file with **Add caption files…**.
- The first time, it downloads the free Whisper speech model (base about 140 MB, small about 460 MB). It asks first.

## Extra calls and host segments

Two boxes next to Stop on the Run page. Each one is a separate Flash-Lite search after the main one, so your main list is never changed by them. If one can't be done right now (say Flash-Lite is busy), the stream isn't saved without it: the main list is kept and the stream waits and is finished later, without asking your main model again. After waiting twice it's saved without that step, and the log says so. The same goes for Short summaries. Both need the normal Prompt form (not a hand-edited prompt). To save tokens, they skip the middle of every call that's already in the list (nothing new can be there), and if one Flash-Lite model is near its per-minute limit they use the other one.

- **Extra calls:** some hosts drop callers who aren't what you're looking for (say, friendly callers on a debate show) quickly, so one they keep on for a long time is usually worth listing. This finds every conversation of at least 8 minutes that isn't in the list yet and puts it in, in time order, labelled "Non-debate":
  `06:12:00 – Fenrirson – Non-debate – Length: ~25 minutes – ...`
  The length and label are in Settings → AI requests. Costs 2 Flash-Lite requests per 2 hours of stream.
- **Host segments:** what the hosts do on their own for at least 4 minutes: monologues, announcements, news reactions, updates and the end-of-show wrap-up (not tech problems, chat reading, ads, banter, or talk about the caller who just left). The AI names the type:
  `01:02:00 – Jon – Announcement – Length: ~4 minutes – ...`
  Results announced on the show get their own lines: `⭐ Best callers: ...`, `💀 Worst callers: ...` and `🏆 BINGO WINNER: ... 🏆 – 2nd place: ... – 3rd place: ...`. Costs 1 Flash-Lite request per 90 minutes. Names come from speech, so check viewer handles before posting.

## AI models and free limits

- **Gemini 4 Hydrogen** is the default: the most accurate free model in testing. **Gemini 3.5 Flash-Lite** is the backup.
- Free keys get a number of requests **per model, per day**: about 20 for Hydrogen and the Flash models, about 500 for the Flash-Lite models. Limits reset at midnight Pacific time. One stream normally uses one request. [Google AI Studio](https://aistudio.google.com) shows your key's real limits.
- Free keys also limit how much text a model can be sent **per minute** (about 250,000 tokens; one 10-hour stream is over half of that). The app keeps count and waits before going over, and if Google still says the minute's limit is used up, it waits a minute and asks again. That isn't counted as a try. In Google AI Studio this is the **TPM** column; **RPD** is requests per day.
- The Run page and Settings show how many requests the app used today per model, and which ones ran out.
- The Backlog uses Flash-Lite by default because of its larger free limit.

## When Gemini is busy

Google often answers "busy" on free keys, and every try counts against your limit, even a "busy" one. So the app:

1. Tries the model you picked twice, the second time a minute (plus a few random seconds) later.
2. Then switches to your backup model, and if that's busy too, to the next free model (another Flash-Lite first, never a paid-only one). Up to 2 other models get one try each.
3. If they're all busy, the stream goes on the Queue page's waiting list and is tried again in about 15 minutes (Backlog streams just stay in the backlog).

The log says which model it switched to and why. To change this, go to Settings → AI requests → **When a model is busy or out**: switch to the backup (default), **Ask me each time**, **Wait and try later**, or **Cancel**. Automatic Queue runs never ask: with "ask", they wait.

## Other AI settings

All in Settings → AI requests:

- **Short summaries:** one small Flash-Lite request rewrites each one-line summary as just its topics ("Contingency arguments for God", not "Sephu calls in to debate the hosts about…"). Only the summaries are sent; times and names never change.
- **Flash-Lite helper:** Flash-Lite is less accurate on its own, so with a Flash-Lite model the app asks for the segments as data, has the model check its list once, and works out lengths and merges split calls itself. Long streams are read in 90-minute parts. Uses 2 requests per part.
- **Merge captions:** captions are combined into ~15-second lines before sending, which makes each request about a third smaller. Longer blocks save more, but times can be up to that many seconds early.

## Keeping your YouTube account safe

The app never signs in to YouTube and never uses cookies or browser data; it reads captions like a logged-out visitor. It also (Settings → YouTube safety):

- waits 20–40 seconds between videos and does at most 20 per run,
- stops at once if YouTube shows its "not a bot" check or a "Too Many Requests" error, and warns you before trying YouTube again for 6 hours,
- never asks for YouTube's machine-translated captions (a known trigger for blocks).

**Caption files only** mode never contacts YouTube at all. If you have YouTube Studio access to the channel, download captions there: Languages (left menu) → pick the stream → make sure a language is set (pencil next to "Video language") → ⋮ next to Automatic subtitles → Download (.vtt, .srt or .sbv). Then use **Add caption files…** on the Run page.

## Where your files are

- **Timestamp lists and transcripts:** the output folder you chose (Settings).
- **Settings and presets:** `%APPDATA%\StreamTimestamper\settings.json`. Replacing the app folder with a new version keeps them.
- **Logs of the last 10 runs:** `%APPDATA%\StreamTimestamper\logs` (Run page → **Open log folder**). Your API key is removed from them.

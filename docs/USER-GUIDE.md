# User guide

Everything the app can do, page by page. New here? Start with the [README](../README.md).

- [The pages](#the-pages)
- [Transcribe a recording](#transcribe-a-recording)
- [Live streams](#live-streams)
- [AI chat instead of Gemini (free, copy and paste)](#ai-chat-instead-of-gemini-free-copy-and-paste)
- [Extra calls and host segments](#extra-calls-and-host-segments)
- [AI models and free limits](#ai-models-and-free-limits)
- [When Gemini is busy](#when-gemini-is-busy)
- [Other AI settings](#other-ai-settings)
- [Keeping your YouTube account safe](#keeping-your-youtube-account-safe)
- [Where your files are](#where-your-files-are)

## The pages

- **Prompt:** what the AI looks for and how each line looks. Pick a preset, describe what to find and what to skip, set a minimum length, and choose which columns each line has (name, a detail like "Stance", length, one-line summary). **Add a short summary of the intro** (on unless you untick it) makes the 00:00 line say what the hosts talk about before the first entry (`00:00 – Intro – New topics, break-time topic voting, bingo and caller rating`); chapters still work, though a long name is cut off on the video's progress bar. **Save as my preset** keeps it; tick **Start with this preset** to load it every time.
- **Run:** paste stream, playlist or channel links, or add caption files, then press **Start**. The two boxes next to Stop turn on [Extra calls and Host segments](#extra-calls-and-host-segments).
- **Results:** read and copy each list. Click any time to open the stream at that moment, or **Save clip list (.csv)** for a spreadsheet with links.
- **Queue:** streams that were still live or had no captions yet wait here and run on their own once YouTube has captions (checked about once an hour while the app is open). Don't want to wait? Each one has **Transcribe now** (transcribes its audio on your PC, and follows it if it's still live) and **Use a transcript file…** (a transcript or caption file you already have). Either way it then gets timestamps or the AI chat text, whichever is chosen, and leaves the list. Add a channel or playlist to the **Backlog** to work through its old streams a few a day, so free limits last.
- **Settings:** your key, models, YouTube safety limits, and everything below. The left sidebar has quick switches for the most-changed ones: **Timestamps with** Gemini or [AI chat](#ai-chat-instead-of-gemini-free-copy-and-paste), and the AI model and backup model (greyed out with AI chat, which doesn't use them).

## Transcribe a recording

YouTube can take hours to make captions after a long stream. Click **Transcribe a recording…** on the Run page:

- With links in the box, it can transcribe **those links**: it downloads just each stream's audio (logged out, smallest version), transcribes it on your PC, then finds the timestamps. The audio is deleted afterwards.
- Or choose **a recording you already have** (an OBS file or any video/audio file).
- **Then:** what happens once the transcript is done: **Find the timestamps with Gemini**, **Make the text for the AI chat** (see [AI chat](#ai-chat-instead-of-gemini-free-copy-and-paste)), or **Nothing (transcript only)**, which needs no Gemini key; press Start on it later. It starts on your current choice and is remembered; the first two are the same switch as the sidebar's **Timestamps with**.

Good to know:

- Choose the speech model in the Transcribe window: **base** is faster, **small** is more accurate with names. On a modest 4-core PC, base does a 7-hour stream in about 20 minutes; small takes about twice as long.
- It saves as it goes (10 minutes at a time), so if you press Stop or close the app it continues where it stopped next time.
- Transcripts are kept as `.srt` files in the `Transcripts` folder inside your output folder. Running the same link again reuses them.
- Right after a stream ends, YouTube sometimes gives out only part of the recording. The app notices when the audio is clearly too short and puts the stream on the waiting list instead.
- Made a transcript with another Whisper tool? Add its `.srt`, `.vtt`, `.json` or `.tsv` file with **Add caption files…**.
- The first time, it downloads the free Whisper speech model (base about 140 MB, small about 460 MB). It asks first.

## Live streams

Paste a stream that's **still live** and use **Transcribe a recording…** → **Yes, transcribe the link** (or **Transcribe now** on the Queue page). The app records its audio from the very start (logged out), transcribes what was already streamed, then keeps up with it 10 minutes at a time. The moment the stream ends, the transcript is saved and the timestamps (or the AI chat text) are made right away, with no wait for YouTube's captions.

- Keep the app open until the stream ends. If you press Stop or close it, the next try starts from the beginning again (catching up takes a few minutes per few hours of stream).
- The log shows one line per hour of stream and one when it has caught up.
- It only works if the stream lets viewers rewind. If it doesn't, the stream goes on the waiting list as usual.
- Pressing **Start** (not Transcribe) on a live link still puts it on the waiting list for YouTube's captions.

## AI chat instead of Gemini (free, copy and paste)

If Gemini keeps saying "busy", let an AI chat you already use (Claude, ChatGPT, the Gemini website…) make the list instead. The app does everything else, then hands you one text to paste in. Switch it on with **Timestamps with: AI chat** in the left sidebar (or Settings → AI). No Gemini key is needed.

1. Run as usual: Start, Transcribe, or the Queue page's buttons. Instead of asking Gemini, the app saves each stream's transcript and your Prompt page settings as one text. Extra calls and host segments, when ticked, are added to the same text, so one answer has everything.
2. Open **Results**. Streams waiting for an answer are at the top. Click one, then **1. Copy for AI chat**.
3. Click **Open AI chat** (Settings → AI → **AI chat site** picks which site; Claude by default), start a new chat, paste and send.
4. When the answer is done, copy it (the chat's copy button under the answer), then click **2. Paste the answer** in the app. It's saved like any other result, with clickable times and the same checks.
   If the chat wrote notes after the list (unclear names, judgment calls), they're kept out of the timestamps: the app shows them after pasting and saves them next to the result as `<name>.notes.txt`.

Good to know: a long stream is a big message, so free chat plans may only take a few in a row, and some chats can't take the longest ones at all. If a chat says it's too long, raise Settings → AI requests → **Merge captions into** (e.g. to 30 seconds) and make the text again.

## Getting names spelled right

Names come from speech, so the AI often has to guess how a caller or viewer spells their handle. On the Prompt page, put the names that come up often in **Known names**, separated by commas, with a note in brackets about who each one is:

`Jon (host), Ardiberen (chatter, bingo player), Hospital Sushi (caller)`

The AI (Gemini, the Flash-Lite searches and the AI chat text) gets them as spellings to use when it hears a name that sounds like one. It isn't told to add anyone, and names that sound alike can still be different people (a caller named John isn't turned into the host Jon), so check names before posting. When the app transcribes audio itself (Transcribe a recording, live streams, Transcribe now), the speech-to-text step gets the same names, so they're spelled right in the transcript too. YouTube's own captions can't be changed this way.

## Extra calls and host segments

Two boxes next to Stop on the Run page. Each one is a separate Flash-Lite search after the main one, so your main list is never changed by them. If one can't be done right now (say Flash-Lite is busy), the stream isn't saved without it: the main list is kept and the stream waits and is finished later, without asking your main model again. After waiting twice it's saved without that step, and the log says so. The same goes for Short summaries. Both need the normal Prompt form (not a hand-edited prompt). To save tokens, they skip the middle of every call that's already in the list (nothing new can be there), and if one Flash-Lite model is near its per-minute limit they use the other one.

- **Extra calls:** some hosts drop callers who aren't what you're looking for (say, friendly callers on a debate show) quickly, so one they keep on for a long time is usually worth listing. This finds every conversation of at least 8 minutes that isn't in the list yet and puts it in, in time order, labelled "Non-debate":
  `06:12:00 – Fenrirson – Non-debate – Length: ~25 minutes – ...`
  The length and label are in Settings → AI requests. Costs 2 Flash-Lite requests per 2 hours of stream.
  By default they go in their own list at the end, under "Non-debate calls:" (your label), with a note under the title line saying so. YouTube makes no chapters from a list that goes back in time like that, but every time stays clickable. For chapters, untick **In their own list at the end** under Extra calls in Settings → AI requests, and they're put in among the other entries in time order.
- **Host segments:** what the hosts do on their own for at least 4 minutes: monologues, announcements, news reactions, updates and the end-of-show wrap-up (not tech problems, chat reading, ads, banter, or talk about the caller who just left). The AI names the type:
  `01:02:00 – Jon – Announcement – Length: ~4 minutes – ...`
  Results announced on the show get their own lines: `⭐ Best callers: ...`, `💀 Worst callers: ...` and `🏆 BINGO WINNER: ... 🏆 – 2nd place: ... – 3rd place: ...`. Costs 1 Flash-Lite request per 90 minutes. Names come from speech, so check viewer handles before posting. With the intro summary on (Prompt page), a host segment before the first caller is part of the intro: it isn't listed on its own, and its topics go into the 00:00 line if that has no summary yet.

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

# For developers

## Run from source

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Tests

```
python -m unittest discover -s tests -v
```

The logic tests need no extra packages. [tests/gui/README.md](../tests/gui/README.md) explains the headless GUI smoke test.

## Build the exe (on Windows)

```
winget install DenoLand.Deno
build.bat
```

Install Deno once; `build.bat` bundles `deno.exe` into the app. The output is `dist\StreamTimestamper\StreamTimestamper.exe`; zip that whole folder to share it. The `build\` folder is PyInstaller scratch space.

To change the icon, run `python assets\make_icon.py your-image.png`.

## Releases

- Releases are built by `.github/workflows/release.yml` on GitHub's servers: tests, `pip-audit`, PyInstaller build, a self-test of the built exe, checksums and a build attestation.
- Raise `APP_VERSION` in `version.py` for each version you hand out.
- New yt-dlp versions are released automatically by `.github/workflows/ytdlp-watch.yml`. It raises the last number of the version itself, or releases the version already on `main` if that one isn't released yet.
- For a version with changes made by hand, put its release notes in `.github/release-notes/v<version>.md`; the automatic release uses them.

## Files

| File | What it does |
|---|---|
| `app.py` | Main window: sidebar, Run, Prompt, Results, Queue and Settings pages |
| `wizard.py` | First-run setup wizard; caption-file how-to window |
| `ui_common.py` | Colors, fonts, card and button helpers, model notes, icon |
| `core.py` | Links (logged-out yt-dlp) or caption files → Gemini → file. No GUI |
| `prompt_builder.py` | Turns the Prompt page form into AI instructions; presets; result layout |
| `settings.py` | settings.json load/save; encrypts the API key |
| `usage.py` | Counts Gemini requests per model per day |
| `version.py` | App version (the GitHub build adds the repo name for update checks) |
| `updates.py` | Once-a-day "new version available" check against GitHub Releases |
| `net_ssl.py` | Certificate settings for the app's own HTTPS requests |
| `worklist.py` | The Queue page's waiting list and backlog |
| `transcribe.py` | Transcribes a recording on this PC with Whisper, saving as it goes |
| `runlog.py` | Saves each run's Activity log to a file (last 10 kept) |
| `assets/` | Icon files, `make_icon.py`, and `make_version_info.py` (the exe's Properties → Details data) |

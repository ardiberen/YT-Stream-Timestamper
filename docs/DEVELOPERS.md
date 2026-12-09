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

## Code signing

Release builds can be signed through [SignPath Foundation](https://signpath.org) (free for open-source projects).
The policy is in [CODE-SIGNING.md](CODE-SIGNING.md). The signing steps in `release.yml` stay off until this is set up:

1. Once the project is approved, sign in at [app.signpath.io](https://app.signpath.io) with two-factor login on.
2. In the SignPath project (slug `YT-Stream-Timestamper`), set the artifact configuration (slug `initial`) to:

   ```xml
   <?xml version="1.0" encoding="utf-8"?>
   <artifact-configuration xmlns="http://signpath.io/artifact-configuration/v1">
     <zip-file>
       <pe-file path="StreamTimestamper.exe">
         <authenticode-sign />
       </pe-file>
     </zip-file>
   </artifact-configuration>
   ```

   GitHub wraps the uploaded `StreamTimestamper.exe` in a zip, which is why the outer `zip-file` is there.
3. Link the project to GitHub as a trusted build system, and use a signing policy (slug `release-signing`) that
   needs manual approval.
4. In GitHub: Settings → Secrets and variables → Actions:
   - **Secret:** `SIGNPATH_API_TOKEN`: an API token of a SignPath user that can submit signing requests.
   - **Variable:** `SIGNPATH_ORGANIZATION_ID`: the organization ID shown in SignPath.
   - **Other variables:** only needed if your slugs differ: `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_POLICY_SLUG` and
     `SIGNPATH_ARTIFACT_CONFIGURATION_SLUG`.
5. Pin `signpath/github-action-submit-signing-request` in `release.yml` to a commit, like the other actions.

From then on, each published release uploads the exe, waits up to 4 hours for an approver to approve the signing
request on SignPath.io, checks the signature and runs the app's self-test again, then zips and attaches it as
usual. That includes automatic yt-dlp releases, so watch for SignPath's approval emails. Test builds are never
signed.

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

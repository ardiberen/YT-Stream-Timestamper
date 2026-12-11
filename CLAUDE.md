# Notes for Claude

## Shipping a change (the owner's standing instruction)

The owner approves every change before it goes anywhere. Then Claude does the GitHub steps up to "publish the
release".

**Before approval** (local only: no commit, push, pull request or merge):

1. Make the change and run the tests (`python3 -m pytest tests -q`); fix anything that fails.
2. Raise `APP_VERSION` in `version.py`: the last number for fixes, the middle one for new features. If the current
   version isn't published as a GitHub release yet, ask whether to fold the change into it instead.
3. Write `.github/release-notes/v<version>.md` in the style of the earlier ones: a "What's new in <version>"
   heading, short plain-language bullets for users (not developers), and the usual "To update" line at the end.
4. Stop and show the owner, in plain words: what was wrong, what changed, the test result, the new version number
   and the release notes text. Ask for approval and wait. Nothing is committed until the owner says OK.

**After the owner approves:**

5. Commit, push the working branch, open a pull request into `main`, wait for its checks to pass, and merge it.
6. Create a **draft** GitHub release: tag `v<version>`, title `v<version>`, target `main`, body = the release
   notes file. Cloud sessions are refused this ("not permitted for this session type"); then skip it.

Stop there. Publishing is the owner's step: it starts `.github/workflows/release.yml`, which builds and attaches
the app. Give the owner the draft's link, or, if no draft could be made, this link with the tag and title filled
in, and say to paste the release notes file into the description and press **Publish release**:
`https://github.com/ardiberen/YT-Stream-Timestamper/releases/new?tag=v<version>&target=main&title=v<version>`

## Commit identity (the owner's standing instruction)

Sign every commit as the owner, not as Claude: before the first commit of a session, run
`git config user.name ardiberen` and `git config user.email 308512522+ardiberen@users.noreply.github.com`.
Leave out any `Co-Authored-By: Claude` or `Claude-Session` lines in commit messages, and any "Generated with
Claude Code" line in pull request descriptions.

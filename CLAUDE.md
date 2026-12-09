# Notes for Claude

## Shipping a change (the owner's standing instruction)

When a change to the app is done, take it all the way to the "publish the release" step without asking:

1. Run the tests (`python3 -m pytest tests -q`) and fix anything that fails.
2. Raise `APP_VERSION` in `version.py`: the last number for fixes, the middle one for new features.
3. Write `.github/release-notes/v<version>.md` in the style of the earlier ones: a "What's new in <version>"
   heading, short plain-language bullets for users (not developers), and the usual "To update" line at the end.
4. Commit, push the working branch, open a pull request into `main` and merge it.
5. Create a **draft** GitHub release: tag `v<version>`, title `v<version>`, target `main`, body = the release
   notes file. Cloud sessions are refused this ("not permitted for this session type"); then skip it.

Stop there. Publishing is the owner's step: it starts `.github/workflows/release.yml`, which builds and attaches
the app. Give the owner the draft's link, or, if no draft could be made, this link with the tag and title filled
in, and say to paste the release notes file into the description and press **Publish release**:
`https://github.com/ardiberen/YT-Stream-Timestamper/releases/new?tag=v<version>&target=main&title=v<version>`

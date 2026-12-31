# Local development

Run these commands from the repository root with Python 3.14 and Node 24. Use a disposable checkout. All alarm tests use simulated devices. The installation test starts HA on loopback with temporary storage, intercepts recorder commands and removes its configuration at exit. No existing HA installation is required.

## Build and test

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r dev/requirements.txt
npm ci --ignore-scripts
npx playwright-core install chromium
npm run check
```

Set `CHROMIUM` to reuse an installed browser. The browser test is offline. For documentation screenshots, set `SHOTS` to an existing absolute output directory and `MDI_DIR` to Kiosk’s `app/assets/mdi` directory. Run `node tests/card.cjs`.

| Task | Command |
| --- | --- |
| Simulate the two profiles | `PYTHONPATH=. python tests/lab.py` |
| Install from the working tree and test HTTP and WebSocket | `npm run test:integration` |
| Exercise the card and the release version logic | `npm test` |
| Build the two installation ZIPs | `npm run build` |
| Check both ZIPs against the source | `python dev/package.py --verify` |
| Test the manual ZIP and measure Python coverage | `npm run build && npm run coverage` |

The manifest stays at `0.0.0`. Set `PROTECT_ALARM_VERSION=0.2.0b1` before running a command to test a specific build. The files in `dist` are the manual ZIP, `protect_alarm.zip` for HACS and, after a full check, `coverage.svg`. Coverage includes Python branches. The minimum is 80%.

## Add a language

Edit the English setup labels in `strings.json`. Run `python dev/languages.py` to expand shared keys into `translations/en.json` before packaging.

1. Copy `custom_components/protect_alarm/ui/en.json` to the same folder using a language code such as `es.json`. Translate the values for the card, editor and sensor fields. Keep all keys, placeholders and spaces around fragments.
2. Copy `translations/en.json` inside the component to `translations/es.json` for Home Assistant’s native forms and services. Keep `strings.json` as the English source.
3. Run `python dev/languages.py` and commit the updated card with both dictionaries. The build checks the embedded translations against the files. The card follows the user’s HA language, while sensor setup uses the server language. Both fall back to English.

## Release workflow

**Build and test** runs for branches, pull requests and manual checks. It calls **Build and validate** to run Ruff, Prettier, release tests, Chromium, HA tests and a test of the actual ZIP. The workflow also runs hassfest and, for public repositories, the HACS validation action. No catalog submission is made.

Use **Release** from `main`. Keep **Dry run** on for a preview. With no reachable release tags, select **current** and **beta** for `0.2.0b1`. Subsequent runs can continue that beta, move to an RC or finalize it. Use patch, minor or major to start a new series after a stable release.

When explicitly run with dry run off, the workflow checks that the tested commit is still at the tip of `main`, pushes its annotated tag and creates a **draft** with the verified files. A numeric tag push on a commit reachable from `main` also starts the draft workflow. A matching `docs/releases/<version>.md` supplies the notes when present. Review the title, notes and files before publishing.

The optional local alternative is `npm run release:preview -- current --preRelease=beta` from a clean, synchronized main checkout. To inspect just the candidate without fetching, tagging or pushing, use the same release-it command as CI.

```sh
npm run --silent release -- current --preRelease=beta --release-version --no-git --no-hooks
```

## Shared panel data

The Kiosk companion reads version 3. Optional row fields `event_at` (UTC seconds) and `event_source` (`protect` or `ha`) describe the last activation. The panel supplies `time_zone`. Keep `changed` for the separate last state change. These fields do not affect review or control. After changing the contract, run the lab with `PROTECT_FIXTURES` set to an absolute temporary JSON path. Review the simulated output before updating `tests/states.json` in both projects. Keep `tests/catalog.jinja` synchronized. The HA installation test compares the adjacent Kiosk source if present. Both projects can be tested independently.

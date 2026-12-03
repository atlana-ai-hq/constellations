# Constellations

The shared catalogue of moons and Atlana packs for [atlana-moons](https://github.com/atlana-ai-hq/atlana-moons).

- Find entries: `moons search <words>`
- Install one: `moons add <name>` (packs: `moons add <name> --to <moon>`)
- Add yours: run `moons publish <moon> --source github:owner/repo//path@ref`, add the printed entry to `constellations.json`, and open a pull request.
- Check the file: `moons constellations check`

Entries are untrusted. `moons add` shows the source and commit and asks before it installs anything, and every script asks for approval before its first run.

## How entries are checked

Every pull request runs `scripts/check.py` (see `.github/workflows/check.yml`):

- `constellations.json` has the right format: known fields only, unique names, `github:` sources.
- Each entry's source is downloaded at its ref. A pack must pass `atlana validate`. A moon needs a `moon.yaml` with `apiVersion: moons/v1` and the entry's name.

`main` only changes through pull requests that pass this check. Run it yourself with `python3 scripts/check.py` (atlana on your PATH).

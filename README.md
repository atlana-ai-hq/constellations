# Constellations

The shared catalogue of moons and Atlana packs for [atlana-moons](https://github.com/atlana-ai-hq/atlana-moons).

- Find entries: `moons search <words>`
- Install one: `moons add <name>` (packs: `moons add <name> --to <moon>`)
- Add yours: run `moons publish <moon> --source github:owner/repo//path@ref`, add the printed entry to `constellations.json`, and open a pull request.
- Check the file: `moons constellations check`

Entries are untrusted. `moons add` shows the source and commit and asks before it installs anything, and every script asks for approval before its first run.

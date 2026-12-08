<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/atlana-ai-hq/.github/main/brand/primary-dark.svg">
    <img src="https://raw.githubusercontent.com/atlana-ai-hq/.github/main/brand/primary-light.svg" alt="Atlana" width="96">
  </picture>
</p>

# Constellations

The shared catalogue of moons and Atlana packs for [atlana-moons](https://github.com/atlana-ai-hq/atlana-moons).

- Find entries: `moons search <words>`
- Install one: `moons add <name>` (packs: `moons add <name> --to <moon>`)
- Add yours: run `moons publish <moon> --source github:owner/repo//path@ref`, add the printed entry to `constellations.json`, and open a pull request.
- Check the file: `moons constellations check`

Entries are untrusted. `moons add` shows the source and commit and asks before it installs anything, and every script asks for approval before its first run.

## How entries are checked

Every pull request runs `station constellations check` (`.github/workflows/check.yml`, station pinned and checked against its release checksums):

- `constellations.json` has the right format: known fields only, unique names, `github:` or in-repo `./` sources.
- Each entry is validated: packs with the pack checks (`station validate`), moons with the moon checks (the moons/v1 schema, provider rules, and the skills, scripts and pack MCP servers it names).

Moons and packs can live in this repo (`moons/<name>/`, `packs/<name>/`, with `"source": "./moons/<name>"`) or anywhere on GitHub. `moons publish <moon> --into <checkout>` adds a moon for you.

`main` only changes through pull requests that pass this check. Run it yourself with `station constellations check`.

To start a catalogue for your team, use [constellations-template](https://github.com/atlana-ai-hq/constellations-template).

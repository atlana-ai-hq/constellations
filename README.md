<p align="center"><img src="docs/assets/readme-logo.png" alt="Constellations" width="96" height="96"></p>

# Constellations

The shared catalogue of moons and Atlana packs for [atlana-moons](https://github.com/atlana-ai-hq/atlana-moons).

## Use it

```sh
station constellations search review       # find an entry
station install change-review --dry-run   # see the source, the commit and every file
station install change-review             # install a pack
moons add team-reviewer                   # install a moon in your project
```

| Entry | What it does | Needs |
| --- | --- | --- |
| [`hello`](moons/hello) | A first moon to try | Moons |
| [`team-reviewer`](moons/team-reviewer) | Reviews changes against your team's decisions, read-only | Moons, Basalto |
| [`change-review`](packs/change-review) | A review page of what your agent changed | Claude Code |
| [`plan-pipeline`](packs/plan-pipeline) | From an idea to a PRD, a plan and small tasks | Claude Code. Its preview pages load a diagram library from the internet |
| [`web-hardening`](packs/web-hardening) | Checks a web app against the main ways data is stolen | Nothing |
| [`basalto-memory`](https://github.com/atlana-ai-hq/atlana-basalto/tree/v0.4.0/pack/basalto-memory) | Remembers sessions and decisions, on your computer | Basalto |
| [`authoring`](https://github.com/atlana-ai-hq/atlana-station/tree/v0.1.29/packs/authoring) | Creates moons, skills and packs | Station |
| [`moons-setup`](https://github.com/atlana-ai-hq/atlana-moons/tree/46ccf2347df7cc88c9ce47b4b098da32ca740b36/packs/moons-setup) | Sets up a team of moons for your project | Moons |

[`provenance.json`](provenance.json) has each entry's licence, owner, origin, an example, and the agents it was really tried with.

**Treat every entry as untrusted.** The install plan shows what will be written before anything changes, and a moon's script asks for approval before its first run.

## Share yours

Read [CONTRIBUTING.md](CONTRIBUTING.md). To report something unsafe, read [SECURITY.md](SECURITY.md).

`main` only changes through pull requests that pass [the checks](.github/workflows/check.yml): the catalogue's rules, every entry's format, and the tests of the packs kept here.

To start a catalogue for your team, use [constellations-template](https://github.com/atlana-ai-hq/constellations-template).

## Licence

[MIT](LICENSE) for this repo. An entry kept elsewhere has its own licence.

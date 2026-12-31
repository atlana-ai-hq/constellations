# Contributing to Constellations

Thank you for sharing. Entries run on other people's computers, so each one is small, clear and reviewed.

## Add an entry

1. Put your files in `moons/<name>/` or `packs/<name>/`, or keep them in your own public GitHub repo.
2. Add the entry to [`constellations.json`](constellations.json).
3. Add a record with the same name to [`provenance.json`](provenance.json).
4. Run the checks below, then open a pull request.

| In `provenance.json` | What to write |
| --- | --- |
| `license` | The licence of the files: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, MPL-2.0, CC0-1.0 or CC-BY-4.0 |
| `owner` | The GitHub account that answers for the entry |
| `origin` | Who wrote it. If you adapted someone else's work, name and link the source, and keep its licence file |
| `tried` | The agents you really used it with. Say so if you only checked that it installs |
| `example` | One thing a person can ask or do with it |

## Checklist

- [ ] I wrote this, or its licence lets me share it, and `origin` says where it came from.
- [ ] It has no keys, tokens, `.env` files, personal details, private links or content from an employer.
- [ ] It does one useful thing, and the description says what it needs.
- [ ] Any code has tests in `tests/test_*.py` that need only Python's standard library, no network and no account.
- [ ] A source in another repo is pinned to a full commit: `github:owner/repo//path@<40 characters>`.

## What scripts and hooks may do

- Read and write only what the description promises. Never read credentials.
- Use the network only when the entry can't work without it, and say so in the description.
- Never download code and run it. A web page may load a script only at a fixed version with an integrity hash.
- Never install software, change permissions or turn off a safety check.

## Versions

A tag or branch can move, so the catalogue uses full commits. To publish an update, change the commit, or raise `version` for a pack kept here, in a new pull request. It gets the same review as a new entry.

## Checks

```sh
python3 scripts/check_entries.py              # the rules on this page
python3 -m unittest discover -s scripts       # the rules' own tests
sh scripts/test_packs.sh                      # the tests of the packs kept here
station constellations check                  # every entry's format
```

GitHub runs the same checks with read-only access and no secrets. A maintainer reads the change before allowing the checks of someone from outside the project to run.

The checks look for known shapes of private content in files kept here. They don't open files in other repos, and they can't prove that an entry is safe: the reviewer reads every file at its pinned commit.

## Removing an entry

Anyone can ask for a removal in an issue, and an owner can always remove their own entry. Maintainers remove an entry that is unsafe, breaks its licence, has private content, or stays broken for 30 days after its owner is told. An unsafe one is removed first and discussed later.

Removal stops new installs by name. It doesn't uninstall copies people already have, and the files stay in git's history. If you published a secret, revoke it first.

To report something unsafe, see [SECURITY.md](SECURITY.md).

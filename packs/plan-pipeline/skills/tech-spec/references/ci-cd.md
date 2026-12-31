# Template — `tech-spec/ci-cd.md`

How changes get verified and shipped. Must match the story-branch git model used by the plan.

````markdown
# CI/CD

**Status:** draft | agreed | N/A — <reason>

## Branch model
```
main                          ← protected; only complete stories merge here
 └─ story/us-1-<slug>          ← integration branch for one user story
     ├─ stream/us-1-s1-<slug>  ← parallel stream; merges back into the story branch
     └─ stream/us-1-s2-<slug>
```
- Stream → story: when the stream's milestones are done and CI is green.
- Story → main: only when **every** stream of the story is merged and the story acceptance criteria pass.
- Keep story branches fresh: merge `main` into the story branch at the start of each milestone.

## Pipeline
| Stage | Runs on | Command | Gate |
| --- | --- | --- | --- |
| lint / format | every push | <mix format --check-formatted / npm run lint> | must pass |
| test | every push | <mix test / npm test> | must pass |
| build | story + main | <…> | must pass |
| deploy preview | story PR | <…> | optional |
| deploy prod | main | <…> | manual approval? |

## Environments
| Env | Deployed from | URL / target | Config source |
| --- | --- | --- | --- |
| preview | story PRs | <…> | <…> |
| production | main | <…> | <…> |

## Release & rollback
- <how a release is cut, how to roll back, migration safety (backwards-compatible first)>

## Open questions
- …
````

If the project has no CI yet, say so and list the local commands that stand in for it (`Status: N/A — no CI yet; run <cmd> before merging`).

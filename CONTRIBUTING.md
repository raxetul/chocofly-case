# Contributing

[← README](README.md) · [Docs home](docs/index.md) · [Agentic workflow](docs/develop/agentic-workflow.md) · [Versioning](docs/develop/versioning.md)

These rules apply to humans and agents. The step-by-step flow is in [Agentic workflow](docs/develop/agentic-workflow.md).

## Pull requests

- Send every change through a pull request (PR). Nobody pushes to `main`.
- Agents never merge. A human merges.
- Continue on the open PR until it is merged. Add commits to the same branch, agent or human.
- Do not open a second PR for the same task.

## Branches

One task = one branch = one PR.

| Branch | Use for |
|---|---|
| `feat/<slug>` | a new case feature or an enhancement |
| `fix/<slug>` | a bug fix |
| `docs/<slug>` | documentation only |
| `refactor/<slug>` | a code change with no change in behaviour |
| `chore/<slug>` | tooling, build, repository upkeep |

Agents work in a worktree: `../chocofly-case.worktrees/<slug>`.

## Commits

Use [conventional commits](https://www.conventionalcommits.org/): `<type>(<scope>): <subject>`.

| Type | Use for |
|---|---|
| `feat` | a new feature |
| `fix` | a bug fix |
| `docs` | documentation |
| `refactor` | a code change with no change in behaviour |
| `test` | tests |
| `chore` | upkeep |
| `perf` | performance |
| `style` | formatting |
| `build` | build system |
| `ci` | CI configuration |

Add `!` after the type for a breaking change, for example `feat!: change the clip layout`.

## Definition of done

| Change | Done when |
|---|---|
| Geometry (`scad/`, `data/`, `tools/` that change the parts) | `make stl` exports 5° and 8°; `make test` passes both tilts; `make blend` is rebuilt; the docs and the requirements ([test-plan traceability](docs/develop/test-plan.md#traceability-requirement--tests)) are updated in the same PR |
| Docs only | `make links` passes (0 broken links) |

## Versioning

The version is `MAJOR.MINOR.FIX`. `MAJOR.MINOR` is the PCB version. `FIX` counts cosmetic changes, enhancements and repository refactorings.
Tag after the merge, on `main`. See [Versioning](docs/develop/versioning.md).

## PR description

Use the [PR template](.github/pull_request_template.md). For an agentic PR:

1. Write the **Summary** in ASD-STE100 style (simplified technical English):
   - procedure sentences ≤ 20 words, descriptive sentences ≤ 25 words;
   - active voice;
   - one instruction per sentence;
   - common words.
2. Put a **Commits** list at the bottom. Group it by type under these headings, in this order. Omit an empty heading.

| Heading | Commit types |
|---|---|
| Add | `feat` |
| Fix | `fix` |
| Update | `refactor`, `perf`, `style` |
| Remove | commits that delete things |
| Docs | `docs` |
| Test | `test` |
| Chore | `chore`, `build`, `ci` |

Each line: `- <type>(<scope>): <subject> (<short hash>)`. Get the list with `git log --format='%h %s' origin/main..HEAD`.

[← README](README.md) · [Docs home](docs/index.md)

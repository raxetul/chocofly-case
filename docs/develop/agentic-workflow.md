[Home](../index.md) › Develop › Agentic workflow
[← Versioning](versioning.md) · [↑ Docs home](../index.md) · [Test plan →](test-plan.md)

# Agentic workflow

This page describes how a lead and its members (agents) take a task from [TODO.md](../../TODO.md) to a merged pull request (PR).
The rules behind it are in [CONTRIBUTING.md](../../CONTRIBUTING.md). This is a documented workflow only. No GitHub Actions run it.

## Roles

| Role | Who | Does | Does not |
|---|---|---|---|
| Lead | one agent session (or a human) | picks the TODO item, makes the branch and the worktree, starts one member per task, relays results | edit files for a member's task |
| Member | one agent per task | changes the files, runs the definition of done, pushes, opens the PR, answers review | merge, push to `main`, work outside its worktree |
| Reviewer | a human (or an agent) | reviews on the PR, asks for changes | — |
| Maintainer | a human | merges the PR, sets an optional FIX tag | — |

## Flow

```mermaid
flowchart TD
    A[TODO item] --> B[Lead picks the item]
    B --> C["Branch type/slug + worktree<br/>../chocofly-case.worktrees/slug"]
    C --> D[Lead starts one member for the task]
    D --> E[Member changes the files]
    E --> F{Definition of done passes?}
    F -- no --> E
    F -- yes --> G[git push -u origin type/slug]
    G --> H["gh pr create<br/>(body from the PR template)"]
    H --> I[Review on the PR]
    I -- changes requested --> J[Agent or human adds commits<br/>to the same branch]
    J --> F
    I -- approved --> K[Human merges]
    K --> L[Remove the worktree]
    L --> M[Update the TODO row with the PR link]
    M --> N{Release?}
    N -- yes --> O[Tag vX.Y.Z on main]
    N -- no --> P[Done]
    O --> P
```

## Sequence

```mermaid
sequenceDiagram
    participant L as Lead
    participant M as Member (agent)
    participant G as GitHub
    participant H as Human reviewer
    L->>L: Pick TODO item, make branch + worktree
    L->>M: Start with the task brief
    M->>M: Change files, run definition of done
    M->>G: git push -u origin type/slug
    M->>G: gh pr create (template body)
    M-->>L: Report PR URL, files, test results
    H->>G: Review, comment
    G-->>M: Review comments
    M->>G: New commits on the same branch
    H->>G: Approve and merge
    L->>L: Remove worktree, update TODO row
    H->>G: Optional FIX tag on main
```

## Steps

1. Pick one row from [TODO.md](../../TODO.md). One task is one branch and one PR.
2. Make the branch and the worktree:

   ```sh
   git fetch origin
   git worktree add -b feat/<slug> ../chocofly-case.worktrees/<slug> origin/main
   ```

3. Start one member in that worktree. Give it the task, the files to change, and the definition of done.
4. The member changes the files and commits with [conventional commits](../../CONTRIBUTING.md#commits).
5. The member runs the [definition of done](../../CONTRIBUTING.md#definition-of-done).
6. The member pushes the branch and opens the PR:

   ```sh
   git push -u origin feat/<slug>
   gh pr create --base main --head feat/<slug> --title "feat: <subject>" --body-file <body.md>
   ```

   The body follows [the PR template](../../.github/pull_request_template.md).
7. The reviewer comments on the PR. The member (or a human) adds commits to the same branch.
8. A human merges the PR. Agents never merge.
9. Remove the worktree and update the TODO row with the PR link:

   ```sh
   git worktree remove ../chocofly-case.worktrees/<slug>
   git worktree prune
   ```

10. Optional: tag a FIX release on `main`, see [Versioning](versioning.md).

## Continue on an open PR

Keep the work on the open PR until it is merged. Do not open a second PR for the same task.

| You have | Do this |
|---|---|
| The worktree still exists | `cd ../chocofly-case.worktrees/<slug>` and `git pull` |
| No worktree | `gh pr checkout <n>` (in a new worktree or a clean checkout) |

Then add commits and push. The PR updates itself.

## Parallel tasks

Several members can work at the same time. These rules keep the conflicts small.

| Rule | Why |
|---|---|
| Each feature edits its own design page (for example [clips.md](../design/clips.md) or [battery.md](../design/battery.md)) | two PRs do not edit the same lines |
| Each member works only in its own worktree | no shared working tree |
| Rebase on `main` before merge: `git fetch origin && git rebase origin/main`, then `git push --force-with-lease` | the PR merges cleanly and the tests run on current `main` |
| Shared files ([summary.md](../design/summary.md), [parameters.md](../design/parameters.md), [test-plan.md](test-plan.md)) get small row edits only | a row conflict is easy to resolve |

---

[← Versioning](versioning.md) · [↑ Docs home](../index.md) · [Test plan →](test-plan.md)

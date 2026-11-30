[Home](../index.md) › Develop › Versioning
[← Repository layout](repository-layout.md) · [↑ Docs home](../index.md) · [Agentic workflow →](agentic-workflow.md)

# Versioning

The case version is `MAJOR.MINOR.FIX`. The first two numbers follow the PCB version.

| Part | Set by | Example |
|---|---|---|
| `MAJOR.MINOR` | the Chocofly PCB version that the case fits | PCB v3.0 → case 3.0.x |
| `FIX` | a change to the case or the repository for the same PCB: cosmetic changes, enhancements, and repository refactorings (documentation, exports, tooling, etc.) | 3.0.0 → 3.0.1 |

- A new PCB version starts a new `MAJOR.MINOR` and sets `FIX` to 0.
- The git tag is `v` + the version, for example `v3.0.1`. The first release is tagged `v3.0` (= 3.0.0).
- Set the tag on `main` after the pull request is merged. Do not tag a branch.

```
 PCB v3.0 ──► v3.0 ──► v3.0.1 ──► v3.0.2 ...    (FIX: cosmetic, enhancement, refactoring)
 PCB v3.1 ──► v3.1.0 ──► v3.1.1 ...             (new PCB: new MAJOR.MINOR)
```

---

[← Repository layout](repository-layout.md) · [↑ Docs home](../index.md) · [Agentic workflow →](agentic-workflow.md)

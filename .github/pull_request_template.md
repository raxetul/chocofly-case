## Summary

<!-- ASD-STE100 style: short sentences (≤ 20 words for procedures, ≤ 25 descriptive), active voice, one instruction per sentence, common words. Say what changed and why. -->

## Test evidence

<!-- The commands you ran and their results. -->

```sh
make links        # docs: 0 broken links
make test         # geometry: both tilts pass
```

## Checklist

Geometry change:

- [ ] `make stl` exported 5° and 8°
- [ ] `make test` passes for both tilts
- [ ] `make blend` rebuilt
- [ ] Docs updated in this PR
- [ ] Requirements (test-plan traceability) updated in this PR

Every change:

- [ ] `make links` passes (0 broken links)
- [ ] Conventional commits; one task in this PR
- [ ] Branch is rebased on `main`

## Commits

<!-- Group by type, in this order; omit empty headings. From: git log --format='%h %s' origin/main..HEAD -->

### Add
- feat(<scope>): <subject> (<hash>)

### Fix

### Update

### Remove

### Docs

### Test

### Chore

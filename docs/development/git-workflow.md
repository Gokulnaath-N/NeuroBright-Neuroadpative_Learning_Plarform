# NeuroBright — Git Workflow

## 1. Branch Architecture

```text
main (protected baseline — DO NOT touch during sprint)
 └── core (shared integration branch — PR target only)
      ├── dragon  (Member 1: AI/ML & Data Science Lead)
      └── darshan (Member 2: Cloud & DevOps Lead)
```

- **`main`:** Protected baseline. Never commit features directly or rewrite history.
- **`core`:** Integration branch. Receives reviewed Pull Requests from `dragon` and `darshan`. Holds the 7-day release candidate.
- **`dragon`:** AI/ML feature development branch.
- **`darshan`:** Cloud/DevOps & infrastructure branch.

---

## 2. Initial Branch Setup (Run Once from `main`)

```powershell
# Step A: Create core from main
git fetch origin
git switch main
git pull --ff-only origin main
git switch -c core
git push -u origin core

# Step B: Create dragon from core
git fetch origin
git switch core
git pull --ff-only origin core
git switch -c dragon
git push -u origin dragon

# Step C: Create darshan from core
git fetch origin
git switch core
git pull --ff-only origin core
git switch -c darshan
git push -u origin darshan
```

---

## 3. Daily Developer Synchronization

Always sync with `origin/core` before starting a new coding session:

### For `dragon`
```powershell
git fetch origin
git switch core
git pull --ff-only origin core
git switch dragon
git merge origin/core
```

### For `darshan`
```powershell
git fetch origin
git switch core
git pull --ff-only origin core
git switch darshan
git merge origin/core
```

---

## 4. Commit & Pull Request Rules

- **Conventional Commits:**
  - `feat(ai): ...`, `fix(eeg): ...`, `feat(rag): ...` (`dragon`)
  - `feat(devops): ...`, `fix(auth): ...`, `ci: ...` (`darshan`)
  - `docs: ...`, `test: ...`, `chore: ...` (either)
- **Pull Requests:** Always target `core` (`dragon -> core` or `darshan -> core`). Never target `main`.
- **Conflict Resolution:** Resolve merge conflicts on your own feature branch (`dragon` or `darshan`) before requesting PR merge into `core`.
- **Forbidden Commands:** No `git push --force`, no `git reset --hard`, no `git clean -fd` without explicit team/user confirmation.
- **After Merge:** Once a PR merges into `core`, the other developer runs the daily sync workflow above to pull the latest `core`.

# NeuroBright — Day 0 Setup & Verification Log

**Date:** 2026-11-30  
**Scope:** Repository foundation, documentation organization, `.gitignore` hardening, PR template, and environment validation scripts. No application source code or ML models were modified.

---

## 1. Completed in Day 0
- Preserved `main` untouched (`4587b4c`).
- Moved the 7 audit/planning documents into `docs/{architecture,api,ml,sprint}/`.
- Added foundational documentation:
  - `docs/architecture/repository-structure.md`
  - `docs/development/git-workflow.md`
  - `docs/development/local-setup.md`
  - `docs/development/environment-variables.md`
  - `docs/sprint/day-zero-setup.md`
  - `docs/sprint/branch-ownership.md`
  - `ml_service/README.md`
- Updated `.gitignore` to exclude `.gguf`, `.safetensors`, `hf_cache/`, `vector_index/`, `uploads/`, and `artifacts/`.
- Added `.github/PULL_REQUEST_TEMPLATE.md` targeting `core`.
- Added `scripts/check-env.ps1` and `scripts/validate-env.py`.

## 2. Manual Git Step (User-Executed)
Per project workflow, branch creation (`core`, `dragon`, `darshan`) and the Day 0 commit/push are executed manually by the repository owner using the commands in `docs/development/git-workflow.md`.

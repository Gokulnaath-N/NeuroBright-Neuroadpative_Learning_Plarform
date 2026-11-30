# NeuroBright — Branch & Folder Ownership Matrix

## 1. Ownership Matrix

| Area | Primary Branch | Owner |
|---|---|---|
| EEG and ML (`ml_service/`) | `dragon` | AI/ML Engineer (Member 1) |
| Local LLM runtime & prompts | `dragon` | AI/ML Engineer (Member 1) |
| RAG ingestion & retrieval | `dragon` | AI/ML Engineer (Member 1) |
| Vision and multimodal | `dragon` | AI/ML Engineer (Member 1) |
| Voice AI (ASR & TTS) | `dragon` | AI/ML Engineer (Member 1) |
| Adaptive learning intelligence | `dragon` | AI/ML Engineer (Member 1) |
| AI frontend features (`ai-tutor/`, `multimodal/`, `voice/`, `adaptive-learning/`, `eeg-insights/`, `services/ai/`, `services/voice/`) | `dragon` | AI/ML Engineer (Member 1) |
| CI/CD (`.github/workflows/`) | `darshan` | DevOps Engineer (Member 2) |
| Docker & Compose (`infra/docker/`, `docker-compose.yml`) | `darshan` | DevOps Engineer (Member 2) |
| AWS and Terraform (`infra/aws/`, `infra/terraform/`) | `darshan` | DevOps Engineer (Member 2) |
| Monitoring & health checks | `darshan` | DevOps Engineer (Member 2) |
| Environment and startup scripts (`scripts/`) | `darshan` | DevOps Engineer (Member 2) |
| Main application frontend (`frontend/src/components/`, `pages/`, `context/`, `hooks/`) | Shared | Assigned per task |
| Express backend (`frontend/Backend/`) | Shared | Assigned per task |
| Database integration (`frontend/Backend/models/`) | Shared | Assigned per task |
| API contracts (`docs/api/api-contracts.md`) | Shared | Joint review |
| End-to-end testing (`tests/`) | Shared | Joint |
| Final integration & release candidate | `core` | Both |

---

## 2. Coordination Rules

1. Every task in `docs/sprint/seven-day-execution-board.md` has one primary owner.
2. Never edit shared files simultaneously without coordinating on `core`.
3. Agree on `docs/api/api-contracts.md` changes before implementing dependent frontend or backend code.
4. Always merge via PR into `core`; never push directly to `main`.

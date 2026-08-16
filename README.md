# OralScan AI

**Open-source infrastructure for responsible AI-assisted oral lesion screening research.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Research Use](https://img.shields.io/badge/status-research%20use%20only-orange.svg)](CLINICAL_SAFETY.md)
[![Clinical Safety](https://img.shields.io/badge/clinical%20use-not%20validated-red.svg)](CLINICAL_SAFETY.md)

OralScan AI is an open-source research platform for studying multimodal oral-lesion screening
with structured clinical information and lesion photography. It is designed to support research
on **earlier attention, structured prioritization, referral workflows, auditability and human
oversight**, with particular relevance to underserved and resource-constrained settings.

> [!CAUTION]
> **OralScan AI does not diagnose oral cancer or any other disease.**
> The current Community Edition is a research and software-validation system. It has not been
> externally validated or approved for autonomous clinical use. Its outputs must not replace
> examination by a qualified health professional, specialist assessment, histopathology, biopsy,
> or locally required standards of care.

## Why OralScan AI?

Access to oral-health specialists can be limited outside major centers. Research into responsible
AI-assisted screening may help shorten the path between a suspicious finding and appropriate
professional evaluation, but only if uncertainty, data provenance, privacy, model limitations and
human oversight are treated as first-class requirements.

OralScan AI provides a reusable research infrastructure rather than a claim of clinical diagnosis.
Researchers can connect their own appropriately governed datasets and models while retaining a
common API, audit trail, image-quality layer and multimodal evaluation workflow.

### Design principles

- **Human oversight:** the software supports research workflows; it does not replace clinicians.
- **Abstention by design:** `inconclusivo` is a legitimate safety outcome and must not be hidden.
- **Traceability:** model version, thresholds, contributing factors and limitations are auditable.
- **Patient-level evaluation:** training, validation and test splits must be performed by patient.
- **Data provenance:** datasets require documented origin, labels, access terms and permitted uses.
- **Privacy by design:** identifiable clinical information and restricted images do not belong in
  the public repository.
- **External validation before care:** experimental performance is not evidence of clinical utility.

## Project status

**Community Edition status: `v0.1.0-rc1` release candidate / research MVP.**

Release audit: [`RELEASE_AUDIT.md`](RELEASE_AUDIT.md).

The API currently ships with an explainable deterministic clinical baseline whose purpose is to
validate contracts, data flow, tests, persistence and user interfaces. It is **not a clinically
validated prediction model**. The visual API uses `MockVisionModel` by default and does not invent
visual scores when a real model is unavailable.

The project can return:

- `baixa_suspeicao` — experimental lower-priority category;
- `avaliacao_prioritaria` — experimental priority-for-evaluation category;
- `inconclusivo` — insufficient evidence or input quality for the expected research workflow.

These categories are **research workflow outputs, not diagnoses or probabilities of cancer**.

## What the MVP does

1. Receives structured clinical data and a lesion image.
2. Validates the request and minimum image quality.
3. Measures objective focus, brightness and saturation characteristics.
4. Computes a provisional, explainable clinical score.
5. Produces an experimental prioritization category or abstains as `inconclusivo`.
6. Records model/version information, contributing factors and known limitations.
7. Persists an auditable research record without storing direct identifiers in the relational case
   record.

## Architecture

```text
Web / mobile research client
          |
          v
     FastAPI /api/v1
          |
          +-- Pydantic clinical validation
          +-- image-quality validation
          +-- explainable clinical baseline
          +-- visual-model contract / adapter
          +-- multimodal fusion
          +-- auditable persistence (SQLAlchemy 2)
          |
          v
 PostgreSQL research store
 cases | assessments | image metadata | predictions | labels
          |
          v
 Experimental prioritization + audit trail
```

The repository also contains a web collection interface, Docker support, Alembic migrations,
deployment examples, dataset-governance tooling, clinical-model training pipelines and contracts
for visual models.

## Quick start

### Requirements

- Python compatible with the versions documented in [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md)
- PostgreSQL for development/production workflows
- Node.js/npm for the optional web interface

### API

```bash
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt -c constraints-tested.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Open:

- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### Tests

```bash
pytest -q
```

The OSS-01F validation baseline contains **68 automated tests**. Dependency compatibility and the
tested constraints are documented in [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md).

### Docker

```bash
docker compose up --build
```

The API container applies Alembic migrations before startup. PostgreSQL is the intended
development/production database; SQLite is used only by the automated test suite.

## Example research request

```bash
curl -X POST "http://localhost:8000/api/v1/triage" \
  -H "Authorization: Bearer $ORALSCAN_TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F 'payload={"patient":{"age":58,"sex":"masculino"},"lesion":{"location":"borda_lateral_lingua","duration_days":30,"pain":false,"bleeding":true,"induration":true,"growth":true},"risk_factors":{"smoking_status":"atual","pack_years":25,"alcohol_use":"frequente"}};type=application/json' \
  -F "consent_version=research-mvp-1" \
  -F "image=@data/sample/placeholder.jpg"
```

`POST /api/v1/triage` returns `case_id` and `prediction_id`. An auditable record can be retrieved
through `GET /api/v1/cases/{case_id}` subject to authorization.

## Image-quality layer

The objective image assessment reports:

- detected resolution and MIME type;
- Laplacian variance as a focus indicator;
- mean brightness on a 0–255 scale;
- saturated-pixel ratio;
- standardized rejection reasons and recapture guidance when the input is inadequate.

Thresholds are configurable through `MIN_IMAGE_WIDTH`, `MIN_IMAGE_HEIGHT`,
`MIN_LAPLACIAN_VARIANCE`, `MIN_MEAN_BRIGHTNESS`, `MAX_MEAN_BRIGHTNESS` and
`MAX_SATURATED_PIXEL_RATIO`.

**These are provisional technical quality criteria, not clinically validated thresholds.**

## Clinical-model research

The repository includes logistic-regression and CatBoost research pipelines for anonymized
tabular data. The workflow uses patient-level splits, preprocessing inside the pipeline and Platt
calibration on patients separated from model fitting.

```bash
python scripts/train_clinical_model.py \
  --data data/processed/clinical_training.csv \
  --model all \
  --version 2026.07.30-v1
```

Immutable artifacts and reports are written under
`models/artifacts/{model}/{version}/`.

See:

- [`docs/CLINICAL_TRAINING.md`](docs/CLINICAL_TRAINING.md)
- [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md)
- [`MODEL_GOVERNANCE.md`](MODEL_GOVERNANCE.md)

The public heuristic baseline's score and threshold **must not be interpreted as a probability of
malignancy or as validated clinical performance**.

## Visual-model contracts

Detection, segmentation, visual classification and embedding extraction use independent
contracts. The API's default `MockVisionModel` explicitly marks unavailable capabilities instead
of fabricating scores.

`TorchVisionAdapter` can wrap an already instantiated `torch.nn.Module`. PyTorch remains optional:

```bash
pip install -r requirements-vision.txt
```

Weights are not downloaded automatically, are excluded from the default repository distribution
and may be subject to separate licenses or data-derived restrictions.

See [`docs/VISION_MODELS.md`](docs/VISION_MODELS.md).

## Multimodal fusion

The research pipeline can compare clinical, visual and late-fusion baselines on the same
patient-level holdout. Fusion is activated only when both component scores exist and runtime model
versions match those recorded during training.

```bash
python scripts/train_fusion_model.py \
  --data data/processed/fusion_scores.csv \
  --version fusion-v1 \
  --clinical-model-version heuristic-baseline-0.1.0 \
  --visual-model-version visual-v1
```

Configure `FUSION_ARTIFACT_PATH` to load the generated portable JSON artifact.

See [`docs/MULTIMODAL_FUSION.md`](docs/MULTIMODAL_FUSION.md).

## Dataset governance

**Open-source code does not mean open clinical data.**

Before an external source is used, the project audits modality, access conditions, licensing,
label provenance, derivative rights, commercial-use compatibility and availability of a
patient-level identifier.

```bash
python scripts/audit_public_datasets.py \
  --dataset memosa \
  --purpose training \
  --modality clinical_intraoral_photo \
  --acknowledge-terms
```

The catalog is designed to block inappropriate use such as training from educational atlases,
sources with unconfirmed derivative rights, incompatible commercial terms, or accidental mixing
of histopathology with clinical intraoral photography.

A restricted-dataset importer is included for authorized research workflows. It can inspect files,
pseudonymize patient/image identifiers with HMAC, validate expected annotations and generate
auditable manifests. **The dataset itself is not distributed with OralScan AI.**

See:

- [`DATA_GOVERNANCE.md`](DATA_GOVERNANCE.md)
- [`docs/PUBLIC_DATASETS.md`](docs/PUBLIC_DATASETS.md)
- [`docs/REAL_DATA_IMPORT.md`](docs/REAL_DATA_IMPORT.md)

## Privacy, security and auditability

Research routes use JWT authentication and RBAC for collector, specialist, researcher and
administrator roles. Images are stored outside the public area and accessed through short-lived
signed URLs. The project also includes sanitized logging, rate limiting and configurable
retention.

The relational research record does not store name, Brazilian CPF, telephone number, street
address or raw image content. Images are represented by private URI, SHA-256 hash, metadata and
quality-assessment results.

Security issues must **not** be reported through public issues when disclosure could expose a
vulnerability, credential, patient information or restricted research data.

See:

- [`SECURITY.md`](SECURITY.md) — responsible vulnerability disclosure
- [`docs/SECURITY.md`](docs/SECURITY.md) — implementation guidance
- [`CLINICAL_SAFETY.md`](CLINICAL_SAFETY.md) — clinical-safety boundaries

## Web collection interface

The application in `frontend/` includes role-based login, consent capture, structured clinical
collection, guided image capture, review before submission, non-diagnostic output and a
specialist-priority queue. It does not persist authentication tokens or clinical data in browser
storage.

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

On Windows PowerShell, `Copy-Item .env.example .env.local` can be used instead of `cp`.

Open `http://localhost:3000` with the API running at `http://localhost:8000`.

See [`docs/COLLECTION_INTERFACE.md`](docs/COLLECTION_INTERFACE.md).

## Deployment examples

### Render + Supabase

`render.yaml` provides a Docker API service and Node web service with a separate PostgreSQL
Supabase project. Secrets and connection URLs are supplied by the deployment environment and are
not committed to the repository.

See [`docs/DEPLOY_RENDER_SUPABASE.md`](docs/DEPLOY_RENDER_SUPABASE.md).

### Azure

`infra/azure/` contains an example deployment for Azure Container Apps, PostgreSQL Flexible
Server on a private network and Azure Files for image storage. It requires explicit authentication
and region confirmation because it creates billable cloud resources.

```powershell
./infra/azure/deploy.ps1 -Suffix "identifier" -Location "chosen-region"
```

See [`infra/azure/README.md`](infra/azure/README.md).

## Responsible AI and clinical safety

Changes that affect triage categories, thresholds, model behavior, multimodal fusion, datasets,
authentication, authorization, retention, image handling or clinical wording require heightened
review.

Project rules include:

1. Never present an output as a confirmed diagnosis.
2. Never suppress `inconclusivo` merely to improve apparent coverage.
3. Keep identifiable information separate from research data.
4. Split training, validation and testing by patient, never by image.
5. Do not train on data without documented provenance and label origin.
6. Record model version, thresholds, dates, metrics and known limitations.
7. Require appropriate external validation before any proposed healthcare use.
8. Preserve human oversight and local clinical escalation pathways.

See [`CLINICAL_SAFETY.md`](CLINICAL_SAFETY.md) and
[`MODEL_GOVERNANCE.md`](MODEL_GOVERNANCE.md).

## Repository governance

OralScan AI Community Edition is currently maintained under a **maintainer-led governance model**
by **G. C. LÉDA / Aggilli Intelligence**.

Contributions are welcome when they preserve clinical safety, privacy, scientific integrity and
traceability.

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — contribution workflow
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) — community standards
- [`GOVERNANCE.md`](GOVERNANCE.md) — project decision-making
- [`MODEL_GOVERNANCE.md`](MODEL_GOVERNANCE.md) — model lifecycle and release rules
- [`DATA_GOVERNANCE.md`](DATA_GOVERNANCE.md) — data classification and handling
- [`SECURITY.md`](SECURITY.md) — responsible disclosure


## Continuous integration and repository security

The repository includes GitHub Actions for backend tests, frontend lint/build/tests, CodeQL and
pull-request dependency review. Dependabot configuration covers Python, npm and GitHub Actions.

Before publishing or promoting a stable release, follow
[`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md) and
[`GITHUB_RELEASE_GUIDE.md`](GITHUB_RELEASE_GUIDE.md).

## Roadmap

Near-term Community Edition priorities:

- maintain a reproducible and fully tested research baseline;
- strengthen public model cards and dataset provenance records;
- expand test coverage for safety-critical behavior;
- improve reproducible visual-model benchmarking without bundling restricted weights;
- support external research replication with appropriately licensed data;
- improve multilingual documentation and deployment guidance;
- define evaluation protocols for calibration, subgroup analysis and external validation;
- build community governance without weakening research or clinical-safety boundaries.

The roadmap does **not** imply clinical approval, diagnostic performance or a deployment timeline
for healthcare use.

## Open-source scope

The Community Edition is licensed under the **Apache License 2.0**. Copyright © 2026
**G. C. LÉDA / Aggilli Intelligence**.

The software license does not automatically grant rights to:

- patient or clinical data;
- restricted clinical images;
- third-party datasets;
- separately licensed model weights;
- credentials or infrastructure secrets;
- trademarks or third-party materials.

See [`LICENSE`](LICENSE), [`NOTICE`](NOTICE) and [`DATA_GOVERNANCE.md`](DATA_GOVERNANCE.md).

## Citation and research use

If you use OralScan AI in research, please describe the exact software version, model artifact,
dataset provenance, patient-level split strategy, thresholds and evaluation protocol. Do not cite
the Community Edition as evidence of diagnostic validity.

A formal citation file and archival identifier are planned for a future research release.

## Development with Codex

[`CODEX_TASKS.md`](CODEX_TASKS.md) contains the project's structured development tasks. Run the
test suite after each material change and preserve the safety and governance requirements above.

---

**OralScan AI Community Edition**  
Open-source research infrastructure maintained by **G. C. LÉDA / Aggilli Intelligence**.

**Earlier attention. Responsible AI. Human oversight.**

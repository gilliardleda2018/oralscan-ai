# Contributing to OralScan AI

Thank you for considering a contribution to **OralScan AI Community Edition**, an open-source research infrastructure for responsible AI-assisted oral lesion screening.

## Scope

Contributions are welcome in software engineering, documentation, testing, accessibility, security, data-governance tooling, reproducibility, model interfaces, evaluation infrastructure and research workflows.

The project is **research software**. Contributions must not present experimental outputs as medical or dental diagnoses, replace professional judgment, or weaken the safeguards described in `CLINICAL_SAFETY.md` and `DATA_GOVERNANCE.md`.

## Before contributing

1. Read `CLINICAL_SAFETY.md`, `DATA_GOVERNANCE.md`, `SECURITY.md` and `GOVERNANCE.md`.
2. Search existing issues and pull requests before opening a new one.
3. For substantial architectural, clinical-safety, data-governance or model-behavior changes, open an issue first and describe the proposed change, risks and validation plan.
4. Never upload patient data, restricted clinical images, private datasets, credentials, access tokens, model weights with unclear redistribution rights, or other confidential material.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
alembic upgrade head
pytest -q
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Optional vision dependencies:

```bash
pip install -r requirements-vision.txt
```

## Contribution workflow

1. Fork the repository and create a focused branch.
2. Keep changes small enough to review and explain.
3. Add or update tests for behavioral changes.
4. Update documentation when contracts, configuration, security controls or research assumptions change.
5. Run the relevant test suites before opening a pull request.
6. In the pull request, describe purpose, implementation, tests, risks, and any clinical-safety or data-governance implications.

## Safety-sensitive changes

Changes affecting any of the following require explicit maintainer review:

- triage categories, thresholds or referral behavior;
- image-quality acceptance/rejection rules;
- model training, calibration or multimodal fusion;
- dataset ingestion or label interpretation;
- authentication, authorization, signed URLs, retention or audit logging;
- handling of patient-linked or pseudonymous data;
- language that could be interpreted as a diagnostic or therapeutic claim.

A pull request must not remove or hide the `inconclusivo`/abstention path merely to improve apparent model coverage or product experience.

## Data and model contributions

Do not submit real clinical data through GitHub issues or pull requests. Dataset integrations must document provenance, license, permitted uses, label origin, patient-level grouping availability and redistribution constraints.

Model contributions must document intended use, training-data provenance at an appropriate level, evaluation design, versioning, limitations, subgroup analysis where feasible, and whether the weights may legally be redistributed. Use `docs/MODEL_CARD_TEMPLATE.md` as the starting point.

## Coding expectations

- Prefer explicit, testable behavior over hidden heuristics.
- Keep research and production concerns separated.
- Avoid logging request bodies, tokens, clinical identifiers or image content.
- Preserve auditability of model/version/threshold decisions.
- Add migrations rather than mutating database history.
- Do not add secrets or local environment files to Git.

## Reporting vulnerabilities

Do not disclose security vulnerabilities in public issues. Follow `SECURITY.md`.

## License of contributions

By submitting a contribution, you agree that your contribution may be distributed under the repository's Apache License 2.0 and that you have the right to submit it under those terms.

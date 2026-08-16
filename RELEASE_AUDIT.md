# Release Candidate Audit — v0.1.0-rc1

**Audit:** OSS-01H  
**Date:** 2026-08-16  
**Scope:** OralScan AI Community Edition repository snapshot  
**Maintainer:** G. C. LÉDA / Aggilli Intelligence

## Decision

**PASS WITH DOCUMENTED RESIDUAL CHECKS**

This snapshot is suitable to be frozen as `v0.1.0-rc1` for public-release preparation. The audit
does not constitute clinical validation, regulatory approval, penetration testing, a legal opinion
on third-party licenses, or authorization to redistribute any external clinical dataset.

## Automated and repository checks

- High-confidence secret scan: **no private keys, OpenAI keys, GitHub tokens, AWS access keys,
  JWT-shaped credentials, Supabase secret keys, or credential-bearing PostgreSQL URIs detected**.
- Restricted artifacts: **no clinical CSVs, database files, trained `.pt/.pth/.ckpt/.onnx`,
  serialized `.joblib/.pkl`, or raw/processed dataset directories detected**.
- Public sample image: `data/sample/placeholder.jpg` is an 800×600 RGB placeholder with **no EXIF
  metadata** detected.
- Test suite: **68/68 tests passed** in the release-audit environment.
- README relative links: validated during OSS-01G with no missing referenced files.
- Public license/governance: `LICENSE`, `NOTICE`, `CLINICAL_SAFETY.md`, `DATA_GOVERNANCE.md`,
  `MODEL_GOVERNANCE.md`, `GOVERNANCE.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` and
  `SECURITY.md` are present.
- `.gitignore`: hardened during OSS-01H to deny common private-key formats, local environment
  variants, serialized model artifacts, NumPy research arrays and tabular research datasets by
  default.

## Expected public configuration

The following are examples, not production credentials:

- `.env.example`
- `frontend/.env.example`
- local PostgreSQL credentials in `docker-compose.yml`
- `config/sri_lanka_dataset.example.json`

The Sri Lanka configuration contains public bibliographic metadata and an example import contract;
it does **not** contain the restricted dataset itself.

## Dataset boundary

The repository may contain software that supports an authorized restricted-dataset workflow.
That does not grant permission to redistribute, mirror, sublicense or publish the underlying
dataset. External dataset terms must be checked independently before each use.

## Dependency boundary

OSS-01F established tested dependency constraints and a compatibility bridge for the legacy
CatBoost/scikit-learn combination available in the audit environment. A clean-environment
installation using the published constraints should be executed in CI before the final `v0.1.0`
release.

Direct dependency metadata was inspected where available, but this audit is **not a complete
transitive software-composition legal review**. A dependency/SBOM and license scan should be part
of the public CI/release workflow.

## Pre-release residual checks

Before promoting `v0.1.0-rc1` to `v0.1.0`:

1. Run secret scanning on the **full Git history**, not only this ZIP snapshot.
2. Run a dependency vulnerability and license/SBOM scan in a clean CI environment.
3. Install dependencies from scratch using `requirements.txt` + `constraints-tested.txt` and run
   the full backend test suite.
4. Run frontend install, lint, build and tests from a clean Node environment.
5. Confirm repository visibility does not expose GitHub Actions secrets, environment secrets,
   deployment credentials or private issue attachments.
6. Confirm trademark/logo assets, if later added, have an explicit usage policy.
7. Do not add real patient images, direct identifiers, restricted datasets or model weights
   without the reviews required by the governance documents.

## Clinical boundary

Passing this release audit means the **software repository is prepared for an open-source release
candidate**. It does not mean that the software or any model is safe, effective, validated or
authorized for patient care.

See `CLINICAL_SAFETY.md`, `DATA_GOVERNANCE.md` and `MODEL_GOVERNANCE.md`.

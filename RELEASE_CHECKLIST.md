# Public Release Checklist

Use this checklist before promoting a release candidate to a public stable release.

## Repository

- [ ] Repository name, description and homepage are correct.
- [ ] Default branch is `main`.
- [ ] `LICENSE`, `NOTICE`, `README.md` and governance documents are present.
- [ ] Full Git history has been scanned for secrets and restricted data.
- [ ] No patient-identifiable information or restricted clinical images are present.
- [ ] No unapproved model weights, datasets or generated research artifacts are present.

## GitHub settings

- [ ] Enable GitHub secret scanning and push protection when available.
- [ ] Enable Dependabot alerts and security updates.
- [ ] Enable private vulnerability reporting.
- [ ] Enable CodeQL/code scanning.
- [ ] Enable the dependency graph.
- [ ] Require pull requests before merging into `main`.
- [ ] Require CI status checks before merging.
- [ ] Require conversation resolution before merging.
- [ ] Block force pushes and branch deletion on `main`.
- [ ] Review who has admin/bypass permissions.

## Backend

- [ ] Install from scratch using `requirements.txt` + `constraints-tested.txt`.
- [ ] `python -m compileall -q app scripts tests` passes.
- [ ] `pytest -q` passes.
- [ ] Database migrations apply on a clean PostgreSQL instance.

## Frontend

- [ ] `npm ci` succeeds from a clean environment.
- [ ] `npm run lint` passes.
- [ ] `npm test` passes.
- [ ] Production build contains no private API URLs, credentials or patient data.

## Security and dependencies

- [ ] CodeQL completes without unresolved high/critical findings.
- [ ] Dependency review is enabled for pull requests.
- [ ] Dependency/SBOM license review has been performed.
- [ ] High/critical dependency vulnerabilities are resolved or explicitly documented.
- [ ] Deployment secrets are stored only in the deployment platform/GitHub secrets.

## Models and datasets

- [ ] Model card matches every released model artifact.
- [ ] Dataset provenance and terms have been reviewed.
- [ ] No dataset is redistributed unless its license/access terms explicitly permit it.
- [ ] Patient-level splitting and evaluation rules remain enforced.
- [ ] `inconclusivo` remains a supported safety outcome.

## Clinical-safety boundary

- [ ] README still states that the Community Edition is not a diagnostic system.
- [ ] No release notes imply cancer diagnosis, validated sensitivity/specificity or clinical approval without evidence.
- [ ] `CLINICAL_SAFETY.md`, `DATA_GOVERNANCE.md` and `MODEL_GOVERNANCE.md` are current.

## Release

- [ ] Update `CHANGELOG.md`.
- [ ] Confirm version/tag.
- [ ] Create an annotated Git tag.
- [ ] Publish release notes with research-use and clinical-safety disclaimer.
- [ ] Record the release artifact SHA-256.

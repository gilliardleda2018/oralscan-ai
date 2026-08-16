# Governance — OralScan AI Community Edition

## Project stewardship

OralScan AI Community Edition is stewarded by **G. C. LÉDA / Aggilli Intelligence** as an open-source research project.

The project follows a maintainer-led governance model for its initial stage. The goal is to keep technical decisions transparent while applying additional review to changes that can affect clinical safety, privacy, security, data rights or scientific validity.

## Decision principles

Project decisions prioritize, in this order:

1. patient and participant safety;
2. privacy, security and lawful data handling;
3. scientific integrity and reproducibility;
4. transparent limitations and human oversight;
5. maintainability and interoperability;
6. community usefulness and developer experience.

Performance or convenience does not override the first four principles.

## Maintainer responsibilities

Maintainers are responsible for:

- reviewing and merging contributions;
- managing releases and versioning;
- enforcing clinical-safety and data-governance policies;
- triaging security reports;
- documenting material architecture and model changes;
- protecting the separation between public source code and restricted assets;
- ensuring that project communications do not overstate clinical evidence.

## Contribution decisions

Routine documentation, tests and non-safety-critical engineering changes may be accepted after normal review.

Changes affecting model behavior, triage thresholds, label semantics, dataset ingestion, authentication, authorization, auditability, retention, image access, clinical wording or safety controls require explicit maintainer approval.

Maintainers may request additional tests, evidence, threat analysis, dataset documentation, model cards or external expert review before accepting such changes.

## Research and clinical claims

No contributor or maintainer may use repository acceptance as evidence of clinical validation. Clinical claims require evidence appropriate to the intended use and applicable regulatory and ethical requirements.

The open-source project does not certify downstream models, datasets or deployments created by third parties.

## Releases

Public releases should include:

- semantic version or clearly documented release identifier;
- changelog of material behavior changes;
- test status;
- known limitations;
- model/data compatibility notes when applicable;
- security or migration notes when applicable.

A release containing an experimental model should identify the exact model version and provide or reference a model card.

## Open Core boundary

The Apache-2.0 repository may coexist with restricted or proprietary assets. Public availability of the Community Edition does not imply that patient data, third-party datasets, separately licensed model weights, hosted services, trademarks or future proprietary modules are open source.

See `NOTICE` and `DATA_GOVERNANCE.md` for the applicable boundaries.

## Evolution of governance

As external adoption and contribution increase, the project may introduce additional maintainers, domain reviewers, technical working groups or a more formal decision process. Material governance changes should be documented in this file and announced in release notes or project discussions.

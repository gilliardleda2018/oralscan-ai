# Model Governance — OralScan AI

## Purpose

This policy governs machine-learning, statistical, heuristic, and multimodal model components distributed with or connected to OralScan AI Community Edition.

OralScan AI is research infrastructure. A model being technically compatible with the platform does **not** make it clinically validated, medically approved, or suitable for autonomous diagnosis.

## Governance principles

1. **Human oversight** — model outputs support research and referral prioritization; they do not replace qualified professional assessment.
2. **Abstention by design** — `inconclusivo` is a legitimate safety outcome and must not be suppressed merely to increase coverage.
3. **Traceability** — every model used in an evaluation must expose a stable version and its relevant component versions.
4. **Provenance** — training/evaluation data origin, license, labeling basis, modality, and patient-level identity strategy must be documented.
5. **Patient-level separation** — train, calibration, validation, and test partitions must prevent patient leakage.
6. **Reproducibility** — training configuration, code revision, dependency environment, thresholds, metrics, and artifact hashes should be recoverable.
7. **Uncertainty and limitations** — known failure modes, missing evidence, unavailable components, and validation gaps must be visible.
8. **No metric-driven safety regression** — thresholds, abstention rules, or input-quality gates must not be weakened solely to improve headline metrics.
9. **External validation before care** — internal performance is insufficient to claim clinical validity or deploy for patient-care decisions.
10. **Data rights follow the data** — the Apache-2.0 license for project code does not grant rights to datasets, clinical images, labels, or restricted model assets.

## Model classes

### Public reference models
Models intentionally distributed to demonstrate contracts, integration, testing, and reproducibility. They must have a completed model card and must not imply clinical readiness.

### Experimental research models
Models trained for research evaluation. Publication of source code may be allowed, while weights can remain restricted depending on data provenance, licenses, consent, intellectual property, or safety review.

### Restricted model assets
Weights, checkpoints, embeddings, or artifacts whose redistribution is not authorized or whose release could violate dataset terms, privacy obligations, contractual restrictions, or project strategy. These assets must not be committed to the public repository.

## Required documentation for a releasable model

A model proposed for public release must document at minimum:

- model name and immutable version;
- owner/maintainer and approval status;
- intended purpose and prohibited uses;
- input/output contract and modality;
- training, calibration, validation, and test data provenance;
- patient-level split strategy;
- label source and reference standard;
- preprocessing and missing-data handling;
- threshold selection and abstention behavior;
- AUROC, AUPRC, sensitivity, specificity, PPV, NPV, Brier score when applicable;
- calibration assessment;
- subgroup evaluation where sample size permits responsible reporting;
- external validation status;
- known limitations and failure modes;
- dependency/code revision and artifact hash;
- licensing and redistribution status.

A blank or unknown field must be explicitly marked `not evaluated`, `not applicable`, or `not available`; it must not be silently omitted when material to interpretation.

## Change control

The following are safety-relevant changes and require explicit maintainer review:

- clinical features or feature weights;
- class definitions or triage categories;
- decision thresholds;
- image-quality gates;
- abstention/inconclusive behavior;
- training or calibration split logic;
- label definitions;
- model architecture or preprocessing;
- multimodal fusion logic;
- component-version compatibility rules;
- dataset inclusion/exclusion policy;
- claims about clinical performance or intended use.

A new behaviorally meaningful model must receive a new version. Published immutable artifacts must not be overwritten in place.

## Evaluation and promotion gates

The project distinguishes technical integration from evidence of clinical utility:

**Integration baseline** → API/contracts/tests work.

**Research candidate** → reproducible training and held-out patient-level evaluation are documented.

**Externally evaluated candidate** → evaluation on an independent population/site is documented.

**Clinical-use candidate** → requires appropriate prospective/clinical evidence, ethics and privacy governance, regulatory assessment where applicable, deployment monitoring, and qualified human oversight. Community Edition does not confer this status.

No model may skip a gate through wording, branding, or a version-number change.

## Multimodal fusion

Fusion models must record the exact versions of their clinical and visual components. A version mismatch must fail safely rather than silently combining incompatible scores. Missing component evidence must remain visible in the API response and audit record.

## Public repository rules

Do not commit:

- restricted clinical datasets or patient photographs;
- direct identifiers or reversible pseudonymization secrets;
- model artifacts whose redistribution rights are unclear;
- credentials, HMAC keys, JWT secrets, signed URLs, or private storage paths;
- evaluation reports that expose restricted patient-level records.

See `DATA_GOVERNANCE.md`, `CLINICAL_SAFETY.md`, and `SECURITY.md` for complementary requirements.

## Responsibility

The initial maintainer-led governance is held by **G. C. LÉDA / Aggilli Intelligence**. External clinical, scientific, security, and legal review should be added as the project moves beyond research infrastructure toward real-world validation.

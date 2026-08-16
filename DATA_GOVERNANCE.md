# Data Governance Policy

## Purpose

OralScan AI is designed so that open-source software can be developed without publishing patient data or restricted clinical assets. This policy defines the minimum data-governance boundary for the public repository.

## Public repository rule

**No identifiable or re-identifiable patient information, restricted clinical image, private dataset extract, production credential, or unauthorized third-party asset may be committed to the public repository.**

Code being open source does not make the data processed by that code open data.

## Data classification

### PUBLIC

Material may be committed when redistribution is clearly permitted and it contains no confidential or patient information. Examples include:

- source code licensed for public distribution;
- documentation;
- schemas and synthetic examples;
- deliberately created placeholder images;
- public dataset metadata and links where terms permit;
- tests using synthetic or non-sensitive fixtures.

### REVIEW BEFORE PUBLICATION

Material requires documented review before it can be committed or released. Examples include:

- model weights trained on external datasets;
- derived statistics or embeddings from restricted datasets;
- dataset adapters that may expose provider-specific confidential structure;
- screenshots from research or clinical environments;
- de-identified or pseudonymized research records;
- third-party sample images;
- generated datasets whose source material has restrictive terms.

Pseudonymized data is not automatically public or anonymous.

### RESTRICTED / PRIVATE

The following must remain outside the public repository unless a separate, explicit legal and governance decision authorizes release:

- names, CPF/national identifiers, phone numbers, addresses, emails, dates or other direct identifiers;
- patient photographs or oral lesion images obtained under restricted consent or dataset terms;
- clinical records linked to individuals;
- raw or processed restricted datasets;
- linkage keys and re-identification tables;
- HMAC secrets, encryption keys, JWT secrets, database passwords, API keys, signed URLs, service credentials, or `.env` files;
- production database dumps and storage buckets;
- private institutional agreements, DUAs, ethics documents containing confidential information;
- third-party assets whose redistribution rights are absent or unclear.

## Pseudonymization

Where pseudonymous identifiers are required for research processing:

- use a keyed construction such as HMAC when deterministic linkage is needed;
- store the secret outside source control and outside released datasets;
- never use a hard-coded fallback secret;
- separate linkage information from research data;
- document key rotation and access control for operational deployments;
- treat pseudonymous records as protected data unless a formal assessment establishes otherwise.

## Clinical images

Clinical photographs can remain sensitive even after metadata removal. Public release requires a separate assessment of consent, identifiability, license/ownership, ethics approval, intended purpose, and applicable privacy law. Removing a filename or EXIF metadata alone is not sufficient to establish anonymity or redistribution rights.

## Dataset intake

Before a dataset is used for training, validation, calibration, benchmarking, or demonstrations, record at minimum:

- dataset name and version;
- provider and source;
- modality;
- access mechanism;
- license and/or data-use agreement;
- allowed research and commercial purposes;
- redistribution and derivative-work terms;
- provenance and basis of labels;
- availability of patient-level identifiers for leakage-safe splitting;
- known population and acquisition limitations;
- ethics/consent constraints where applicable.

The project's dataset audit tooling should fail closed when rights or modality are incompatible with the requested purpose.

## Training artifacts and model weights

A model weight file is a separate release artifact from source code. Before publishing a trained model, document:

1. every dataset materially used for training or fine-tuning;
2. whether the relevant terms permit the intended model release and downstream use;
3. whether the artifact may expose or memorize sensitive training information;
4. model-card limitations and evaluation scope;
5. the license that applies specifically to the model artifact.

The repository's Apache License 2.0 must not be assumed to override dataset or model-asset restrictions.

## Data minimization

Collect only fields required by the approved research protocol or software test. Prefer pseudonymous case identifiers and separation of identifiable operational data from research features. The relational research database should not become a general-purpose patient record.

## Logging and observability

Logs must avoid raw clinical payloads, authorization headers, secrets, signed storage URLs, and image content. Production observability should use sanitized identifiers and the minimum metadata required for debugging and audit.

## Retention and deletion

Operational deployments must define retention periods for images, case data, audit logs, backups, and derived artifacts. Retention must be configurable where practical and aligned with consent, protocol, institutional requirements, and applicable law. Deletion workflows should account for backups and derived copies where required.

## Repository hygiene

Before every public release:

- scan the working tree and Git history for secrets;
- verify that `.env`, raw/processed/runtime data, model weights, database files, and private storage are ignored;
- inspect test fixtures and screenshots;
- confirm that no restricted data was previously committed and remains recoverable in Git history;
- review newly added dependencies, datasets, and model artifacts for license implications.

Deleting a sensitive file in a later commit does not remove it from Git history.

## Contributions

Contributors must use synthetic, public, or explicitly redistributable data in pull requests. Public issues and pull requests must not contain patient data, restricted screenshots, access tokens, private dataset samples, or confidential institutional material.

## Applicable law and institutional requirements

Deployers and researchers are responsible for identifying and complying with applicable privacy, research-ethics, health-data, cybersecurity, medical-device, contractual, and institutional requirements in their jurisdiction. For Brazilian deployments, this includes assessing obligations under the LGPD and applicable health/research governance; this policy is not a substitute for legal, ethics, or regulatory review.

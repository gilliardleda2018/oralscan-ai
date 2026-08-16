# Clinical Safety Policy

## Scope

OralScan AI is an open-source research infrastructure for responsible AI-assisted oral lesion screening research. The current Community Edition is intended for research, software development, technical validation, education, and evaluation of experimental workflows.

**OralScan AI does not provide a medical or dental diagnosis and is not approved for autonomous clinical use.** A software output must not be treated as confirmation or exclusion of cancer, potentially malignant disorders, or any other disease.

## Intended research role

The project is designed to investigate workflows that may help qualified teams:

- document structured clinical observations and lesion photographs;
- assess minimum technical image quality;
- study experimental risk or priority estimates;
- identify cases for earlier professional review or referral;
- preserve provenance, model version, contributing factors, uncertainty, and limitations for audit.

Definitive diagnosis and clinical management remain the responsibility of appropriately qualified healthcare professionals and may require direct examination, specialist assessment, biopsy, histopathology, or other investigations.

## Safety principles

### 1. No autonomous diagnosis

No model, score, category, explanation, or user-interface element may claim that OralScan AI has diagnosed or ruled out cancer or another condition unless a future version has separately satisfied all applicable scientific, ethical, regulatory, and clinical requirements for such a claim.

### 2. Human oversight

Research workflows must keep qualified professionals in the decision loop. Experimental output must not automatically replace referral, specialist review, biopsy, treatment, or other clinical decisions.

### 3. Abstention by design

`inconclusivo` is a first-class safety outcome. The system must be able to abstain when image quality, required data, model availability, model compatibility, or evidence is insufficient. Contributors must not suppress abstention merely to increase apparent model coverage.

### 4. Referral support, not replacement of care

The research objective is to explore support for screening, prioritization, and earlier referral. A low-suspicion experimental output must never be presented as a guarantee that a lesion is benign or as a reason to ignore persistent, worsening, or clinically concerning findings.

### 5. External validation before assisted-care claims

Performance measured on development or internal test data is insufficient for clinical claims. Any future assisted-care use requires appropriate external validation on representative populations and imaging conditions, along with ethics, governance, regulatory, and institutional review as applicable.

### 6. Traceability and reproducibility

Experimental predictions should retain, where applicable:

- model and artifact version;
- threshold or decision policy version;
- input-quality assessment;
- relevant contributing factors;
- uncertainty or abstention state;
- timestamp and audit identifiers;
- documented evaluation metrics and known limitations.

### 7. Patient-level evaluation

Training, validation, calibration, and test partitions must be separated by patient rather than by image whenever multiple observations from the same patient exist. Data leakage between evaluation partitions is a safety and validity defect.

### 8. Dataset provenance

Models must not be trained or evaluated on data without documented provenance, label origin, permitted purpose, access conditions, and redistribution/derivative rights. Dataset availability does not by itself imply permission for model training or commercial use.

### 9. Representative performance

Aggregate metrics can hide clinically important failures. Research reports should evaluate performance across relevant subgroups and acquisition conditions when the data and study design legitimately support such analysis. Unsupported conclusions must not be inferred from small subgroups.

### 10. Fail safely

When a dependency, model artifact, image, schema, or version contract is invalid, the preferred behavior is to reject, abstain, or fall back to a clearly identified non-diagnostic baseline rather than silently produce an unsupported score.

## Prohibited representations

Without separate evidence and authorization, project documentation, demonstrations, forks, or deployments should not state or imply that OralScan AI:

- diagnoses oral cancer;
- replaces dentists, physicians, oral medicine specialists, pathologists, or biopsy;
- is clinically validated merely because software tests pass;
- is a medical device approved by a regulator;
- guarantees safety from a `baixa_suspeicao` output;
- has validated performance on a population that was not actually studied.

## Research incidents and safety issues

Potential patient-safety defects, unsafe clinical claims, data leakage, privacy issues, model-version mismatches, or evaluation flaws should be treated as high-priority issues. Security vulnerabilities involving sensitive information should be reported through the private process described in `docs/SECURITY.md`, rather than disclosed with patient or confidential details in a public issue.

## Relationship to licensing

The Apache License 2.0 governs licensed source code and includes warranty and liability disclaimers. This clinical safety policy documents the project's intended research boundaries and responsible-use expectations; it does not convert research software into a clinically validated product or grant rights to restricted datasets, patient information, third-party model assets, or trademarks.

## Future clinical translation

A future clinically oriented edition, study, or deployment should establish a separate documented pathway covering intended use, clinical evidence, risk management, human factors, cybersecurity, privacy, post-deployment monitoring, applicable medical-device regulation, and institutional/ethics approvals.

# Model Card — OralScan AI Clinical Heuristic Baseline

## Model identification

- **Model:** Clinical Heuristic Baseline
- **Version:** `heuristic-baseline-0.1.0`
- **Project:** OralScan AI Community Edition
- **Maintainer:** G. C. LÉDA / Aggilli Intelligence
- **Status:** public reference / integration baseline
- **Clinical status:** not clinically validated; not approved for clinical use

## Purpose

This baseline exists to validate the OralScan AI data contract, API flow, audit trail, user interface, component-versioning behavior, and research workflow. It converts selected structured clinical fields into an experimental score used by the MVP's triage logic.

It is **not** a diagnostic model and must not be interpreted as an estimate of the probability that a patient has oral cancer.

## Intended uses

- software development and automated testing;
- research workflow prototyping;
- validation of API and persistence contracts;
- demonstration of explainable contributing-factor output;
- comparison infrastructure for future properly trained research models.

## Prohibited uses

- autonomous diagnosis or exclusion of malignancy;
- treatment recommendations;
- unsupervised direct-to-consumer decision making;
- substitution for oral examination, specialist assessment, biopsy, histopathology, or other clinically indicated procedures;
- claims of sensitivity, specificity, predictive value, calibration, or clinical utility based on this heuristic;
- deployment as a clinically validated medical model.

## Inputs

The baseline consumes structured fields represented by the project's `TriagePayload`, including selected patient characteristics, lesion characteristics, and reported risk factors. The current implementation includes deterministic contributions associated with fields such as age, previous head/neck cancer, immunosuppression, smoking exposure, alcohol-use category, lesion duration/location, induration, growth, bleeding, speech change, swallowing difficulty, and reported neck nodule.

These feature choices and numeric weights are **provisional software-research rules**, not validated clinical coefficients.

## Output

The model returns:

- a bounded numeric heuristic score;
- contributing-factor labels;
- a flag indicating missing critical clinical data.

Within the current MVP, missing critical clinical data causes the overall triage result to abstain as `inconclusivo`. When image quality is acceptable and critical clinical data are present, the service can use the heuristic score as a fallback decision component when validated visual/fusion components are unavailable.

The default clinical fallback threshold in the current service is `0.50`. This threshold is provisional and has **no established clinical operating characteristics**.

## Training data

**Not applicable.** This baseline is deterministic and was not fitted to a patient dataset.

No claim about model performance should be inferred from the clinical plausibility of individual factors.

## Evaluation data

No clinical validation dataset is associated with this heuristic baseline.

Automated software tests evaluate behavior and contracts; they do not constitute medical validation.

## Performance

Clinical performance metrics are intentionally not reported because the baseline has not undergone clinical validation.

- AUROC: **not evaluated**
- AUPRC: **not evaluated**
- Sensitivity: **not evaluated**
- Specificity: **not evaluated**
- PPV: **not evaluated**
- NPV: **not evaluated**
- Brier score: **not evaluated**
- Calibration: **not evaluated**

## Subgroup performance

**Not evaluated.** No fairness, demographic parity, subgroup calibration, or differential-error claim is made for this baseline.

## External validation

**None.** External validation is required before any model can be considered for an assistive clinical workflow.

## Abstention and missing evidence

The system treats insufficient evidence as a safety condition. Critical missing clinical information can prevent a clinical score from being used, and failed image-quality checks can prevent visual inference. The triage layer supports the explicit `inconclusivo` category rather than forcing a definitive category.

## Known limitations

- deterministic weights are not learned or clinically calibrated;
- the numeric score is not a disease probability;
- interactions among factors are simplified;
- data-entry error and self-reported risk factors can affect output;
- population, geography, prevalence, device, image-acquisition conditions, and referral pathways have not been externally validated for this baseline;
- the baseline cannot establish or exclude malignancy;
- future trained models may have entirely different behavior and must receive separate model cards and versions.

## Safety controls around the baseline

- explicit non-diagnostic language in API/UI documentation;
- `inconclusivo` as a first-class outcome;
- image-quality gating before visual inference;
- component availability and limitations returned to the caller;
- model/component versions included in responses and audit records;
- fusion compatibility checks prevent silent use of mismatched component versions.

## Reproducibility

The source implementation is `app/models/clinical_baseline.py`. The immutable behavioral identifier is `heuristic-baseline-0.1.0`. Changes to features, weights, missing-data rules, or decision behavior require review under `MODEL_GOVERNANCE.md` and a new model version when behavior changes materially.

## Licensing and data rights

The public project code is distributed under Apache License 2.0 as described in `LICENSE`. That license does not grant rights to third-party datasets, patient images, restricted labels, or separately governed model assets.

## Approval

This model card documents the baseline for research/software purposes. It is **not an approval for clinical use**.

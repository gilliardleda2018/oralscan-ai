## Summary

Describe what changed and why.

## Change type

- [ ] Documentation only
- [ ] Test-only change
- [ ] Backend/API
- [ ] Frontend
- [ ] Data or dataset tooling
- [ ] Model/training/fusion
- [ ] Security/privacy
- [ ] Clinical wording or triage behavior
- [ ] Infrastructure/deployment

## Validation

- [ ] `pytest -q` passes
- [ ] Frontend lint/build/tests pass when frontend code changed
- [ ] No secrets, patient data, restricted images or unapproved model artifacts were added
- [ ] Documentation was updated when contracts or behavior changed

## Safety-sensitive changes

Check all that apply:

- [ ] Changes triage categories, thresholds or `inconclusivo`
- [ ] Changes model outputs, training, calibration or fusion
- [ ] Changes dataset eligibility, provenance or labeling
- [ ] Changes authentication, authorization, retention or image handling
- [ ] Changes clinical/safety wording

If any box above is checked, explain the risk, evidence and rollback plan:

<!-- Required for safety-sensitive changes. -->

## Data provenance

If this PR adds or changes any data source, provide its origin, license/access terms, label
provenance, patient-level identifier availability and permitted use. Do not attach restricted
clinical data to the PR.

## Release impact

Does this change require a model-card, changelog, migration, API-version or deployment update?

# Dependency policy

OralScan AI keeps bounded dependency ranges in `requirements.txt` and a small
recommended compatibility baseline in `constraints-tested.txt` for the machine-learning
stack most likely to be affected by cross-library API changes.

## Recommended installation

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt -c constraints-tested.txt
pytest -q
```

## Recommended ML pair

The OSS-01F recommended compatibility baseline is:

- scikit-learn 1.8.0
- CatBoost 1.2.10

CatBoost 1.2.9 introduced `__sklearn_tags__` support required by scikit-learn
1.8+. OralScan therefore requires CatBoost >=1.2.9 whenever scikit-learn 1.8
is used.

## Legacy environment bridge

`app/ml/clinical_training.py` contains a narrow compatibility subclass for
already-created research environments that still contain CatBoost 1.2.8 with
scikit-learn 1.8. It only supplies the scikit-learn estimator inheritance/tags
contract; it does not alter CatBoost fitting, scoring, parameters, or model
predictions. New installations should use the supported versions above.

## Upgrade rule

Do not widen ML dependency ranges or change the tested constraints without:

1. running the complete test suite in CI and the target deployment image;
2. training both clinical baselines;
3. loading the produced artifacts and checking inference;
4. documenting the version change in `CHANGELOG.md`;
5. reviewing any serialization or numerical-compatibility impact.

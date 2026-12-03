"""Train and compare risk classifiers on SYNTHETIC data.

Honest caveat: labels come from rules (label_rule), so models learn those rules.
Usefulness is checked on independently hand-written cases, but this is a prototype,
not evidence of real-world accuracy.

Run:  python -m ml_engine.risk_prediction.train
"""
import json, time
from pathlib import Path
import numpy as np, pandas as pd, joblib
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score

FEATS = ["pii_count", "direct_identifier_count", "quasi_identifier_count",
         "identifying_combinations", "direct_identifier_present"]
CLASSES = ["Low", "Moderate", "High", "Critical"]
OUT = Path(__file__).resolve().parents[1] / "trained_models"


def label_rule(direct, quasi, combos):
    s = direct * 3 + quasi * 1.5 + combos * 3
    return 0 if s < 3 else 1 if s < 6 else 2 if s < 10 else 3


def _row(d, q, c, noise=0):
    return [d + q + noise, d, q, c, int(d > 0)]


def make_data(n=4000, seed=7):
    r = np.random.default_rng(seed)
    d, q, c, noise = r.integers(0, 6, n), r.integers(0, 8, n), r.integers(0, 4, n), r.integers(0, 4, n)
    df = pd.DataFrame([_row(a, b, e, z) for a, b, e, z in zip(d, q, c, noise)], columns=FEATS)
    df["label"] = [label_rule(a, b, e) for a, b, e in zip(d, q, c)]
    return df


# (direct, quasi, combos) -> expected class, written by hand, NOT from the generator.
INDEPENDENT_CASES = [((0, 0, 0), 0), ((0, 1, 0), 0), ((1, 0, 0), 1), ((0, 4, 0), 1),
                     ((1, 3, 1), 2), ((2, 2, 1), 3), ((3, 4, 2), 3), ((1, 2, 0), 1)]


def main():
    df = make_data()
    train, test = train_test_split(df, test_size=0.2, stratify=df.label, random_state=1)
    train, val = train_test_split(train, test_size=0.25, stratify=train.label, random_state=1)
    models = {"logreg": LogisticRegression(max_iter=2000),
              "random_forest": RandomForestClassifier(200, random_state=1),
              "grad_boost": GradientBoostingClassifier(random_state=1)}
    val_f1 = {}
    for name, m in models.items():
        m.fit(train[FEATS], train.label)
        val_f1[name] = float(f1_score(val.label, m.predict(val[FEATS]), average="macro"))
    best = max(val_f1, key=val_f1.get)
    m = models[best]
    t0 = time.perf_counter(); pred = m.predict(test[FEATS])
    ms = (time.perf_counter() - t0) / len(test) * 1000
    ind_X = pd.DataFrame([_row(*c) for c, _ in INDEPENDENT_CASES], columns=FEATS)
    ind_acc = float(np.mean(m.predict(ind_X) == np.array([y for _, y in INDEPENDENT_CASES])))
    report = {"validation_macro_f1": val_f1, "selected": best,
              "test_report": classification_report(test.label, pred, target_names=CLASSES, output_dict=True),
              "test_confusion_matrix": confusion_matrix(test.label, pred).tolist(),
              "inference_ms_per_row": round(ms, 5), "independent_case_accuracy": ind_acc,
              "note": "Synthetic, rule-labelled data. Results reflect rule learning, not real-world performance."}
    OUT.mkdir(exist_ok=True)
    joblib.dump({"model": m, "features": FEATS, "classes": CLASSES}, OUT / "risk_model.joblib")
    (OUT / "training_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in ("validation_macro_f1", "selected", "independent_case_accuracy", "inference_ms_per_row")}, indent=2))


if __name__ == "__main__":
    main()

"""Train, evaluate and save the model (rules in decisions 023, 031 and 046).

Run with: python -m training.train   (trains model v3 on all three sources)
"""
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline

from app.preprocessor import clean_text
from training.data import SOURCES, load_combined, load_dataset, remove_conflicts_and_duplicates

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_VERSION = "v3"
ORIGINAL_SOURCE = "mishra_2022"
SEED = 42
C_VALUES = [0.1, 1, 10, 100]
LABELS = ["ham", "spam", "smishing"]


def prepare_data(data):
    """Clean every message, then remove the repeats and conflicts that cleaning creates."""
    cleaned = data.assign(text=data["text"].map(clean_text))
    return remove_conflicts_and_duplicates(cleaned)


def split_data(data):
    """Return a repeatable, stratified 80/20 split as (train, test)."""
    return train_test_split(data, test_size=0.2, stratify=data["label"], random_state=SEED)


def prepare_combined(combined):
    """Clean every message, then remove conflicts and repeats across all sources.

    A message with different labels in different places is removed everywhere; a repeat
    keeps its first copy, in SOURCES order (decision 046).
    """
    cleaned = combined.assign(text=combined["text"].map(clean_text))
    labels_per_text = cleaned.groupby("text")["label"].transform("nunique")
    cleaned = cleaned[labels_per_text == 1]
    return cleaned.drop_duplicates(subset="text", keep="first").reset_index(drop=True)


def original_test_texts():
    """The cleaned messages in v1's test set, so they stay unseen by both models (decision 046)."""
    _, test = split_data(prepare_data(load_dataset()))
    return set(test["text"])


def split_combined(prepared, held_out_texts):
    """Return (train, test): the original source keeps v1's split; the new sources are split 80/20.

    The new sources are stratified by label and source, with the same seed.
    """
    original = prepared[prepared["source"] == ORIGINAL_SOURCE]
    in_test = original["text"].isin(held_out_texts)
    new = prepared[prepared["source"] != ORIGINAL_SOURCE]
    new_train, new_test = train_test_split(
        new, test_size=0.2, stratify=new["label"] + "|" + new["source"], random_state=SEED
    )
    train = pd.concat([original[~in_test], new_train]).reset_index(drop=True)
    test = pd.concat([original[in_test], new_test]).reset_index(drop=True)
    return train, test


def build_model(c):
    """Return an untrained TF-IDF + class-weighted logistic regression pipeline."""
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        LogisticRegression(class_weight="balanced", C=c, max_iter=2000),
    )


def cross_validate(train, c):
    """Return a prediction for each training message from a model that didn't learn from it."""
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    return cross_val_predict(build_model(c), train["text"], train["label"], cv=folds)


def choose_c(train):
    """Return the C with the highest macro F1, plus the score for each C tried."""
    scores = {
        c: f1_score(train["label"], cross_validate(train, c), average="macro")
        for c in C_VALUES
    }
    return max(scores, key=scores.get), scores


def compute_metrics(true_labels, predicted_labels):
    """Return the scores we report. "Caught" means spam or smishing not rated ham."""
    true_labels = list(true_labels)
    predicted_labels = list(predicted_labels)
    genuine = [p for t, p in zip(true_labels, predicted_labels) if t == "ham"]
    unwanted = [p for t, p in zip(true_labels, predicted_labels) if t != "ham"]
    report = classification_report(
        true_labels, predicted_labels, labels=LABELS, output_dict=True, zero_division=0
    )
    # A source may have no genuine (or no unwanted) messages, so a rate can be undefined.
    return {
        "messages": len(true_labels),
        "scam_vs_safe_recall": sum(p != "ham" for p in unwanted) / len(unwanted) if unwanted else None,
        "false_alarm_rate": sum(p != "ham" for p in genuine) / len(genuine) if genuine else None,
        "macro_f1": f1_score(true_labels, predicted_labels, labels=LABELS, average="macro"),
        "accuracy": accuracy_score(true_labels, predicted_labels),
        "per_class": {label: report[label] for label in LABELS},
        "confusion_matrix": {
            "labels": LABELS,
            "rows_true_columns_predicted": confusion_matrix(
                true_labels, predicted_labels, labels=LABELS
            ).tolist(),
        },
    }


def train_and_evaluate(data):
    """Run the full pipeline on a loaded dataset. Returns (model, metrics)."""
    prepared = prepare_data(data)
    train, test = split_data(prepared)

    best_c, c_scores = choose_c(train)
    model = build_model(best_c).fit(train["text"], train["label"])

    metrics = {
        "model_version": MODEL_VERSION,
        "scikit_learn_version": sklearn.__version__,
        "messages": {"total": len(prepared), "train": len(train), "test": len(test)},
        "c": best_c,
        "cross_validation_macro_f1_by_c": {str(c): score for c, score in c_scores.items()},
        "cross_validation": compute_metrics(train["label"], cross_validate(train, best_c)),
        "test": compute_metrics(test["label"], model.predict(test["text"])),
    }
    return model, metrics


def metrics_by_source(test, predicted):
    """Test metrics overall and for each source, so modern sources can be judged separately."""
    test = test.assign(predicted=list(predicted))
    by_source = {
        source: compute_metrics(group["label"], group["predicted"])
        for source, group in test.groupby("source")
    }
    return {"all": compute_metrics(test["label"], test["predicted"]), **by_source}


def train_combined(combined, held_out_texts):
    """Train on all sources (decision 046). Returns (model, metrics)."""
    prepared = prepare_combined(combined)
    train, test = split_combined(prepared, held_out_texts)

    best_c, c_scores = choose_c(train)
    model = build_model(best_c).fit(train["text"], train["label"])

    count = lambda frame: {s: int((frame["source"] == s).sum()) for s in SOURCES}
    metrics = {
        "model_version": MODEL_VERSION,
        "scikit_learn_version": sklearn.__version__,
        "messages": {
            "loaded": count(combined),
            "after_cleaning": count(prepared),
            "train": count(train),
            "test": count(test),
        },
        "c": best_c,
        "cross_validation_macro_f1_by_c": {str(c): score for c, score in c_scores.items()},
        "cross_validation": compute_metrics(train["label"], cross_validate(train, best_c)),
        "test": metrics_by_source(test, model.predict(test["text"])),
    }
    return model, metrics


def save_model(model, metrics, directory=MODELS_DIR, version=MODEL_VERSION):
    """Write the model, metrics and checksum files. Returns their paths."""
    directory = Path(directory)
    model_path = directory / f"model_{version}.joblib"
    metrics_path = directory / f"model_{version}_metrics.json"
    checksum_path = directory / f"model_{version}.sha256"
    joblib.dump(model, model_path)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    checksum_path.write_text(hashlib.sha256(model_path.read_bytes()).hexdigest(), encoding="utf-8")
    return model_path, metrics_path, checksum_path


def main():
    model, metrics = train_combined(load_combined(), original_test_texts())
    save_model(model, metrics)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()

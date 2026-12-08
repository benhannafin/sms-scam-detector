"""Stage 3 tests: training, evaluating and saving the model."""
import hashlib
import json

import joblib
import pandas as pd
import pytest

from app.classifier import Classifier, load_model
from training.train import (
    C_VALUES,
    MODEL_VERSION,
    choose_c,
    compute_metrics,
    prepare_data,
    save_model,
    split_data,
    train_combined,
)

TEMPLATES = {
    "ham": "see you at lunch later today friend number{}",
    "spam": "free ringtone club offer text now tune{}",
    "smishing": "urgent your account is locked verify now case{}",
}


@pytest.fixture
def made_up_data():
    rows = [
        (label, template.format(i))
        for label, template in TEMPLATES.items()
        for i in range(40)
    ]
    return pd.DataFrame(rows, columns=["label", "text"])


@pytest.fixture
def trained(made_up_data):
    """A model and metrics from the real training pipeline, on made-up data from all three sources."""
    source = {"ham": "genuine_modern", "spam": "smishtank_2024", "smishing": "smishtank_2024"}
    combined = made_up_data.assign(source=made_up_data["label"].map(source))
    # A few Mishra messages too, with one kept back as if it were in v1's test set.
    mishra = pd.DataFrame({
        "label": ["ham", "spam", "smishing"] * 4,
        "text": [f"mishra {label} message {i}" for i in range(4) for label in ("ham", "spam", "smishing")],
        "source": "mishra_2022",
    })
    combined = pd.concat([mishra, combined], ignore_index=True)
    return train_combined(combined, held_out_texts={"mishra ham message 0"})


def test_prepare_data_cleans_the_text():
    data = pd.DataFrame({"label": ["spam"], "text": ["WIN £500 NOW"]})
    assert prepare_data(data)["text"].tolist() == ["win moneytoken now"]


def test_prepare_data_removes_repeats_created_by_cleaning():
    data = pd.DataFrame({
        "label": ["smishing", "smishing"],
        "text": ["Call 08000930705 now", "Call 08000839402 now"],
    })
    assert prepare_data(data)["text"].tolist() == ["call phonetoken now"]


def test_prepare_data_removes_conflicts_created_by_cleaning():
    data = pd.DataFrame({
        "label": ["spam", "smishing", "ham"],
        "text": ["Win £5 now", "Win £10 now", "See you soon"],
    })
    assert prepare_data(data)["text"].tolist() == ["see you soon"]


def test_split_is_repeatable(made_up_data):
    first_train, first_test = split_data(made_up_data)
    second_train, second_test = split_data(made_up_data)
    assert first_train["text"].tolist() == second_train["text"].tolist()
    assert first_test["text"].tolist() == second_test["text"].tolist()


def test_split_is_80_20_and_keeps_the_class_mix(made_up_data):
    train, test = split_data(made_up_data)
    assert (len(train), len(test)) == (96, 24)
    assert test["label"].value_counts().to_dict() == {"ham": 8, "spam": 8, "smishing": 8}


def test_no_message_is_in_both_sets(made_up_data):
    train, test = split_data(made_up_data)
    assert set(train["text"]).isdisjoint(test["text"])


def test_metrics_on_a_worked_example():
    true = ["ham", "ham", "ham", "ham", "spam", "spam", "smishing", "smishing"]
    predicted = ["ham", "ham", "ham", "spam", "spam", "ham", "spam", "smishing"]
    metrics = compute_metrics(true, predicted)

    assert metrics["scam_vs_safe_recall"] == 3 / 4
    assert metrics["false_alarm_rate"] == 1 / 4
    assert metrics["accuracy"] == 5 / 8
    assert metrics["per_class"]["smishing"]["recall"] == 1 / 2
    assert metrics["confusion_matrix"]["rows_true_columns_predicted"] == [
        [3, 1, 0],
        [1, 1, 0],
        [0, 1, 1],
    ]


def test_choose_c_returns_the_best_of_the_values_tried(made_up_data):
    train, _ = split_data(made_up_data)
    best, scores = choose_c(train)
    assert list(scores) == C_VALUES
    assert scores[best] == max(scores.values())


def test_saved_model_loads_and_gives_the_same_probabilities(trained, tmp_path):
    model, metrics = trained
    model_path, _, _ = save_model(model, metrics, tmp_path)

    message = ["your account is locked"]
    loaded = joblib.load(model_path)
    assert loaded.predict_proba(message).tolist() == model.predict_proba(message).tolist()


def test_saved_checksum_matches_and_load_model_accepts_it(trained, tmp_path):
    model, metrics = trained
    model_path, _, checksum_path = save_model(model, metrics, tmp_path)

    expected = hashlib.sha256(model_path.read_bytes()).hexdigest()
    assert checksum_path.read_text(encoding="utf-8") == expected
    assert isinstance(load_model(MODEL_VERSION, tmp_path), Classifier)


def test_metrics_file_contains_no_message_text(trained, made_up_data, tmp_path):
    model, metrics = trained
    _, metrics_path, _ = save_model(model, metrics, tmp_path)

    saved = metrics_path.read_text(encoding="utf-8")
    assert json.loads(saved)["model_version"] == MODEL_VERSION
    for message in made_up_data["text"]:
        assert message not in saved


# ---------- Combined training (Stage 12b, decision 046) ----------

from training.train import metrics_by_source, prepare_combined, split_combined  # noqa: E402


def test_prepare_combined_removes_conflicts_across_sources():
    combined = pd.DataFrame({
        "label": ["spam", "smishing", "ham"],
        "text": ["Win £5 now", "Win £10 now", "See you soon"],
        "source": ["mishra_2022", "smishtank_2024", "genuine_modern"],
    })
    assert prepare_combined(combined)["text"].tolist() == ["see you soon"]


def test_prepare_combined_keeps_the_first_copy_of_a_repeat():
    combined = pd.DataFrame({
        "label": ["smishing", "smishing"],
        "text": ["Call 08000930705 now", "Call 08000839402 now"],
        "source": ["mishra_2022", "smishtank_2024"],
    })
    assert prepare_combined(combined)[["text", "source"]].values.tolist() == [["call phonetoken now", "mishra_2022"]]


def test_split_combined_keeps_the_original_test_messages_out_of_training():
    rows = [(f"ham{i}", "ham", "mishra_2022") for i in range(10)]
    rows += [(f"new scam {i}", "smishing", "smishtank_2024") for i in range(20)]
    rows += [(f"new ham {i}", "ham", "genuine_modern") for i in range(20)]
    prepared = pd.DataFrame(rows, columns=["text", "label", "source"])
    held_out = {"ham1", "ham2"}
    train, test = split_combined(prepared, held_out)
    assert held_out <= set(test["text"]) and not held_out & set(train["text"])
    assert set(train["text"]).isdisjoint(test["text"])
    new_test = test[test["source"] != "mishra_2022"]
    assert new_test["source"].value_counts().to_dict() == {"smishtank_2024": 4, "genuine_modern": 4}


def test_metrics_by_source_handles_sources_with_one_kind_of_message():
    test = pd.DataFrame({"label": ["smishing", "ham"], "source": ["smishtank_2024", "genuine_modern"]})
    metrics = metrics_by_source(test, ["smishing", "spam"])
    assert metrics["smishtank_2024"]["false_alarm_rate"] is None
    assert metrics["genuine_modern"]["scam_vs_safe_recall"] is None
    assert metrics["genuine_modern"]["false_alarm_rate"] == 1.0
    assert metrics["all"]["messages"] == 2


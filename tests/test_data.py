"""Stage 1 tests: loading and cleaning the dataset."""
import pandas as pd
import pytest

from training.data import load_dataset


def write_csv(tmp_path, rows):
    """Write (LABEL, TEXT) rows to a temporary CSV with the real file's columns."""
    path = tmp_path / "messages.csv"
    frame = pd.DataFrame(rows, columns=["LABEL", "TEXT"])
    frame["URL"] = "No"
    frame["EMAIL"] = "No"
    frame["PHONE"] = "No"
    frame.to_csv(path, index=False, encoding="utf-8")
    return path


def test_pound_sign_is_read_correctly(tmp_path):
    data = load_dataset(write_csv(tmp_path, [("spam", "Win £200 now")]))
    assert data["text"].tolist() == ["Win £200 now"]


def test_only_label_and_text_are_returned(tmp_path):
    data = load_dataset(write_csv(tmp_path, [("ham", "See you soon")]))
    assert list(data.columns) == ["label", "text"]


def test_whitespace_is_trimmed(tmp_path):
    data = load_dataset(write_csv(tmp_path, [(" ham ", "\tSee you soon  ")]))
    assert data.to_dict("records") == [{"label": "ham", "text": "See you soon"}]


def test_label_spelling_is_normalised(tmp_path):
    rows = [("Spam", "Message one"), ("Smishing", "Message two"), ("ham", "Message three")]
    data = load_dataset(write_csv(tmp_path, rows))
    assert data["label"].tolist() == ["spam", "smishing", "ham"]


def test_duplicates_become_one_row(tmp_path):
    rows = [("ham", "See you soon"), ("ham", "See you soon")]
    data = load_dataset(write_csv(tmp_path, rows))
    assert data["text"].tolist() == ["See you soon"]


def test_duplicates_differing_by_a_leading_tab_become_one_row(tmp_path):
    rows = [("spam", "Win a prize"), ("spam", "\tWin a prize")]
    data = load_dataset(write_csv(tmp_path, rows))
    assert data["text"].tolist() == ["Win a prize"]


def test_conflicting_messages_are_removed_completely(tmp_path):
    rows = [("spam", "Win a prize"), ("smishing", "Win a prize"), ("ham", "See you soon")]
    data = load_dataset(write_csv(tmp_path, rows))
    assert data["text"].tolist() == ["See you soon"]


def test_conflicts_hidden_by_a_leading_tab_are_removed_completely(tmp_path):
    rows = [("spam", "Win a prize"), ("smishing", "\tWin a prize"), ("ham", "See you soon")]
    data = load_dataset(write_csv(tmp_path, rows))
    assert data["text"].tolist() == ["See you soon"]


def test_conflicting_message_with_repeated_label_is_removed_completely(tmp_path):
    rows = [("spam", "Win a prize"), ("spam", "Win a prize"), ("smishing", "Win a prize")]
    data = load_dataset(write_csv(tmp_path, rows))
    assert data.empty


def test_unrecognised_label_raises_a_clear_error(tmp_path):
    path = write_csv(tmp_path, [("smishng", "Win a prize")])
    with pytest.raises(ValueError, match="smishng"):
        load_dataset(path)


def test_real_dataset_gives_expected_counts():
    data = load_dataset()
    assert len(data) == 5797
    assert data["label"].value_counts().to_dict() == {"ham": 4834, "smishing": 528, "spam": 435}


# ---------- Modern sources (Stage 12b, decision 046) ----------

from training.data import (  # noqa: E402
    GENUINE_MODERN_PATH,
    SMISHTANK_PATH,
    load_combined,
    load_genuine_modern,
    load_smishtank,
    read_mixed_encoding,
)

needs_smishtank = pytest.mark.skipif(
    not SMISHTANK_PATH.exists(), reason="Smishtank file not present (kept out of the repo, decision 046)"
)


def write_smishtank(tmp_path, rows, encoding_per_row=None):
    """Write a small Smishtank-shaped file; each row can use its own encoding, like the real file."""
    lines = ['messageid,MainText,"Message Categories"'.encode("utf-8")]
    for i, (text, category) in enumerate(rows):
        encoding = (encoding_per_row or {}).get(i, "utf-8")
        lines.append(f'{i},"{text}","{category}"'.encode(encoding))
    path = tmp_path / "smishtank.csv"
    path.write_bytes(b"\n".join(lines))
    return path


def test_mixed_encoding_keeps_cp1252_and_utf8_characters(tmp_path):
    path = write_smishtank(
        tmp_path,
        [("Pay £2 now – it’s urgent", "Delivery"), ("Quick survey 🎁 win", "Prize/Contest")],
        encoding_per_row={0: "cp1252"},
    )
    text = read_mixed_encoding(path)
    assert "Pay £2 now – it’s urgent" in text
    assert "Quick survey 🎁 win" in text


def test_smishtank_advertisement_categories_are_spam(tmp_path):
    rows = [
        ("Big sale this weekend", "Advertisement"),
        ("Earn 500 a day from home", "Job Advertisement"),
        ("Your parcel is held", "Delivery"),
        ("Your account is locked", "Account Alert"),
    ]
    data = load_smishtank(write_smishtank(tmp_path, rows))
    assert dict(zip(data["text"], data["label"])) == {
        "Big sale this weekend": "spam",
        "Earn 500 a day from home": "spam",
        "Your parcel is held": "smishing",
        "Your account is locked": "smishing",
    }


def test_smishtank_drops_empty_and_repeated_messages(tmp_path):
    rows = [("Your parcel is held", "Delivery"), ("Your parcel is held", "Delivery"), ("", "Other")]
    assert load_smishtank(write_smishtank(tmp_path, rows))["text"].tolist() == ["Your parcel is held"]


def test_smishtank_returns_the_same_shape_as_load_dataset(tmp_path):
    data = load_smishtank(write_smishtank(tmp_path, [("Your parcel is held", "Delivery")]))
    assert list(data.columns) == ["label", "text"]


def test_genuine_modern_texts_are_all_ham():
    data = load_genuine_modern()
    assert list(data.columns) == ["label", "text"]
    assert set(data["label"]) == {"ham"}
    assert len(data) == 150


def test_genuine_modern_refuses_a_non_ham_label(tmp_path):
    path = tmp_path / "genuine.csv"
    pd.DataFrame({"id": [1], "text": ["Win now"], "label": ["spam"], "category": ["x"], "origin": ["made_up"]}).to_csv(
        path, index=False
    )
    with pytest.raises(ValueError, match="all be ham"):
        load_genuine_modern(path)


def test_genuine_modern_file_is_in_the_repo():
    # Made up for this project (decision 025), so unlike Smishtank it's committed.
    assert GENUINE_MODERN_PATH.exists()


@needs_smishtank
def test_real_smishtank_counts():
    data = load_smishtank()
    assert len(data) == 1055
    assert data["label"].value_counts().to_dict() == {"smishing": 773, "spam": 282}


@needs_smishtank
def test_combined_has_every_source_in_order():
    combined = load_combined()
    assert list(combined.columns) == ["label", "text", "source"]
    assert combined["source"].drop_duplicates().tolist() == ["mishra_2022", "smishtank_2024", "genuine_modern"]
    assert combined["source"].value_counts().to_dict() == {
        "mishra_2022": 5797, "smishtank_2024": 1055, "genuine_modern": 150,
    }

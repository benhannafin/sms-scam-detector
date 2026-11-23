"""Load the SMS datasets and clean them for training (rules in decisions 029 and 046)."""
import io
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATASET_PATH = DATA_DIR / "sms_phishing_dataset.csv"
SMISHTANK_PATH = DATA_DIR / "smishtank_2024.csv"
GENUINE_MODERN_PATH = DATA_DIR / "genuine_modern.csv"
LABELS = {"ham", "spam", "smishing"}

# The order sources are combined in: when the same message appears twice, the first copy is kept.
SOURCES = ["mishra_2022", "smishtank_2024", "genuine_modern"]


def load_dataset(path=DATASET_PATH):
    """Return the cleaned dataset as a DataFrame with columns `label` and `text`."""
    raw = pd.read_csv(path, encoding="utf-8", usecols=["LABEL", "TEXT"])
    data = pd.DataFrame({
        "label": raw["LABEL"].str.strip().str.lower(),
        "text": raw["TEXT"].str.strip(),
    })

    unknown = data.loc[~data["label"].isin(LABELS), "label"].unique().tolist()
    if unknown:
        raise ValueError(f"Unrecognised labels in dataset: {unknown}")

    return remove_conflicts_and_duplicates(data)


def read_mixed_encoding(path):
    """Return a file's text, decoding each line as UTF-8 if valid, otherwise as cp1252.

    The Smishtank file is mostly cp1252 but contains some UTF-8 emoji (decision 046).
    """
    lines = []
    for line in Path(path).read_bytes().split(b"\n"):
        try:
            lines.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            lines.append(line.decode("cp1252", errors="replace"))
    return "\n".join(lines)


def load_smishtank(path=SMISHTANK_PATH):
    """Return the Smishtank texts with columns `label` and `text`.

    Categories containing "Advertisement" (including "Job Advertisement") are spam;
    every other row is smishing (developer's rule, decision 046).
    """
    raw = pd.read_csv(io.StringIO(read_mixed_encoding(path)), usecols=["MainText", "Message Categories"])
    category = raw["Message Categories"].fillna("").astype(str).str.strip()
    data = pd.DataFrame({
        "label": np.where(category.str.contains("Advertisement"), "spam", "smishing"),
        "text": raw["MainText"].fillna("").astype(str).str.strip(),
    })
    return remove_conflicts_and_duplicates(data[data["text"] != ""])


def load_genuine_modern(path=GENUINE_MODERN_PATH):
    """Return the made-up modern genuine texts (decision 025) with columns `label` and `text`."""
    raw = pd.read_csv(path, encoding="utf-8", usecols=["text", "label"])
    data = pd.DataFrame({"label": raw["label"].str.strip(), "text": raw["text"].str.strip()})
    if set(data["label"]) != {"ham"}:
        raise ValueError(f"Genuine texts must all be ham, found: {sorted(set(data['label']))}")
    return remove_conflicts_and_duplicates(data)


def load_combined():
    """Return all three sources with columns `label`, `text` and `source`, in SOURCES order."""
    loaders = {
        "mishra_2022": load_dataset,
        "smishtank_2024": load_smishtank,
        "genuine_modern": load_genuine_modern,
    }
    return pd.concat(
        [loaders[source]().assign(source=source) for source in SOURCES], ignore_index=True
    )


def remove_conflicts_and_duplicates(data):
    """Remove every copy of a message with conflicting labels, then repeated rows."""
    # Conflicts must go first: dropping duplicates can't tell which label is right.
    labels_per_text = data.groupby("text")["label"].transform("nunique")
    data = data[labels_per_text == 1]

    return data.drop_duplicates().reset_index(drop=True)

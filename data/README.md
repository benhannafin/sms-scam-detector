# Data

`sms_phishing_dataset.csv`

**Source:** Mishra, S. and Soni, D. (2022) *SMS Phishing Dataset for Machine Learning and Pattern Recognition*, Mendeley Data, V1. doi: 10.17632/f45bkkt8pr.1 – https://data.mendeley.com/datasets/f45bkkt8pr

**Licence:** CC BY 4.0. Used unchanged; renamed from `Dataset_5971.csv`. Cleaning happens in code, not in this file.

**Columns:** `LABEL` (ham / spam / smishing), `TEXT`, `URL`, `EMAIL`, `PHONE` (yes/no flags).

**Known issues:** inconsistent label spelling; leading and trailing whitespace; once whitespace is trimmed, 140 repeated rows, including 34 messages with conflicting labels; 185 `�` characters. The file is UTF-8. The training code removes every copy of a conflicting message, then the repeats (`training/data.py`).

---

`smishtank_2024.csv` (**not in the repo**)

**Source:** Timko, D. and Rahman, M. L. (2024) "Smishing Dataset I: Phishing SMS Dataset from Smishtank.com", *Proceedings of the 14th ACM Conference on Data and Application Security and Privacy (CODASPY '24)*, doi: 10.1145/3626232.3653282. Community-submitted phishing texts from smishtank.com.

**Licence:** no licence for the data could be found. The paper is CC BY-NC-SA 4.0, and smishtank.com/dataset returned 404 when checked (14 Nov 2026). So the raw file is kept out of the public repo (it's listed in `.gitignore`). To retrain the model, obtain the dataset from the authors or smishtank.com and save it here as `smishtank_2024.csv`. Tests that need it are skipped when it's missing. The trained models (`models/model_v2.joblib`, `models/model_v3.joblib`) are committed.

**Used for models v2 and v3:** column `MainText`. Rows whose "Message Categories" contains "Advertisement" (including "Job Advertisement") are `spam`; every other row is `smishing`. 1,062 rows, 1,055 after removing repeats (773 smishing, 282 spam), and 976 after cleaning removed repeats across sources.

**Encoding:** mostly cp1252, with about 20 UTF-8 fragments (emoji). Each line is decoded as UTF-8 if it's valid, otherwise as cp1252 (`read_mixed_encoding` in `training/data.py`). 2 lines contain both, so their emoji come out garbled.

---

`genuine_modern.csv`

168 modern genuine texts (`ham`), **made up** for this project, using no real personal data. Columns `id`, `text`, `label`, `category`, `origin`. Categories: codes 25, chat 25, delivery 20, appointments 38, bank 15, service 15, school/club 15, retail 15. They balance the modern scams, so the model doesn't learn that any modern-style text is a scam. M001–M150 were made up by Claude and reviewed by the developer, and are used for models v2 and v3. M151–M168 are 18 extra appointment texts supplied by the developer after user testing, used for model v3 only. Limitation: few authors' writing styles.

---

`reference_set.csv`

A small set of messages with known expected results, used to evaluate the app. It is **never used for training**. Scored with `python -m training.evaluate_reference`.

**Columns:** `id`, `text`, `expected` (ham / spam / smishing), `origin`, `source`, `notes`.

**Origins:**
- `verbatim`: a scam text quoted word for word in an Irish public warning. `source` is the page it came from. Quoted briefly for evaluation, with the source credited.
- `modelled`: a scam written for this project, based on the scam a public warning describes. `source` is that warning. The phone numbers and links are invented.
- `made_up`: genuine and marketing texts written for this project, using no real personal data.

**Halves:** the code splits each class and origin evenly into a design half and a held-out half. Fixes are designed on the design half only; the held-out half is scored only at the end, to check the fixes work on messages they weren't designed on.

# Handover

**Read this first.** This file lets any AI assistant (or person) pick up the project with no prior context. It's updated at the end of every working session. For full detail, it points to the other files in this repo.

**Last updated:** 8 Dec 2026 · **Current stage:** 13 – User testing and final fixes (done and live). All planned stages are done.

---

## 1. The project in brief

**SMS Scam Detector** is a Flask web app. A user pastes a text message and gets one of three results – **Looks legitimate**, **Marketing spam** or **Likely scam** – with a confidence level and the reasons (named warning signs, each with why it matters). If the model isn't confident enough, it shows **Be careful** (API label `unsure`, decision 047). It never says a message is "safe", never stores messages, and always reminds the user to verify with the organisation directly.

- **ML approach:** TF-IDF text features + class-weighted logistic regression, trained on one public dataset.
- **Architecture:** layered modular monolith – one Flask app, one package per component, packages talk only through defined interfaces.
- **Hosting:** Microsoft Azure App Service (free tier for the prototype).
- **Context:** built as a solo university project (an AI prototype for an application architecture module), so clear structure, tests and explainable code matter.

## 2. How to work with the developer – important

- **The developer makes every decision.** If a choice isn't already recorded in `plan.md` or `docs/decisions.md`, ask – don't decide. Offer options with a suggestion, then wait.
- **Explain everything simply.** The developer wants to understand every part of the code. Break things down in plain English, as if new to the topic; explain ML and web concepts; skip universal basics (they have decent technical knowledge).
- **One stage at a time.** Plan the stage in `plan.md` first, get approval, then build. No extra features.
- **Tests for everything.** `pytest` must pass before a stage is done.
- **Record design changes** in `docs/decisions.md`.
- **Developer's machine:** Windows, PowerShell, VS Code, Claude Code.

## 3. Where everything is

| File | What it holds |
| --- | --- |
| `handover.md` | This file – current state and next steps |
| `plan.md` | Architecture summary, conventions, workflow, all stages with status and detail |
| `docs/decisions.md` | Architecture decision record: 51 decisions with context, alternatives and consequences |
| `CLAUDE.md` | Standing instructions for Claude Code (also useful for any AI) |
| `docs/learning_log.md` | Developer's own summaries after each stage |
| `docs/ui-design.md` | Approved UI design spec for Stage 8 |
| `docs/user-testing.md` | Deliverable 3 user testing: 5 participants, results on model v2, findings, and which fixes the developer chose for Stage 13 |
| `README.md` | Setup and run instructions |
| `data/README.md` | Dataset source, licence and known issues |

## 4. Architecture at a glance

| Package | Role | Interface (in → out) |
| --- | --- | --- |
| `app/web` | Check, result and problem-with-input pages | Calls the API |
| `app/api` | REST API, input validation, rate limiting | `POST /api/check`: `{message}` → `{label, confidence, status, reasons}`; each reason is `{sign, term, text}` (decision 049) |
| `app/check_service` | Runs a check, applies the Be careful rules | Check a message: text → check result |
| `app/preprocessor` | Cleans text | Clean the text: raw text → cleaned text |
| `app/classifier` | ML model + a mock with the same interface | Classify: cleaned text → label + class probabilities + recognised-term count; Load model: version → model |
| `app/explainer` | Reasons behind a result | Explain: cleaned text + prediction → up to 3 reasons, each a warning sign with why it matters, or a fallback (decision 043) |
| `app/signals` | Hand-written warning signs (decisions 041, 043) | Find signs: cleaned text → list of signs; 3 of 11 can change a result |
| `training/` | Offline training, evaluation, saving the model | Writes `models/` |

Designed but **not built** (target design only): feedback API (`POST /api/feedback`), feedback service and store, scheduled human-approved retraining, Application Insights monitoring.

## 5. Key facts you'll need

**Dataset:** `data/sms_phishing_dataset.csv` – Mishra & Soni (2022), CC BY 4.0. 5,971 messages: 4,844 ham, 638 smishing, 489 spam. Columns `LABEL`, `TEXT`, `URL`, `EMAIL`, `PHONE`.
- Labels spelled inconsistently ("Spam"/"spam", "Smishing"/"smishing")
- UTF-8 – reading it as `latin-1` garbles every £ into Â£. It also contains 185 `�` characters that can't be recovered
- 161 messages start with whitespace (153 with a tab), which hides repeats. After trimming: 140 repeated rows, including 34 messages labelled both spam and smishing (before trimming it looks like only 22 and 2)
- Cleaned dataset (decision 029): 5,797 messages – 4,834 ham, 528 smishing, 435 spam
- Many spam/smishing texts are older UK messages; others were collected in India

**Stage 3 model** (`models/model_v1.joblib`, `C=1`; 5,707 messages after removing repeats; test set of 1,142 messages, used once – don't tune against it):

| Scam-vs-safe recall | False alarms | Macro F1 | Accuracy | Smishing recall | Spam recall |
| --- | --- | --- | --- | --- | --- |
| 94.9% (166/175) – just under the target | 0.3% (3/967) | 0.893 | 97.1% | 88.6% | 77.0% |

**Baseline results** (superseded by the above; exploratory run, before the repo existed; 80/20 stratified split, seed 42, 1,190 test messages):

| Model | Smishing recall | Spam recall | Macro F1 | Accuracy |
| --- | --- | --- | --- | --- |
| Always "ham" | 0% | 0% | – | 81.3% |
| Naive Bayes | 73.8% | 44.3% | 0.791 | 92.7% |
| Logistic regression (chosen) | 88.1% | 78.4% | 0.892 | 96.6% |
| Linear SVM | 88.9% | 79.4% | 0.903 | 97.1% |

Logistic regression: 96.0% scam-vs-safe recall (214/223 spam+smishing not rated ham), 0.4% false alarms (4/967). Most errors confuse spam with smishing; only 1 of 126 smishing texts was rated ham. Settings used: TF-IDF on words + word pairs, `min_df=2`, `sublinear_tf=True`; `LogisticRegression(class_weight="balanced", C=10, max_iter=2000)`. That run kept one copy of each conflicting message instead of removing them – Stage 1 fixes this.

**Targets:** ≥95% scam-vs-safe recall; ≤5% false alarms on genuine texts.

**Current model v3** (`models/model_v3.joblib`, decision 048): v2 plus 18 genuine appointment texts (168 modern genuine texts in all). `C=10` (v2: 1), so its probabilities are more extreme. Cross-validation: scams caught 94.5% (v2 94.0%), false alarms 1.5% (v2 2.1%). Reference design half: genuine correct 5 of 8 (v2: 2), no false alarms, no scams missed. The improvement is probably flattering: the same author wrote the new training texts and the test messages.

## 6. Environment setup

```powershell
py -m venv .venv            # 'python' isn't on PATH on the dev machine; use 'py' for this step
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
```

## 7. Current status

| # | Stage | Status |
| --- | --- | --- |
| 0 | Project setup | Done (repo created, env working, 2 tests passing, pushed) |
| 1 | Data loading and cleaning | Done (`training/data.py`, 13 tests passing, pushed) |
| 2 | Text preprocessor | Done (`app/preprocessor`, 65 tests passing, pushed) |
| 3 | Training pipeline | Done (`training/train.py`, `models/model_v1.joblib`, 76 tests passing, pushed) |
| 4 | Classifier (+ mock) | Done (`app/classifier`, 99 tests passing, pushed) |
| 5 | Explainer | Done (`app/explainer`, 128 tests passing, pushed) |
| 6 | Check service | Done (`app/check_service`, 148 tests passing, pushed) |
| 7 | REST API | Done (`app/api`, `create_app`, 171 tests passing, pushed) |
| 8 | Web UI | Done (`app/web`, 226 tests passing, checked at 1280px and 390px, pushed) |
| 9 | Deployment | Done (live at `https://sms-scam-detector-ie.azurewebsites.net`, free F1 in Belgium Central, all live checks passed, pushed) |
| 10 | Self-review and fixes | Done (synth restyle live, decision 039; self-review found no usability problems; model findings carried to Stage 11) |
| 11 | Tuning and evaluation | Done (reference set; warning signs in `app/signals`; 0 missed scams on both halves; decisions 040, 041; live) |
| 12 | Failure handling and hardening | Done (no highlights 042; warning-sign reasons 043; cold start, pins, security headers, `/health` 044; 335 tests; live) |
| 12b | Retrain with modern data (model v2) | Done and live (v2 on 3 sources, decision 046; "Be careful" grouping rule, 047; 355 tests; 3 hard genuine account texts flagged, a known limitation) |
| 13 | User testing and final fixes (moved last, decision 038) | Done (user testing in `docs/user-testing.md`; model v3, family advice, STOP wording, decisions 048–050; 364 tests; committed and live 8 Dec) |

## 8. Next action

**Stage 13 is done and live** (deployed 8 Dec from `4caee7b`; Claude ran the deploy at the developer's request). Live checks passed: `/health` ok; smoke test passed; Riverside Dental Looks legitimate 80%; "Hi Mam" Be careful with signs `new_number`, `money_request`, `payment`; Tesco voucher Marketing spam 99%; the STOP line, family advice and new script are served. The developer may still want to look at it in a phone browser.
- **Final clean-up (8 Dec, decision 051):** only model v3's file is kept (v1 and v2 metrics stay); `train_and_evaluate`, Stage 0 placeholders and redundant tests removed (364 → 341 tests); the reference script scores v3; the classifier builds features once per check. Results are byte-for-byte identical to before. Deployed 8 Dec from `0311566` and checked live: `/health` ok, smoke test passed, and the live API matched the local baseline for all 9 test messages.
- **What's left:** nothing planned. Optional: score v3 on the reference set's held-out half; the open questions in section 9.
- **Learning log:** the Stage 12b and 13 entries in `docs/learning_log.md` are for the developer.
- **User testing:** results, findings and decisions in `docs/user-testing.md`. The developer chose not to change the "54%, too low to rate" wording, and not to make "Hi Mam" texts Likely scam (results should come from the model).
- **Final checks (8 Dec, local, v3):** "Hi Mam" Be careful (warning signs); Tesco voucher Marketing spam 99%; Riverside Dental Looks legitimate 80%; "Your refund is ready" Be careful 60%. Details in Stage 13's notes in `plan.md`.
- **Deploying:** always run the commands from the project folder (a run from the home folder failed on 15 Nov).
- **Testing in a browser:** the security policy blocks inline scripts, so to test the page in headless Chrome, serve an extra same-origin script from a scratch copy of the app (done for fix 2). Browsers block port 5060, so use another port.

The live site is `https://sms-scam-detector-ie.azurewebsites.net`; it sleeps after about 20 minutes idle.

## 9. Open questions and pending decisions

- **Known limitations, recorded in decision 041:** many results are Be careful (most genuine texts in the reference set); mostly-unrecognised text; link-only parcel scams; short codes and numbers glued to words; calibration; the 94.9% test score, just under the 95% target.
- **"Proposed" entries in `docs/decisions.md`** (017, 018, 024) – suggested details the developer hasn't confirmed: Azure Blob/SQL storage, Application Insights, reference-set check after retraining.
- **Decision 028 (Open)** – user feedback labels may be unreliable because users often don't know the truth. Suggested: ask "How do you know?" and retrain mainly on verified public-warning examples.
- **Optional later experiment** – compare against a fine-tuned DistilBERT model.
- **Not acted on from user testing:** the "54%, too low to rate" wording (Mary read it as "54% chance of a scam"); Tom's wishes for bigger text and fewer numbers; copying a text in on a phone is hard.

## 10. Session log

Newest first. One entry per session: what was done, what was decided, what's next.

| Date | Summary |
| --- | --- |
| 8 Dec 2026 (later) | Final review and clean-up for submission: docs say Looks legitimate and Be careful and describe the sign field; README gained prototype vs target and path-to-production sections and no longer points to the planning docs; v1/v2 model files, v1-only training code and redundant tests removed (decision 051, 341 tests); reference script scores v3. Baseline results identical before and after. |
| 8 Dec 2026 | Stage 13 done. User testing written up (`docs/user-testing.md`: 5 people, SUS average 75; the HIGH finding was a genuine dentist reminder rated Likely scam). Three fixes: model v3 with 18 more appointment texts (048); reasons now name their sign and "new number" texts get family advice (049, interface change); Marketing spam advice says replying STOP is normally free (050). Nothing got worse on the reference design half. 364 tests pass. Committed, pushed and deployed (checked live). |
| 23 Nov 2026 | Deliverable 2 tidy-up (unused `contributions` removed, decision 045; README). Stage 12b built: model v2 trained on Mishra + Smishtank 2024 + 150 made-up genuine texts (046); v1's split kept for a fair comparison. Scams missed on the new test set: 18 → 6 confident misses. New "Be careful" grouping rule (047) cuts uncertain results by about half with no extra misses, but flags 3 hard genuine account texts on the reference set. Not yet committed. |
| 15 Nov 2026 | Stage 12 done and live: highlights removed (042); reasons are now 11 named warning signs with a "why" (043); cold-start message, pinned versions, security headers, `/health` and edge-case tests (044). 335 tests pass. Next: plan Stage 13 (user testing). |
| 14 Nov 2026 | Stage 11 done: reference set of 53 messages (8 real Irish scam texts); unknown-sender assumption and three warning signs in `app/signals` fixed the "Hi mum" problem, with 0 missed scams on both halves (decisions 040, 041). |
| 14 Nov 2026 | Stage 10 done: UI restyled to an intense, synth-inspired neumorphic look after the developer approved a prototype (decision 039), and redeployed. Stage order changed: self-review now, user testing moved to a new Stage 13 (decision 038). The developer's self-review found no usability problems, but the model's reasons are weak and it misses requests for money ("Hi mum" scam at 91% Looks legitimate). Next: plan Stage 11 around that. |
| 13 Nov 2026 | Stage 9 done: deployed to Azure App Service at `sms-scam-detector-ie.azurewebsites.net` (`sms-scam-detector` was taken). Azure for Students only allowed five regions and France Central had no free quota, so it runs on free F1 in Belgium Central (decision 037). Live smoke test passed, including the rate limit, and the log stream showed no message text. Next: plan Stage 10. |
| 7 Nov 2026 | Stage 8 done: web UI built from `docs/ui-design.md` (decision 036, with clarifications where the spec didn't fit the API). Screenshots of 10 states at 1280px and 390px matched the spec with no sideways scrolling; developer's hand checks all good. Link-only parcel scams came out Unsure – added to Stage 11. Next: plan Stage 9. |
| 6 Nov 2026 | Stage 7 done: `POST /api/check` built with an app factory, 1,000-character limit, 20 checks per hour per IP, one error shape, and 503 if the model fails to load (decision 035). Checked over HTTP that the server log never contains message text. `ProxyFix` noted for Stage 9. Next: plan Stage 8. |
| 6 Nov 2026 | Stage 6 done: check service built. `status` defined as `rated`, `low_confidence` or `no_recognised_terms`; Unsure threshold placeholder 0.7; Unsure never shows "No common scam signs found" (decision 034). Stage 11's carried-over list added to `plan.md`. Next: plan Stage 7. |
| 6 Nov 2026 | Stage 5 done: explainer built. Looks legitimate results show only signs to be careful of, or "No common scam signs found", after the "Hi mum" scam came out as ham because of `my` and `me`. Terms under 0.15 are dropped. Reasons may quote message words containing "safe" (decision 033). Next: plan Stage 6. |
| 5 Nov 2026 | Stage 4 done: classifier and mock built. Added a recognised-term count, because text with no known words came out as 83% ham, and a model checksum, because some damaged files load normally (decision 032). So far the developer has asked Claude to draft each learning log entry. Next: plan Stage 5. |
| 5 Nov 2026 | Stage 3 done: model v1 trained on 5,707 messages after removing repeats created by cleaning (decisions 023, 031). Test set used once: 94.9% scam-vs-safe recall, just under the target, and 0.3% false alarms. scikit-learn pinned to 1.9.1. Next: plan Stage 4. |
| 5 Nov 2026 | Stage 2 done: `clean_text()` built and tested. HTML-style codes appeared only in ham, so they are now removed to stop the model using them as a shortcut (decision 030). Next: plan Stage 3. |
| 5 Nov 2026 | Stage 1 done: `load_dataset()` built and tested. Checking the real file showed it's UTF-8 and that trimming reveals 34 conflicting messages; all removed, leaving 5,797 messages (decision 029, replacing 022). `handover.md` now tracked. Next: plan Stage 2. |
| 5 Nov 2026 | Repo `sms-scam-detector` created from the starter (structure, CLAUDE.md, plan.md, decisions.md, dataset, tests). Python is installed but not on PATH – `py` used to create the venv. 2 tests pass; pushed. Stage 1 planning started; five decisions pending. `handover.md` added. |
| Before 5 Nov | Project chosen and designed: dataset explored, baseline models trained, architecture, risks, test approach and wireframes designed, 28 decisions recorded. |

---

## How to update this file (end of every session)

1. Update **Last updated** and **Current stage** at the top.
2. Update **Current status** (section 7) and **Next action** (section 8).
3. Add or remove items in **Open questions** (section 9).
4. Add a new row at the top of the **Session log** (section 10).
5. If key facts changed (new results, new dataset findings), update section 5.
6. Commit with the message `Update handover`.

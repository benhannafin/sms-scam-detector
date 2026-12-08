# SMS Scam Detector – Architecture Decision Record

Every significant design decision, with the reasoning behind it. Add a new entry whenever a decision is made or changed; never delete old ones – mark them *Superseded* and link to the replacement.

**Status key:** *Accepted* = decided · *Proposed* = suggested, not yet confirmed · *Open* = still to decide · *Superseded* = replaced by a later decision.

## Index

| # | Decision | Status |
| --- | --- | --- |
| 001 | Project: SMS scam detector using one dataset | Accepted |
| 002 | Product: public web app, paste a message and get a rating | Accepted |
| 003 | Dataset: Mishra & Soni SMS Phishing Dataset (three classes) | Accepted |
| 004 | Framing: risk assessment, never "safe" | Accepted |
| 005 | Result: three labels plus confidence, with Unsure | Accepted |
| 006 | Architectural pattern: layered modular monolith | Accepted |
| 007 | Hosting: Microsoft Azure (not Firebase) | Accepted |
| 008 | Web hosting: Azure App Service | Accepted |
| 009 | Model: TF-IDF + logistic regression | Accepted |
| 010 | Success targets: ≥95% scam-vs-safe recall, ≤5% false alarms | Accepted |
| 011 | No external AI services | Accepted |
| 012 | No storage or logging of checked messages | Accepted |
| 013 | Rate limiting | Accepted |
| 014 | Feedback loop in target design only | Accepted |
| 015 | Feedback data: opt-in consent and redaction | Accepted |
| 016 | Retraining: monthly, human-approved | Accepted |
| 017 | Data stores: Azure Blob Storage and Azure SQL Database | Proposed |
| 018 | Monitoring: Application Insights (target), deferred in prototype | Proposed |
| 019 | Prototype scope: Built / Simplified / Deferred | Accepted |
| 020 | Prototype hosting: Azure App Service free tier | Accepted |
| 021 | Interfaces defined by purpose; exact names fixed during implementation | Accepted |
| 022 | Data cleaning: normalise labels, remove duplicates and conflicting labels | Superseded by 029 |
| 023 | Model evaluation: held-out test set + 5-fold cross-validation | Accepted |
| 024 | Testing the AI with a fixed reference set after every retrain | Proposed |
| 025 | Irish real-world check uses public warnings only | Accepted |
| 026 | Primary safety feature: no false reassurance | Accepted |
| 027 | Wireframes made in draw.io | Accepted |
| 028 | Reliability of user feedback labels | Open |
| 029 | Data loading and cleaning rules | Accepted |
| 030 | Text preprocessing rules | Accepted |
| 031 | Training data and model file rules | Accepted |
| 032 | Classifier result, model file checks and mock | Accepted |
| 033 | Explainer: how reasons are chosen and worded | Accepted |
| 034 | Check result fields and Unsure rules | Accepted |
| 035 | REST API: limits, errors and startup | Accepted |
| 036 | UI design: desktop-first neumorphic soft UI | Accepted |
| 037 | Deployment: Gunicorn, real client addresses, Azure CLI | Accepted |
| 038 | Self-review now, user testing last (new Stage 13) | Accepted |
| 039 | Synth restyle: intense neumorphism, cool grey, keys | Accepted |
| 040 | Stage 11 approach: reference set first, then rules alongside the model | Accepted |
| 041 | Unknown sender, warning signs, clearer reasons, threshold kept | Accepted |
| 042 | No highlighted words; "Your message" shown as plain text | Accepted |
| 043 | Reasons are named warning signs with a "why", not model words | Accepted |
| 044 | Hardening: cold-start message, pinned versions, security headers, health check | Accepted |
| 045 | Remove the unused contributions field from Prediction | Accepted |
| 046 | Retrain with modern data: Smishtank + made-up genuine texts (model v2) | Accepted |
| 047 | Fewer Unsure results: group spam and scam; reword Unsure as "Be careful" | Accepted |
| 048 | 18 more genuine appointment texts; retrain as model v3 | Accepted |
| 049 | Reasons name their warning sign; extra advice for family-style "new number" texts | Accepted |
| 050 | Say that replying STOP is normally free | Accepted |
| 051 | Final clean-up: keep only model v3's file; remove leftover code and redundant tests | Accepted |

---

## 001 – Project: SMS scam detector using one dataset
**Status:** Accepted (12 Oct 2026)
**Context:** The earlier FireWatch idea needed many datasets (weather, vegetation, fire records), which made it mostly data engineering. Heart disease and wine quality were too common.
**Decision:** Build an SMS scam (smishing) detector using a single public dataset.
**Alternatives considered:** FireWatch wildfire risk; heart disease risk; student dropout; hotel cancellations; fake job postings; bank account fraud.
**Consequences:** All effort goes into ML and architecture rather than merging data. Strong, relatable problem with clear precision/recall trade-offs. Irish evidence available (AIB, Ekco, ENISA).

## 002 – Product: public web app, paste a message and get a rating
**Status:** Accepted (20 Oct 2026)
**Context:** The real product could serve the public or businesses (banks, mobile networks).
**Decision:** A public web app: users paste a text and get a rating. Web only, no mobile app or forward-by-SMS.
**Alternatives considered:** Service for banks/telcos to filter texts (now a Won't have); web + mobile app; web + forward-by-SMS.
**Consequences:** Simpler target architecture; users stay in control of what they share.

## 003 – Dataset: Mishra & Soni SMS Phishing Dataset
**Status:** Accepted (12 Oct 2026)
**Context:** Need one clean, labelled, public dataset that separates dangerous scams from ordinary spam.
**Decision:** Mishra & Soni (2022), Mendeley Data, CC BY 4.0 – 5,971 messages labelled ham / spam / smishing.
**Alternatives considered:** UCI SMS Spam Collection (only spam vs not – too common, no smishing class); LLM-generated balanced version (synthetic messages, removes the class imbalance).
**Consequences:** Three-way split is the project's hook. Imbalance (11% smishing) makes precision/recall central. Limitation: mostly older UK and Indian messages, so Irish wording may be handled poorly (see 025).

## 004 – Framing: risk assessment, never "safe"
**Status:** Accepted
**Context:** A scam rated Looks legitimate that the user trusts is the most harmful failure.
**Decision:** The tool assesses risk and gives reasons; it never declares a message "safe", never blocks or deletes messages, and always reminds users to verify with the organisation directly.
**Consequences:** Underpins the primary safety feature (026).

## 005 – Result: three labels plus confidence, with Unsure
**Status:** Accepted (20 Oct 2026)
**Decision:** Show "Legitimate", "Marketing spam" or "Likely scam" with a confidence level; show "Unsure" when no class is confident enough.
**Alternatives considered:** Low/Medium/High risk level; traffic-light colours.
**Consequences:** Needs a model that outputs probabilities (see 009). The Unsure threshold is set in Stage 11.

## 006 – Architectural pattern: layered modular monolith
**Status:** Accepted (20 Oct 2026)
**Context:** One core workflow, a solo developer, fast and independent checks, modest uniform load.
**Decision:** One deployable application split into layers (presentation, API, application, ML, data) and modules that talk only through defined interfaces.
**Alternatives considered:** Microservices – independent scaling, but more cost, network calls, failure points and container skills needed; no part of the system is much busier than the rest. Layered app with a separate model service – middle ground, rejected as unnecessary complexity.
**Consequences:** Cheap and simple; the Classify interface keeps the option of moving the model into its own service later.

## 007 – Hosting: Microsoft Azure (not Firebase)
**Status:** Accepted (20 Oct 2026; re-confirmed 4 Nov 2026)
**Context:** Need cloud hosting that runs a Python app with a scikit-learn model at no cost.
**Decision:** Microsoft Azure.
**Alternatives considered:** Firebase – Hosting serves static files only; Python needs Cloud Functions, which require the pay-as-you-go Blaze plan with a card; serverless cold starts reload the model; would push the design towards serverless and Firestore. AWS; Render; cloud-agnostic containers.
**Consequences:** Azure for Students gives $100 credit without a card. Fits the modular monolith directly.

## 008 – Web hosting: Azure App Service
**Status:** Accepted (20 Oct 2026)
**Decision:** Run the whole application on Azure App Service.
**Alternatives considered:** Azure Container Apps (scales to zero, container setup); Azure Functions (serverless – would change the pattern).
**Consequences:** Managed Python hosting; can run several copies behind a load balancer if traffic grows.

## 009 – Model: TF-IDF + logistic regression
**Status:** Accepted (20 Oct 2026)
**Context:** Baseline on a 20% held-out test set: Naive Bayes 73.8% smishing recall; logistic regression 88.1%; linear SVM 88.9%.
**Decision:** TF-IDF features (words and word pairs) with class-weighted logistic regression.
**Alternatives considered:** Linear SVM (≈1 point better, but no probabilities without calibration); Naive Bayes (much weaker on rare classes); fine-tuned transformer such as DistilBERT (likely better on unseen wording, but large, slow, hard to explain, doubtful on the free tier); LLM via API (cost, privacy, varying answers, no probabilities).
**Consequences:** Gives probabilities for the confidence level and Unsure rule; word weights provide the reasons; small and fast; deterministic. A DistilBERT comparison is a possible later experiment.

## 010 – Success targets
**Status:** Accepted (20 Oct 2026)
**Decision:** Headline target ≥95% scam-vs-safe recall (spam or smishing not rated Looks legitimate); false alarms ≤5% of genuine texts.
**Alternatives considered:** 90% strict smishing recall; both.
**Consequences:** Treats smishing rated as spam as caught, because the user is still warned. Baseline already meets both (96.0%, 0.4%). Per-class metrics still reported so the spam/smishing confusion stays visible.

## 011 – No external AI services
**Status:** Accepted
**Decision:** The model runs inside the application.
**Consequences:** No per-request cost; no third party sees users' messages; no external outage risk.

## 012 – No storage or logging of checked messages
**Status:** Accepted
**Decision:** Messages are processed in memory and never written to disk or logs; request bodies excluded from logging; HTTPS only.
**Consequences:** Must be configured deliberately (server logs, error reports, monitoring can capture inputs by default). Privacy risk mitigation in the register.

## 013 – Rate limiting
**Status:** Accepted (20 Oct 2026)
**Context:** Scammers could repeatedly test their texts until one is rated Looks legitimate.
**Decision:** Limit checks per client. Prototype: one fixed limit (e.g. Flask-Limiter).
**Consequences:** Security risk mitigation.
**Note (6 Nov 2026):** The limit is 20 checks per hour per IP address (see 035). On Azure App Service, requests arrive through Microsoft's front end, so without Werkzeug's `ProxyFix` every user can look like the same IP address and share one limit. Add it in Stage 9.

## 014 – Feedback loop in target design only
**Status:** Accepted (20 Oct 2026)
**Decision:** "Report a wrong result" and retraining from reports are in the target design; deferred in the prototype.
**Consequences:** `POST /api/feedback`, Feedback Service and Feedback Store are designed but not built. See 028 for the reliability question.

## 015 – Feedback data: opt-in consent and redaction
**Status:** Accepted (20 Oct 2026)
**Decision:** Store a reported message only if the user consents; remove phone numbers, email addresses and long digit strings before saving.
**Alternatives considered:** Store labels only, no text (less useful for retraining); store full text with consent.
**Consequences:** The only place message text is stored. Privacy risk mitigation.

## 016 – Retraining: monthly, human-approved
**Status:** Accepted (20 Oct 2026)
**Decision:** A monthly job trains a candidate model from the dataset plus approved reports; a person reviews labels and scores before it goes live.
**Alternatives considered:** Fully automatic retraining and deployment; manual retraining only.
**Consequences:** Protects against data poisoning and bad labels. In the prototype: a training script run by hand.

## 017 – Data stores: Azure Blob Storage and Azure SQL Database
**Status:** Proposed – confirm
**Decision:** Model files in Azure Blob Storage; feedback reports in Azure SQL Database.
**Consequences:** Prototype keeps the model file in the app (Simplified); Feedback Store deferred.

## 018 – Monitoring: Application Insights
**Status:** Proposed – confirm
**Decision:** Target uses Application Insights for response times and error rates only, never message text. Prototype uses App Service's built-in logs (Deferred).

## 019 – Prototype scope
**Status:** Accepted (20 Oct 2026)
**Decision:**
- **Built:** Web UI (with example messages), Check Service, Text Preprocessor, Classifier, Explainer, `POST /api/check`, input validation.
- **Simplified:** rate limiting (one fixed limit); Model Store (file with the app); Retraining Pipeline (script run by hand); App Service (free tier, one instance).
- **Deferred:** Feedback Service, Feedback Store, `POST /api/feedback`, Application Insights.
**Consequences:** Keeps the logical architecture; only the storage behind Load model changes between prototype and target.

## 020 – Prototype hosting: Azure App Service free tier
**Status:** Accepted (20 Oct 2026)
**Alternatives considered:** Run locally only.
**Consequences:** Demo runs on the same platform as the target. Risk: free tier sleeps or hits its quota – wake before demos, keep a local fallback.

## 021 – Interfaces defined by purpose
**Status:** Accepted (4 Nov 2026)
**Decision:** Interfaces are defined by what they do and what they pass (Check a message, Clean the text, Classify, Explain, Load model, Save report, Publish model); REST endpoints keep exact names. Exact function and field names are fixed during implementation.
**Consequences:** Naming changes are recorded here.

## 022 – Data cleaning
**Status:** Superseded by 029
**Decision:** Normalise label spelling; remove 22 exact duplicates; remove the 2 messages with conflicting labels.
**Note:** The initial baseline kept one copy of each conflicting message rather than removing them; Stage 1 fixes this.

## 023 – Model evaluation method
**Status:** Accepted (5 Nov 2026)
**Decision:** Stratified 80/20 split with a fixed random seed (42); final test set used once; model settings chosen with 5-fold cross-validation on training data only. `C` is chosen from 0.1, 1, 10 and 100 by highest macro F1.
**Alternatives considered:** Choosing `C` by scam-vs-safe recall (it barely changes across these values, 94.5% to 95.7%, and ignores whether the model separates spam from smishing). It is still reported as the main result.

## 024 – Fixed reference set after every retrain
**Status:** Proposed – confirm
**Decision:** A small set of messages with known expected results is re-run after every retraining; any changed result is reviewed. A new model must beat the current model's test scores before publishing.
**Note (14 Nov 2026):** Stage 11 builds this set (`data/reference_set.csv`, decision 040). Whether it's re-run after every retrain is still to confirm.

## 025 – Irish real-world check uses public warnings only
**Status:** Accepted (20 Oct 2026)
**Context:** No real personal data is used anywhere in the project.
**Decision:** Irish test messages come from scam examples published by banks, An Post, Revenue, Gardaí and FraudSMART.
**Alternatives considered:** Public + self-written synthetic genuine messages; skip the Irish check.
**Change (14 Nov 2026):** Widened to the first alternative. Scams still come only from public warnings, but genuine messages are made up, because public warnings only show scams and the Stage 10 self-review needed hard genuine cases (delivery updates, verification codes, family asking for money). No real personal data is used. See 040.

## 026 – Primary safety feature: no false reassurance
**Status:** Accepted (20 Oct 2026)
**Decision:** Never say "safe"; show Unsure for low confidence; show a reminder to verify with the organisation on every result.
**Context:** A scam rated Looks legitimate and trusted is the most harmful failure.
**Consequences:** Needs calibrated probabilities and a tuned threshold (Stage 11).

## 027 – Wireframes made in draw.io
**Status:** Accepted (4 Nov 2026)
**Decision:** Low-fidelity wireframes in draw.io (open source, Apache-2.0, connected to Claude), three screens: check, result, problem with input.
**Alternatives considered:** Balsamiq; Excalidraw; Penpot.
**Note (7 Nov 2026):** Stage 8 builds from the approved spec in `docs/ui-design.md` (see 036).

## 028 – Reliability of user feedback labels
**Status:** Open
**Context:** Users often don't know whether a message was really a scam – that's why they used the tool – so "this was wrong" reports may be guesses.
**Options:** (1) ask "How do you know?" and only accept reports with a real reason; (2) only invite feedback after the fact; (3) retrain mainly on verified scam examples from public warnings, with user reports as a supplement; (4) keep as is and record as a limitation.
**Suggested:** combine 1 and 3. To decide.

## 029 – Data loading and cleaning rules
**Status:** Accepted (5 Nov 2026)
**Context:** Checking the real file showed two earlier assumptions were wrong. The file is valid UTF-8; reading it as `latin-1` turns all 283 messages containing `£` into `Â£`. Many messages also appear with and without a leading tab, so the 22 duplicates and 2 conflicts in 022 only hold before trimming. After trimming there are 140 repeated rows, including 34 messages labelled both spam and smishing.
**Decision:** The code lives in `training/data.py` and cleans on every load, with no cleaned CSV saved. Read as UTF-8; keep only `LABEL` and `TEXT`, because the preprocessor detects links and phone numbers itself and live messages won't have those columns; trim whitespace; normalise label spelling; remove every copy of the 34 conflicting messages; then remove remaining duplicates. Result: 5,797 messages (4,834 ham, 528 smishing, 435 spam).
**Alternatives considered:** Keep one copy of each conflict labelled smishing (keeps more scam examples, but means choosing labels without evidence); don't trim (5,947 messages, but the same message could land in both the training and test sets, inflating results); `latin-1` (garbles `£`).
**Consequences:** 98 fewer smishing and 52 fewer spam examples than without trimming. The baseline used different cleaning, so its figures may not reproduce exactly and the Stage 3 expectation needs reviewing. The 185 `�` characters already in the file stay as they are, because they can't be recovered.

## 030 – Text preprocessing rules
**Status:** Accepted (5 Nov 2026)
**Context:** The design named three tokens but not exactly what each covers. The cleaned dataset also showed that HTML-style codes such as `&lt;#&gt;` and `&amp;` appear in 254 messages, all ham. They are leftovers from how the data was collected, so a model could learn them as a sign of "Looks legitimate", and someone could paste one into a scam text to exploit that.
**Decision:** Lowercase; remove HTML-style codes (`&amp;` becomes `&`, placeholders are deleted); then replace links, money and phone numbers, in that order. `urltoken` includes bare domains with a common ending (91 messages). `moneytoken` includes currency symbols with `€`, currency words and codes, and pence rates such as `150p`. `phonetoken` means 7 or more digits, with spaces or dashes allowed (575 messages, 6 of them ham).
**Alternatives considered:** Leave the HTML-style codes in (keeps the shortcut described above); add an `emailtoken` (not in the design, and words like `gmail` still reach the model when addresses are left as they are); treat 5-digit short codes as `phonetoken` (186 messages, 1 of them ham, but this may reflect old UK premium-rate texts and could cause false alarms on genuine bank or delivery texts).
**Consequences:** Removing the codes may lower the Stage 3 results a little compared with the baseline, but the score no longer benefits from that shortcut. Short codes are revisited in Stage 11. `�` characters need no handling, because the word-splitting planned for Stage 3 ignores them (confirmed: none appear in the model's vocabulary).

## 031 – Training data and model file rules
**Status:** Accepted (5 Nov 2026)
**Context:** Replacing numbers and amounts with tokens makes many template scam texts identical: 89 more repeats, mostly smishing, and 1 new conflicting message. With them left in, 22 test messages also appeared in the training set. In cross-validation on the training portion, scam-vs-safe recall was 95.7% with repeats left in and 94.6% with them removed, and smishing recall was 90.3% and 85.8%.
**Decision:** After `clean_text`, keep one copy of each repeated message and remove conflicting messages completely, leaving 5,707 messages. The saved model trains on the 80% training set only. It is saved as `models/model_v1.joblib`, committed to the repo, with scores in `models/model_v1_metrics.json`. Pin `scikit-learn==1.9.1`, because a model saved with one version may fail or misbehave on another. The Stage 3 test checks cross-validation on the training portion (at least 92% scam-vs-safe recall, at most 5% false alarms) instead of reproducing the old baseline.
**Alternatives considered:** Keep the repeats (scores look better, but are inflated by leakage); retrain on 100% after evaluating (more data, but no untouched data would be left to score that model); run tests against the test set (would break "used once").
**Consequences:** The honest estimate is just under the 95% target. If the test score is under it, the result is recorded and handled in Stage 11, not by retraining until the test set looks better. The dedupe step lives in training, not in `load_dataset`, because it depends on the preprocessor.

## 032 – Classifier result, model file checks and mock
**Status:** Accepted (5 Nov 2026)
**Context:** Checking the saved model showed two problems. A message with no words in the model's vocabulary still gets a rating based on how common each class is: ham at 83.1%, close to the 85.9% for an ordinary made-up text, so the Unsure threshold may not catch it, and a scam in unfamiliar words could show as Looks legitimate (see 026). Separately, a copy of the model with 200 bytes overwritten loaded normally and gave different probabilities with no error.
**Decision:** This changes the Classify interface. Classify returns a read-only `Prediction` with `label`, `probabilities` and `recognised_terms`, and the check service shows Unsure when `recognised_terms` is 0 (Stage 6). `load_model` checks the file against a SHA-256 checksum in `models/model_v1.sha256`, which `save_model` writes from now on, and refuses a file saved with a different scikit-learn version. All these failures raise `ModelLoadError`. `MockClassifier` returns a fixed answer set by each test, defaulting to ham, and needs no model file.
**Alternatives considered:** Rely on the Unsure threshold alone (83.1% is too close to a normal message's score); have the classifier return an Unsure label itself (the Unsure rule belongs to the check service); catch load errors without a checksum (misses damage that loads normally); warn on a version mismatch instead of refusing (a mismatched model may misbehave, see 031); a plain dictionary result (mistyped field names wouldn't fail straight away); a mock using keyword rules (tests couldn't set an exact probability).
**Consequences:** Model files can run code when loaded, so they only ever come from our own `models/` folder, and the version never comes from user input. The check service must handle `recognised_terms`. A message with at least one recognised term is still rated normally, however unfamiliar the rest of it is.

## 033 – Explainer: how reasons are chosen and worded
**Status:** Accepted (6 Nov 2026); its way of choosing reasons is replaced by 043 (15 Nov 2026)
**Context:** In logistic regression, each term's contribution to a class is its TF-IDF value times its learned weight, so the biggest contributions to the winning class are exact reasons. On made-up scam and spam texts these were sensible (link, money, `claim`, `prize`). For Looks legitimate results they were everyday words: a made-up "Hi mum, my phone is broken, this is my new number, can you send me money" scam came out as ham at 91% because of `my`, `me` and `can`, while the words pointing towards a scam (`new`, `send`) would never have been shown. The agreed interfaces also gave the explainer no way to get the contributions without reaching into the classifier.
**Decision:** This changes the Classify and Explain interfaces. The classifier adds `contributions` to `Prediction`, covering only the message's terms. `explain` returns up to 3 `Reason(term, text)` items. For spam or smishing, these are the terms that added most to that label. For ham, they are the terms that took most from ham, shown as signs to be careful of, or "No common scam signs found" if there are none. A term is skipped if it shares a word with one already chosen. Tokens and terms are given plain wording, and the term is kept for highlighting in Stage 8.
**Alternatives considered:** The explainer loads the model itself (reaches into another package's internals); the classifier adds a separate method (the check service would then pass extra input to Explain); show the words that made a message look legitimate (honest about the model, but risks false reassurance, see 004 and 026); no reasons for Looks legitimate (simpler, but users get nothing to judge with); keyword rules separate from the model (wouldn't reflect what the model actually used).
**Change after building (6 Nov 2026):** On ordinary made-up texts, showing every term that took from ham gave filler warning signs such as `on` and `the` on nearly every Looks legitimate result. Only terms with a strength of at least 0.15 now count, for every label. "Pick up milk on the way home" then shows "No common scam signs found", and the "Hi mum" text still shows `new` (0.20) and `send` (0.15). The cut-off was chosen by eye and is revisited in Stage 10. Rejected: keep every term (noise teaches people to ignore warnings); show only links, money and phone numbers for Looks legitimate (the "Hi mum" text would show "No common scam signs found").
**"Safe" in quoted words:** `safe`, `be safe` and `safe trip` all point towards ham, so they can never be reasons. `safety` points towards smishing and can be quoted. A reason may quote a word from the user's own message even if it contains "safe", because that's the message's wording, not our verdict. Our own wording never uses it. CLAUDE.md's rule is updated to match.
**Consequences:** A Looks legitimate result never cites words as evidence that a message is genuine. Reasons can be everyday words such as `your`, or odd ones such as `running`, when the model really did rely on them. The "Hi mum" case is a model weakness to test in Stage 11.

## 034 – Check result fields and Unsure rules
**Status:** Accepted (6 Nov 2026)
**Context:** The API returns `{label, confidence, status, reasons}`, but `status` was never defined. Cross-validation on the training portion (4,565 messages) showed the model is less confident when it's wrong. With Unsure below a top probability of 0.7, 9.9% of messages showed Unsure, catching 115 of 156 wrong answers and 28 of the 39 spam or scam messages rated ham. At 0.8 it was 22.0% of messages and 33 of 39. Even correct ham answers had a median confidence of only 88%.
**Decision:** `label` is `ham`, `spam`, `smishing` or `unsure`. `status` says why: `rated`, `low_confidence` or `no_recognised_terms`. `confidence` is the top probability, or empty when nothing was recognised. No recognised terms always gives Unsure (see 032). Below the threshold, the placeholder 0.7, the result is Unsure with the explainer's reasons for the most likely label, but never "No common scam signs found", which next to Unsure could read as reassurance. The threshold applies to every label, as in 005. `CheckService` is given its classifier when created, so tests can use the mock. Display names and the verify reminder belong to the web pages (Stage 8).
**Change (14 Nov 2026):** `status` gains a fourth value, `warning_signs`. A hand-written warning sign has turned a Looks legitimate result into Unsure, and `confidence` is empty (see 041).
**Alternatives considered:** Keep the model's label and use `status` alone to flag Unsure (the UI could show a Looks legitimate label on an Unsure result by mistake); 0.8 (more than 1 in 5 messages Unsure); no reasons on Unsure (users get nothing to judge with); apply the threshold only to Looks legitimate results (at 0.7, 230 Unsure messages instead of 451, catching the same 28 dangerous ones; to try in Stage 11).
**Consequences:** About 1 in 10 messages may show Unsure until Stage 11 tunes the threshold. Low confidence partly reflects the balanced class weights, so calibration is checked in Stage 11.

## 035 – REST API: limits, errors and startup
**Status:** Accepted (6 Nov 2026)
**Context:** The API needed a maximum length, a rate limit, error responses and a plan for a model that fails to load. The longest message in the dataset is 910 characters, and 99% are under 275. Flask 3.1.3 and Flask-Limiter 4.1.1 are already dependencies.
**Decision:** An app factory, `create_app(classifier=None)`, loads the model once at startup and creates one `CheckService`; tests pass the mock. `POST /api/check` lives in an `api` blueprint. Messages must be text, not empty or only spaces, and at most 1,000 characters; requests over 16 KB are refused before they're read. The limit is 20 checks per hour per IP address, in memory. Every error is `{"error": {"code", "message"}}` and never repeats the user's text. `confidence` is unrounded. If the model fails to load, the app still starts and checks return 503 `model_unavailable`.
**Alternatives considered:** A higher length limit such as 1,600 characters (no message in the data comes close to 1,000); a per-minute limit (allows far more bulk testing per day); round `confidence` (0.6999 could show as 0.70 next to an Unsure label); refuse to start without the model (the whole site would be down instead of showing that the checker is unavailable).
**Consequences:** People sharing one network share the limit, which may matter in Stage 10. Memory storage resets on restart, which suits one free-tier server (019). The web pages handle display rounding. `ProxyFix` is needed on Azure (013).

## 036 – UI design: desktop-first neumorphic soft UI
**Status:** Accepted (7 Nov 2026)
**Context:** The web UI needed a visual style and interaction rules that suit a tool people use when they're unsure or worried about a text. Three earlier mobile-first directions and a cooler neumorphic version were explored before this one was approved. The full spec is in `docs/ui-design.md`.
**Decision:**
- **Layout:** desktop-first, content up to 72rem wide, adapting to phones. Columns stack below about 900px, and the layout must work at 390px wide with no horizontal scrolling.
- **Style:** neumorphism (soft UI). Everything shares one surface colour, a warm neutral base `#e6e2dd`, and shapes come only from a light and a dark shadow. One physical rule is used everywhere: raised means pressable, sunken means type here or read this, and flat means plain text.
- **Colour:** the accent is coral `#e17055`, with near-black text on it because white fails contrast. Each result has its own colour set (ink, fill, highlight and highlight text): Likely scam red (`#9f1d14` / `#c0392b`), Marketing spam amber (`#8a4b08` / `#d68910`), Looks legitimate blue (`#2f4f7f` / `#4a6fa5`), and Unsure purple (`#55468a` / `#7a6bb0`). Looks legitimate is blue, not green, and its icon is a speech bubble, not a tick, so it never implies "safe".
- **Interaction (Apple-style):** controls respond instantly on press (raised to sunken, scale 0.98, 120 ms). There are four kinds of feedback: status, completion, warning and error. Errors appear inline under the text box, never as a pop-up, and the user's text is kept. The result appears in place with a short, critically damped fade and scale (no bounce).
- **Accessibility safeguards:**
  - **Contrast and targets:** text contrast is at least 4.5:1, and touch targets are at least 44px.
  - **Respecting user settings:** sizes are in rem, so the layout follows the browser's text-size setting, and the reduced-motion, reduced-transparency and high-contrast settings are respected.
  - **Controls and screen readers:** the focus ring is always visible. Real buttons, links, labels and text areas are used (no clickable `<div>`s). The error is linked to the text box with `aria-describedby` and `aria-invalid`, and the verdict is the page's `<h1>`.
  - **Wording:** "safe" is never used, and every result carries the "can be wrong" reminder.
**Alternatives considered:** Three earlier mobile directions: calm and clear, bold verdict, and message-style. A cooler neumorphic version.
**Consequences:**
- **Verdict wording:** the ham verdict reads "Looks legitimate" rather than decision 005's "Legitimate", which softens the claim in line with 004.
- **Visual soundness:** neumorphism relies on subtle shadows that can be hard to see, so the high-contrast setting adds solid outlines. Checking the spec's colours showed every text pair passes 4.5:1, but the coral focus ring is 2.45:1 against the base, under the 3:1 that outlines need (see the Stage 8 open questions).
- **Fonts:** Nunito comes from Google Fonts, so pages make one request to Google. It doesn't carry the message.
- **Source of truth:** this spec, not the draw.io wireframes (027), is what Stage 8 builds from.

**Clarifications for Stage 8 (7 Nov 2026):** where the spec didn't decide, or didn't fit the API:
- **No "Closest match" on Unsure:** the API doesn't return it (034), and "Closest match: Looks legitimate" could reassure.
- **Unsure with nothing recognised:** shows no meter.
- **Looks legitimate with warning signs:** uses the heading "Signs to be careful of" and a matching summary, because the explainer gives signs to be careful of for ham (033).
- **Highlighting:** covers words and word pairs only, so links, money and phone numbers aren't highlighted. The alternatives were adding positions to the API, or copying the preprocessor's patterns into JavaScript.
- **Rate limit and unavailable errors:** each gets its own message.
- **Confidence:** rounded down and capped at 99%, so Unsure never shows 70% and nothing claims 100%.
- **Focus ring:** uses `#a8432c` (4.65:1), because the accent is under 3:1.
- **Without JavaScript:** a `<noscript>` notice.
- **"Check another message":** a button that clears the text box.
- **Examples:** made-up texts with no real organisation names, worded so each chip shows a different result.

## 037 – Deployment: Gunicorn, real client addresses, Azure CLI
**Status:** Accepted (7 Nov 2026)
**Context:** Deploying to Azure App Service (008, 020) needed a production server and a way to deploy. It also raised four risks:
- **Rate limit never triggering:** Azure's front end passes the client address as `1.2.3.4:56789`, so without removing the port every connection could look like a new user.
- **Limit multiplied:** the limiter counts in memory, so several server processes would each allow 20 checks an hour.
- **Unsuitable server:** Flask's development server isn't meant for public use.
- **Storage:** the free tier has 1 GB, while `requirements.txt` included pandas and pytest, which the website never loads.

The local Python is 3.13.5, and the Azure CLI wasn't installed. `sms-scam-detector.azurewebsites.net` was already taken by someone else.
**Decision:**
- **Server:** Gunicorn, with 1 process, 4 threads and no access log.
- **Client address:** `ProxyFix(x_for=1)`, and the rate limit's key removes the port.
- **Requirements:** split into `requirements.txt` (the website only) and `requirements-dev.txt` (adds pandas and pytest).
- **Hosting:** a free Linux F1 plan in North Europe (Dublin), later changed to Belgium Central (see below), Python 3.13, HTTPS only, at `sms-scam-detector-ie.azurewebsites.net`.
- **Deploying:** the developer runs Azure CLI commands from the README, deploying a `git archive` zip of committed files only.
- **Smoke test:** a script checks the live site, including that the 21st check is refused.
**Alternatives considered:** Waitress (also runs on Windows, but is less standard on Azure); several Gunicorn processes (would multiply the limit unless it moved to shared storage such as Redis, a new paid service); the VS Code Azure extension (clicks, harder to repeat); GitHub Actions (deploys on every push, but needs secrets and more setup); Claude creating the cloud resources (needs the developer's login and creates public resources); one requirements file (installs about 100 MB the site never uses).
**Consequences:**
- **Local running:** Gunicorn doesn't run on Windows, so local development keeps `flask --app app run`.
- **Throughput:** one process limits how many checks can run at once, which is fine for a prototype.
- **Unconfirmed address format:** the `:port` format is expected but must be confirmed on the live site, which the smoke test's `--rate-limit` check does.
- **Free-tier sleeping:** the site sleeps after about 20 minutes idle, and the first visit afterwards is slow (020).

**Change during deployment (13 Nov 2026):** North Europe was refused. Azure for Students limits this subscription to five regions: Germany West Central, Spain Central, France Central, Belgium Central and Denmark East. UK South was refused too. France Central was allowed, but had a quota of 0 free F1 servers. The F1 plan was created in **Belgium Central** (Brussels), similar in distance to Paris, so the free tier (020) still holds. The resource group stays in North Europe, because a group only holds information and its region doesn't affect the app. Rejected: the Basic B1 plan (about $13 a month from the student credit), and asking Microsoft to raise the France Central quota (an unknown wait). The README lists the allowed-regions check for anyone using a student account.

## 038 – Self-review now, user testing last (new Stage 13)
**Status:** Accepted (13 Nov 2026)
**Context:** Stage 10 was user testing, followed by tuning (11) and hardening (12). Stage 11 will likely change what people see, such as how often Unsure appears, so testing with users before it would test a version that's about to change.
**Decision:** Stage 10 becomes a self-review: the developer walks through the live app with a checklist and made-up messages, and we fix what's found. User testing with about 5 people moves to a new Stage 13, after hardening, so it tests the finished app. The user-testing design discussed on 13 Nov is carried over into Stage 13's notes.
**Alternatives considered:** User testing now, as planned (would test a version Stage 11 changes); defer Stage 10 with no self-review (misses easy fixes before tuning); self-review only (the developer knows the design, so can't find out whether others misread a result, which is the main risk).
**Consequences:** Problems found by users arrive late, so a few days must be left after the sessions for fixes. The developer has time to check with the lecturer about consent and ethics. Stage 10 can't show whether "Looks legitimate" on a scam is misread; only Stage 13 can.

## 039 – Synth restyle: intense neumorphism, cool grey, keys
**Status:** Accepted (14 Nov 2026)
**Context:** After seeing the live app, the developer wanted more intense neumorphism, a header that isn't fixed, and a look inspired by hardware synthesizers such as Teenage Engineering's OP-1. Four choices were put to the developer, then a throwaway prototype was screenshotted and approved ("looks better").
**Decision:** This updates the visual parts of 036; its interaction and accessibility rules still apply.
- **Panels:** light and sunken, with deeper shadows (about 40% larger), not a dark display screen.
- **Raised means pressable:** only real buttons and links are raised, with no decorative knobs, screws or grilles.
- **Colour:** a cool aluminium grey body (`#e3e5e8`) with coloured keys: coral for the main action, charcoal for navigation, light grey for the examples.
- **Type:** JetBrains Mono for panel labels and numbers, with Nunito kept for reading text.
- **Header:** scrolls away instead of staying fixed.
- **Meter:** keys become rounded squares, and the confidence meter becomes an LED segment bar.
- **Inspiration only:** no logos, names or product shapes are copied.

All text colours were checked on the new grey and pass 4.5:1. The prototype's first coral step numbers were only 2.5:1, so they use `--link` (5.0:1). The focus ring is `#a3402a` (5.0:1).
**Alternatives considered:** A dark display screen for the text box and message (the strongest synth cue, but the developer preferred light panels); decorative hardware details, flat or raised (raised ones would break the "raised means pressable" rule from 036); keep the warm beige (less like the synth); mono everywhere (long advice text gets harder to read); keep the fixed translucent header (the developer didn't like it).
**Consequences:**
- **Fonts:** a second font file is loaded from Google Fonts.
- **Coral key edge:** the coral key is 2.50:1 against the body, as before, so its dark label and shadow carry its visibility.
- **Accessibility setting:** without a translucent header, the reduced-transparency rule is no longer needed.
- **Superseded alternative:** the "cooler neumorphic version" listed as an alternative in 036 is close to this, but differs in its coloured keys and deeper shadows.

## 040 – Stage 11 approach: reference set first, then rules alongside the model
**Status:** Accepted (14 Nov 2026)
**Context:** The developer's Stage 10 self-review found the model's reasons often unconvincing ("delivery", "STOP", "your", "new"). In the training data, requests for money lean towards genuine and "send me" appears only in genuine texts, so the "Hi mum" scam gets 91% Looks legitimate, a critical failure (026). The 94.9% test score doesn't show this, because the dataset contains almost none of today's common scams.
**Decision:** Stage 11 runs in three steps with a check-in between each: measure, decide, fix and re-measure.
- **Reference set:** about 50 messages (about 25 scams from Irish public warnings, 10 marketing, 15 made-up genuine hard cases), split evenly into a design half and a held-out half with a fixed seed. Fixes are designed only on the design half; the held-out half is scored once, at the end (as in 023).
- **Fixes in scope:** option C, hand-written warning signs such as "asks for money" or "asks you to verify details", probably in a small `app/signals` package. A sign shows as a reason and can turn a confident Looks legitimate into Unsure, but never makes a result Likely scam on its own. Also option B, leaving function words such as "your" out of the reasons shown. The details are decided in step 2, from the evidence.
**Alternatives considered:**
- **D, more training data and retraining:** would need hundreds of reliably labelled modern messages, and goes beyond the single dataset (001, 003).
- **Rules replacing the model:** they only catch what someone thought to write.
- **No changes, recorded as a limitation:** leaves a critical safety failure in place.
- **Measuring on the same messages the rules were designed on:** would inflate the results.
**Consequences:** The app becomes a hybrid, with machine learning for patterns and a few rules for dangerous cases the data missed; the report can present this openly. Adding `app/signals` is an architecture change, confirmed in step 2. Decision 025 is widened to allow made-up genuine messages, and decision 024's reference set gets built.

**Change (14 Nov 2026): scam sources.** Automatic collection from Irish public warnings found only 2 verbatim scam texts. Most warnings show examples as images (for example, Bank of Ireland's pages), and five news sites blocked automated reading. The developer chose a mix:
- **Verbatim:** texts collected by Claude, plus texts the developer copies by hand.
- **Modelled:** scams written by Claude, each based on a specific warning's description, with the source recorded, and written before any rules.

An `origin` column marks each message, and results are reported separately for each group. Rejected: verbatim only (too few, about 2 to 4); modelled only (our own wording, which may be more typical than real scams, or easier for rules we design). This widens 025 further: scams are no longer only verbatim public warnings.

## 041 – Unknown sender, warning signs, clearer reasons, threshold kept
**Status:** Accepted (14 Nov 2026)
**Context:** On the reference set's design half (27 messages, threshold 0.7), 11 of 14 scams got a warning, but all 3 missed scams were family impersonation texts rated 87–89% Looks legitimate. One of them was a real "hey mam… save this number" text. No genuine text was flagged as spam or scam, but 5 of 8 were Unsure. Reasons were often filler words. A threshold of 0.6 helped genuine texts on this half, but in training cross-validation it caught 20 of 39 dangerous mistakes, against 28 at 0.7. Applying Unsure only to Looks legitimate results would have turned 3 genuine Unsures into false alarms. The developer proposed assuming the message comes from an unknown number.
**Decision:**
- **Unknown sender:** the app assumes the sender is a number the user doesn't know. From an unknown number, asking for money is suspicious in itself.
- **Warning signs:** a new `app/signals` package finds three signs in the cleaned text: a new-number opener, asking for card details or a code, and asking for money or a payment. Each shows as a reason. If the model says Looks legitimate, any sign makes the result Unsure, with a new status `warning_signs` and no confidence. Signs never make a result Likely scam on their own.
- **Clearer reasons (option B):** terms made only of filler words are left out of the reasons shown. The model's decisions don't change.
- **Threshold:** stays at 0.7, putting safety first (026).
- **Wording:** the Looks legitimate advice becomes "No check is perfect. Don't send money or details to a number you don't know.", and the home page's helper text becomes "Paste the whole text from a number you don't recognise."
- **Known limitations, no change:** mostly-unrecognised text, link-only parcel scams, short codes, calibration, and Unsure on some genuine texts.
**Alternatives considered:**
- **A money sign without the unknown-sender assumption:** would wrongly flag genuine family requests such as G06.
- **Lowering the threshold:** large safety cost in cross-validation.
- **Applying the threshold only to Looks legitimate results:** false alarms on genuine texts.
- **Retraining:** see 040.
- **Showing the ham confidence on a warning-signs Unsure:** 89% next to Unsure reads as reassurance.
**Consequences:**
- **Genuine money requests:** these, such as G06 "Mam can you transfer me 20 for the bus", now show Unsure. That's the intended advice from an unknown number, and Unsure isn't counted as a false alarm, so no frozen labels change.
- **Interfaces:** the check result and API gain a status value (034), and the architecture gains `app/signals` (040).
- **Rules:** they only catch the phrasings they list. The held-out half tests whether they work beyond the design half.
- **Report:** states the unknown-sender scope.

## 042 – No highlighted words; "Your message" shown as plain text
**Status:** Accepted (14 Nov 2026)
**Context:** The result page highlighted the words behind each reason (033, 036). The developer's Stage 10 self-review showed those words are often unconvincing ("delivery", "new", "your"), because the model learned word statistics rather than meaning. Highlighting them suggests that those words are *why* a message is a scam, which misrepresents how the model works.
**Decision:** Remove the highlights and the "Highlighted: …" note. Keep the "Your message" panel, showing the message as plain text: it confirms what was checked and gives context for the reasons. The result page has the result card (verdict, summary, confidence, What to do), Your message, and Why we think this. The API is unchanged and still returns each reason's `term`, although the page no longer uses it.
**Alternatives considered:** Remove the whole "Your message" panel (loses the check that the right text was pasted, and the context for the reasons); keep the highlights (misleading); remove `term` from the API (an interface change for no benefit).
**Consequences:** Updates the highlight parts of 033 and 036. The `--*-mark` colour tokens and the highlight component leave the spec and the stylesheet. The reasons, including the warning signs, are now the only explanation shown.

## 043 – Reasons are named warning signs with a "why", not model words
**Status:** Accepted (15 Nov 2026)
**Context:** Reasons such as "Uses the word 'new'" or "Uses the word 'stop'" come from the model's word weights (033). They're faithful to the model, but they don't explain anything to a reader and can mislead (Stage 10 self-review, 042). The developer asked for genuine reasoning. The model has no human reasoning to show: it adds up word weights.
**Decision:**
- **The fixed list:** reasons come from a fixed list of named warning signs in `app/signals`. Each sign has a title and a short "why it matters", shown as "Title: why". The list: the three result-changing signs from 041; the three token signs (link, phone number, amount of money); and five found by word lists (winning or a prize, account or security, payment or fee, urgency, opt-out wording).
- **Order:** up to 3 reasons, result-changing signs first; for spam, the opt-out sign first.
- **Fallbacks when no sign is found:** "The wording is similar to scam texts the model learned from." (or "marketing texts"); "No common warning signs found" for Looks legitimate.
- **Results unchanged:** only the three 041 signs can change a result, so the new signs are explanation only.
- **Interfaces:** the explainer no longer uses the model's word weights. `Prediction.contributions` stays, but is unused for reasons. The API is unchanged.
**Alternatives considered:**
- **Keep model words, translated into sign types where they fit and dropped otherwise:** more tied to the model, but more complex, and some results would have no reasons.
- **Keep "Uses the word…":** faithful, but unhelpful and misleading.
- **An AI language model to write explanations:** ruled out by 011.
**Consequences:**
- **What reasons mean now:** they explain the warning signs found in a message, not the model's internal arithmetic. The fallback says plainly when only the model's learned wording made the call. The report should describe the reasons this way.
- **Signs can appear on genuine texts:** for example "Mentions your account or security" on a verification code. On Looks legitimate results they show as "Signs to be careful of", which suits the unknown-sender assumption (041).
- **Updated decisions:** this replaces 033's way of choosing reasons. The minimum strength and filler-word list (033, 041) are no longer needed.

## 044 – Hardening: cold-start message, pinned versions, security headers, health check
**Status:** Accepted (15 Nov 2026)
**Context:** Stage 12's remaining gaps, checked against the code:
- **Slow first check:** the free plan sleeps, so the first check can take up to a minute, with no explanation (020).
- **Loose versions:** `requirements.txt` allows any newer Flask, Flask-Limiter, joblib or Gunicorn, so a future deploy could break the app.
- **No security headers:** the pages send none of the standard browser protections.
- **Untested edge inputs:** odd inputs aren't tested end to end.
- **No health check:** there's no simple way to see whether the model loaded on Azure.
**Decision:**
- **Cold start:** after 5 seconds, the checking bar says "Waking up the checker, this can take up to a minute…". After 90 seconds, the request is cancelled and the generic error shows.
- **Versions:** exact pins for all five packages that the website installs.
- **Security headers:** Content-Security-Policy (our own scripts only, plus Google Fonts), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and `X-Frame-Options: DENY`, on every response.
- **Edge-case tests:** emoji, a very long word, only a link, only numbers, pasted HTML or script, and Windows line breaks.
- **Health check:** `GET /health` returns 200 `{"status": "ok"}`, or 503 `{"status": "model_unavailable"}`. It's not rate limited and carries no message data.
**Alternatives considered:**
- **No cold-start message:** people may think the site is broken.
- **A shorter timeout:** a real cold start could be cancelled.
- **Pinning every dependency, including indirect ones:** more work than a prototype needs.
- **Strict-Transport-Security:** Azure already enforces HTTPS (037), and the header can make local testing awkward.
- **A health check that's always 200:** monitors couldn't tell when the model failed.
**Consequences:** No change to how messages are classified, so the reference-set results stay the same. Google Fonts must stay allowed in the policy, or the page falls back to system fonts. Indirect dependencies can still change between deploys.

## 045 – Remove the unused contributions field from Prediction
**Status:** Accepted (23 Nov 2026)
**Context:** `Prediction.contributions` held each term's contribution to each class (033), for the explainer's word reasons. Since 043, reasons come from warning signs, so nothing uses it. It was still calculated on every check.
**Decision:** Remove `contributions` from `Prediction`, along with the classifier code that calculated it.
**Alternatives considered:** Keep it, in case reasons ever return to model words; keep it but document it as unused.
**Consequences:** The Classify interface becomes cleaned text → `Prediction(label, probabilities, recognised_terms)`. Results, reasons and the API are unchanged.

## 046 – Retrain with modern data: Smishtank + made-up genuine texts (model v2)
**Status:** Accepted (23 Nov 2026).
**Answers to the open questions (developer, 23 Nov 2026):**
1. **Encoding:** each line of the Smishtank file is decoded as UTF-8 if it's valid, otherwise as cp1252 with replacement. 6 lines are clean UTF-8 and 470 need cp1252. 2 lines contain both, and their emoji come out garbled (accepted).
2. **Labels:** any category **containing** "Advertisement" is `spam`, so "Job Advertisement" counts as advertising here. That gives 282 spam and 780 smishing. This replaces the draft's exact-match rule.
3. **Licence:** where the file came from and its terms weren't stated. So the raw Smishtank file stays **out of the public repo** (it's in `.gitignore`), and `data/README.md` cites it and explains how to obtain it. The trained model file is committed as before. Tests that need the raw file are skipped when it's missing.
4. **Split:** the original dataset's messages keep v1's original split, so its test messages stay unseen by both models. The two new sources are split 80/20, stratified by label and source, with seed 42. Results are reported per source. The original-source test messages were already scored once in Stage 3, and that's noted.
**Context:** v1 learned from one 2022 dataset of mostly older UK and Indian texts (001, 003). The Stage 10 self-review and the Stage 11 reference set showed it misses modern scams such as "Hi mum", parcel and bank-login texts, and puts many modern genuine texts into Unsure (041). In Stage 11 no usable newer dataset was found: Smishtank had no stated data licence and a broken download link. The developer has now obtained:
- **`data/smishtank_2024.csv`:** Timko and Rahman (2024), "Smishing Dataset I: Phishing SMS Dataset from Smishtank.com", CODASPY '24, doi 10.1145/3626232.3653282. 1,062 phishing texts with a "Message Categories" field, in a mixed encoding (mostly cp1252, plus about 20 UTF-8 emoji).
- **`data/genuine_modern.csv`:** 150 modern genuine texts, made up by Claude and reviewed by the developer (025). They balance the new scams, so the model doesn't learn that any modern-style text is a scam.
**Decision (draft):**
- **Sources:** train model v2 on all three sources combined: Mishra & Soni 2022, Smishtank 2024 and the made-up genuine texts.
- **Labels:** Smishtank rows whose category contains "Advertisement" (including "Job Advertisement") are `spam`, and every other row is `smishing` (developer's rule; see answer 2). The made-up genuine rows are all `ham`.
- **Cleaning:** the existing cleaning, deduplication and conflict removal (029, 031), applied across all sources, with a `source` column so results can be reported per source.
- **Evaluation:** a new 80/20 split stratified by label and source (method subject to open question 4); `C` chosen by 5-fold cross-validation on training data only; the new test set scored once. v1 and v2 are compared on that test set (per source), on both reference-set halves, and on the Unsure rate.
- **Model files:** `model_v2.*`, with v1 kept. The app switches to v2 only after the developer reviews the comparison.
- **Unchanged:** the model type, the warning signs and the 0.7 threshold. The threshold is re-checked by cross-validation and changed only with approval.
- **The reference set** stays frozen and is never used for training.
**Alternatives considered:**
- **Keep v1:** no improvement on modern texts.
- **Add Smishtank without genuine texts:** risks false alarms on modern genuine texts.
- **The synthetic Mendeley dataset:** AI-written, so the model may learn its style.
- **The Super SMS Dataset:** no download link or licence found.
- **Character n-grams or calibration at the same time:** mixing changes would hide which one helped. The earlier experiment showed only a small gain at equal safety.
**Consequences (expected, to confirm with results):**
- **Better scam detection:** recall on modern scams should improve, and the model will have seen today's parcel, bank, toll and account texts.
- **Class balance shifts:** many more scams (+804) than modern genuine texts (+150). Per-source results show whether genuine texts are flagged more often.
- **Made-up genuine texts:** written by one author, so the model may partly learn that writing style. That's a limitation for the report.
- **Not a pure benchmark:** the original-source test messages were already scored once in Stage 3, and the reference set's held-out half was scored in Stage 11. So v1 and v2 comparisons on them are useful but not perfectly clean, and the report should say so.
- **Licence:** must be confirmed before the Smishtank file is committed to the public repo (open question 3).
- **Supersedes the single-dataset scope of 001 and 003** for v2.

## 047 – Fewer Unsure results: group spam and scam; reword Unsure as "Be careful"
**Status:** Accepted (23 Nov 2026)
**Context:** With model v2, cross-validation on its training data (5,465 messages) showed 20.7% of results Unsure at the 0.7 threshold, including 43% of Smishtank scams and 69% of modern genuine texts. The developer pointed out that users get little value from Unsure. 490 of the 1,131 Unsure results were cases where the model was sure a text was spam or a scam, but not which. The rule (005, 034) required one label to reach 0.7 on its own. Lowering the threshold to 0.6 cut Unsure to 11.2%, but nearly doubled confident misses (20 to 36).
**Decision:**
- **The new rule:** keep the 0.7 threshold, but ask "genuine or unwanted?" first:
  - P(genuine) ≥ 0.7 → Looks legitimate.
  - P(spam) ≥ 0.7 → Marketing spam.
  - P(spam) + P(scam) ≥ 0.7 → **Likely scam**, the safer warning when it's unclear which kind of unwanted text it is. Its confidence is P(spam) + P(scam).
  - Otherwise → Unsure.
- **Unchanged:** the no-recognised-terms and warning-sign rules (032, 041) still apply first.
- **Wording:** the Unsure verdict reads **"Be careful"**, and its summary reads "We can't rate this one confidently, so treat it with caution." The internal label `unsure`, the API and the colours are unchanged.
**Alternatives considered:**
- **Threshold 0.6:** confident misses rise from 20 to 36.
- **Group spam and scam but show whichever is likelier:** 110 real scams would be shown as Marketing spam, whose advice says it's "not a scam".
- **Apply the threshold only when the best guess is Looks legitimate:** 82 genuine texts flagged.
- **Keep the current rule:** 1 in 5 results Unsure.
**Consequences (cross-validation, v2):**
- **Fewer Unsure results:** down from 20.7% to 11.7% (Smishtank 43% → 9%, modern genuine 69% → 57%), with confident misses **unchanged at 20**.
- **More genuine texts warned about:** up from 14 to 42 (about 1%, within the ≤5% target of 010).
- **Marketing shown as Likely scam:** up from 16 to 226, which over-warns rather than reassures (026).
- **Modern genuine texts stay often Unsure:** that needs more genuine training data (future work).
- **Updates to earlier decisions:** the single-label rule of 005 and 034, and the Unsure wording of 036.
- **Reference set, finished app (v2 with this rule, against v1 with the old rule):**
  - **Fewer "Be careful" results:** 28 of 53 down to 11.
  - **More scams named outright:** design half 8 → 11, held-out half 5 → 12. Still no scam missed.
  - **But 3 of the 15 hard genuine texts are now shown as Likely scam:** a new SIM, a sign-in code and an electricity bill. These account or service texts resemble Smishtank's fake account alerts. That's a known limitation for the report, and more genuine training data is the fix.

## 048 – 18 more genuine appointment texts; retrain as model v3
**Status:** Accepted (8 Dec 2026)
**Context:** In user testing (`docs/user-testing.md`), a genuine dentist reminder ("Hi, this is Riverside Dental. Just a reminder of your check-up on Tuesday at 10:30. Reply C to cancel.") was rated Likely scam at 72% by model v2, with only the fallback reason "The wording is similar to scam texts the model learned from." All 5 participants noticed it, rated it lowest for clarity (2.6/5) and reasons (1.2/5), and said a false alarm like this would destroy their trust. It was the only HIGH finding.
**Decision:**
- **More data:** add 18 made-up genuine appointment texts (dentists, GPs, physio, opticians, pharmacy, vet, beautician and similar) to `data/genuine_modern.csv` as M151–M168, label `ham`, category `appointment`, origin `made_up`. Appointments go from 20 to 38 of 168 genuine texts.
- **New model:** retrain as **model v3** with the same pipeline and splits as v2 (046). The app uses v3; v1 and v2 stay in `models/` for comparison.
**Alternatives considered:**
- **A rule for appointment texts** (for example, "reminder" plus a time means Looks legitimate): rejected, because the developer wants results to come from the ML model. A rule would also be easy for scammers to copy.
- **Ship as is and record a known limitation:** rejected, because users said it would destroy their trust.
**Consequences:**
- **Chosen C changed from 1 to 10** (cross-validated macro F1 0.8632 at C=10, against 0.8585 at C=1). A higher C means less regularisation, so probabilities are more extreme: fewer Unsure results, but confident mistakes are possible too.
- **Cross-validation (training data, so not an exact like-for-like, because v3 has 15 more training texts):** scams caught 94.0% → 94.5%; false alarms on genuine texts 2.1% → 1.5%.
- **The two test dentist texts:** Riverside Dental 72% Likely scam → 80% Looks legitimate; Lakeview Dental 71% Likely scam → 73% Looks legitimate. Two appointment-style scams (fake HSE booking link, An Post customs fee) are still Likely scam, at higher confidence (93%, 99%).
- **Reference set, design half (v2 → v3):** genuine texts correct 2 → 5 of 8, Be careful 5 → 3, Likely scam false alarms 1 → 0 (the new SIM text). Scams and marketing unchanged: none missed. The held-out half wasn't scored.
- **The improvement is probably flattering:** the same author wrote the new training texts and the test messages, so they share wording ("Reply C to cancel", "Just a reminder of your..."). Real appointment texts from other senders may still be flagged.
- **Splits:** adding rows changes which modern texts land in the test set, so v2's and v3's test scores on the new sources aren't on identical messages. Mishra's test set is unchanged (046).

## 049 – Reasons name their warning sign; extra advice for family-style "new number" texts
**Status:** Accepted (8 Dec 2026)
**Context:** In user testing (`docs/user-testing.md`, finding 3), the "Hi Mam, my phone broke so this is my new number…" text showed "Be careful" with the advice "Contact the organisation using a number or website you already know." The sender claims to be family, not an organisation, which confused Mary and Aoife. The page couldn't tell which warning sign was found: the API only returned each reason's matched words (`term`) and its text.
**Decision:**
- **Interface change:** each reason from `POST /api/check` becomes `{sign, term, text}`. `sign` is the warning sign's name from `app/signals` (for example `new_number`, `link`, `money_request`), or `null` for a fallback reason. In `app/explainer`, `Reason` gets `sign: str | None = None` as its last field, so existing code that builds a `Reason` still works.
- **Advice in the page:** `index.html` has a hidden list of advice keyed by sign name. So far there's one item, for `new_number`: "If it claims to be someone you know, call them on their usual number or check in person. Never send money first." `check.js` adds the advice for each matching sign as the first "What to do" item, whatever the result, copied with `textContent` (never as HTML).
- **The result itself is unchanged:** the "Hi Mam" text stays "Be careful". Dan and Cian expected Likely scam, but that would need a new rule, and the developer wants results to come from the ML model (as in 041, where a sign never makes a result Likely scam on its own).
**Alternatives considered:**
- **Match the reason's text in the page:** no interface change, but fragile: rewording a reason in `app/signals` would silently stop the advice appearing.
- **Change the result to Likely scam for family-style texts:** rejected, as above.
**Consequences:**
- **Interface change** to `POST /api/check` (recorded in `CLAUDE.md`). It only adds a field, so a client that ignores `sign` keeps working.
- **Advice can be added for other signs** by adding an item to the hidden list, with no script change.
- **Advice wording lives in the page,** next to the other "What to do" text, not in `app/signals`.
- **Checked in headless Chrome:** the "Hi Mam" text shows the family advice first on Be careful; a family-style text with a link shows it first on Likely scam; the dentist reminder shows no extra advice.

## 050 – Say that replying STOP is normally free
**Status:** Accepted (8 Dec 2026)
**Context:** In user testing (`docs/user-testing.md`, finding 4), Tom (66, very low phone confidence) worried that replying STOP to a marketing text would cost money. The Marketing spam advice said only "Only reply STOP if it's from a company you recognise."
**Decision:** on the Marketing spam result, the line becomes "Only reply STOP if it's from a company you recognise. Replying STOP to a real company is normally free and stops their messages." Changed in `index.html`, `docs/ui-design.md` and the wording test.
**Alternatives considered:**
- **A separate "What to do" item:** keeps lines shorter, but splits one piece of advice in two.
- **Leave it:** rejected, because a less confident user could ignore the advice or worry for no reason.
**Consequences:**
- **Wording only:** no change to results, the API or the script.
- **"Normally" is deliberate:** the app can't check who sent a text or what a reply would cost, so the line doesn't promise it's always free, and it stays conditional on recognising the company.

## 051 – Final clean-up: keep only model v3's file; remove leftover code and redundant tests
**Status:** Accepted (8 Dec 2026)
**Context:** Before submission, the developer wanted the code to be the final version only. Models v1 and v2 were kept for comparison (046, 048), but the app only loads v3. Some code and tests only served v1, and some tests checked exactly what another test already covered.
**Decision:**
- **Model files:** `model_v1` and `model_v2` (`.joblib` and `.sha256`) are removed. Their `*_metrics.json` files stay in `models/` as the record of earlier results.
- **Training:** `train_and_evaluate()` (v1's Mishra-only run) is removed. `prepare_data`, `split_data` and `original_test_texts` stay, because v3's training keeps v1's Mishra test messages out of training (046). Retraining with `python -m training.train` gives exactly the same probabilities as the committed v3.
- **Reference script:** `training/evaluate_reference.py` scores the app's `MODEL_VERSION` instead of v1.
- **Classifier:** builds a message's TF-IDF features once per check instead of twice. Same results, same interface.
- **Tests:** v1-era and redundant tests removed (364 → 341), including the Stage 0 placeholders and checks for features removed earlier (highlights, the translucent header). The save-model tests now run the current training pipeline. The two reference-set overlap tests became one, which checks every training source that's present. Every AI-failure test, project-rule test and mock-classifier test stays.
- **Page:** the unused `.small` CSS class and `data-theme` attributes are removed.
**Alternatives considered:** keep v1 and v2 for comparison (046, 048): their metrics files already record the comparison, and the files were never loaded by the app.
**Consequences:**
- **Behaviour unchanged:** the same 9 messages and 4 error cases give byte-for-byte identical results before and after.
- **Earlier model files** are no longer in the project folder, but they can be restored from the Git history if they're ever needed.
- **Updates earlier decisions:** 046 and 048 said v1 and v2 were kept.

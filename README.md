# SMS Scam Detector

A web app that checks a pasted text message and rates it as **Looks legitimate**, **Marketing spam** or **Likely scam**, with a confidence level and the reasons. When it can't rate a message confidently, it shows **Be careful** (API label `unsure`, decision 047). Messages are never stored.

**Live:** https://sms-scam-detector-ie.azurewebsites.net · **Design decisions:** [docs/decisions.md](docs/decisions.md) · **Build plan and stages:** [plan.md](plan.md)

Built and tested with Python 3.13.

## Setup

**Windows (PowerShell):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

`requirements.txt` holds only what the website needs (it's what Azure installs). `requirements-dev.txt` adds pandas and pytest for training and tests.

## Run the tests

```powershell
pytest
```

One command runs all ~360 tests. Each component has its own test file in `tests/` (for example `test_classifier.py`, `test_check_service.py`, `test_api.py`).

## Swap the AI component for the mock

The check service is given its classifier rather than creating one, so swapping the real model for the mock is one line:

```python
from app import create_app
from app.classifier import MockClassifier

app = create_app(classifier=MockClassifier())   # instead of create_app()
```

`MockClassifier` has the same `classify` interface as the real model and returns a fixed answer (by default, Looks legitimate), so no model file is needed. The tests use it this way; see `tests/test_check_service.py` and `tests/test_api.py`.

## The model

The app uses **model v3** (`models/model_v3.joblib`), trained on three sources: the Mishra & Soni 2022 dataset, the Smishtank 2024 phishing texts, and 168 made-up modern genuine texts (decisions 046, 048). v3 is v2 plus 18 genuine appointment texts, added after user testing found a false alarm on a dentist reminder. Models v1 and v2 are kept for comparison. To retrain:

```powershell
python -m training.train
```

This needs `data/smishtank_2024.csv`, which isn't in the repo because no data licence could be confirmed. See `data/README.md` for how to obtain it. It writes `models/model_v3.joblib`, its checksum and its metrics. `python -m training.evaluate_reference` scores the reference set's design half. Note: run this way, it scores **model v1**, not the app's model; to score v3, pass it in through the script's `service` argument (as done in Stage 13).

## Run the app

```powershell
.venv\Scripts\Activate.ps1
flask --app app run
```

Then open http://127.0.0.1:5000 in a browser. (Locally this uses Flask's development server; Azure uses Gunicorn, which doesn't run on Windows.)

## Deploy to Azure

The app runs on Azure App Service, free F1 plan, Linux, Belgium Central (decision 037). Live address: https://sms-scam-detector-ie.azurewebsites.net

**Azure for Students only allows certain regions.** Check yours with:

```powershell
az policy assignment list --query "[].{name:displayName, regions:parameters.listOfAllowedLocations.value}" -o json
```

On this account they were `germanywestcentral`, `spaincentral`, `francecentral`, `belgiumcentral` and `denmarkeast`. The free F1 plan also needs quota in the region: France Central had none, Belgium Central worked. If a region says "Current Limit (F1 VMs): 0", try another allowed one.

### First time

```powershell
# 1. Install the Azure CLI once, then open a NEW PowerShell window so it's on PATH
winget install Microsoft.AzureCLI

# 2. Sign in (opens a browser)
az login

# 3. Names used below
$app  = "sms-scam-detector-ie"
$rg   = "rg-sms-scam-detector"
$plan = "plan-sms-scam-detector"

# 4. Create the resource group, the free Linux plan and the web app
#    (the group only holds information, so its region doesn't matter; the plan's must be allowed)
az group create --name $rg --location northeurope
az appservice plan create --name $plan --resource-group $rg --sku F1 --is-linux --location belgiumcentral
az webapp create --name $app --resource-group $rg --plan $plan --runtime "PYTHON:3.13" --startup-file gunicorn

# 5. HTTPS only, and install requirements.txt on Azure during each deploy
az webapp update --name $app --resource-group $rg --https-only true
az webapp config appsettings set --name $app --resource-group $rg --settings SCM_DO_BUILD_DURING_DEPLOYMENT=true
```

If `az webapp create` says the runtime isn't valid, list the available ones with `az webapp list-runtimes --os linux` and use the Python 3.13 entry.

### Deploy (first time and every update)

Only committed files are deployed, so commit first.

```powershell
git archive --format=zip --output deploy.zip HEAD
az webapp deploy --name $app --resource-group $rg --src-path deploy.zip --type zip
Remove-Item deploy.zip
```

The first deploy takes a few minutes while Azure installs the requirements.

### Check it works

```powershell
.venv\Scripts\Activate.ps1
python scripts/smoke_test.py https://sms-scam-detector-ie.azurewebsites.net
# Last: checks the 21st check is refused (uses up this hour's 20 checks)
python scripts/smoke_test.py https://sms-scam-detector-ie.azurewebsites.net --rate-limit
```

To confirm no message text reaches the logs, turn on the app's log stream, check a message in the browser, and watch:

```powershell
az webapp log config --name $app --resource-group $rg --docker-container-logging filesystem
az webapp log tail --name $app --resource-group $rg
# Ctrl+C to stop, then turn the log stream off again:
az webapp log config --name $app --resource-group $rg --docker-container-logging off
```

The free plan sleeps after about 20 minutes idle, so the first visit afterwards is slow. Before a demo, wake it by opening https://sms-scam-detector-ie.azurewebsites.net/health a minute early: it shows `{"status": "ok"}` once the model has loaded, or `{"status": "model_unavailable"}` if something went wrong.

## Project structure

| Folder | Component | Purpose |
| --- | --- | --- |
| `app/web` | Web UI | Check and result pages, styles and script |
| `app/api` | REST API | `POST /api/check`, input validation, rate limiting |
| `app/check_service` | Check service | Runs a check; applies the Be careful rules and warning signs |
| `app/preprocessor` | Text preprocessor | Cleans message text (links, phone numbers and money become tokens) |
| `app/classifier` | Classifier (AI component) | Loads the ML model and classifies text; includes a mock with the same interface |
| `app/explainer` | Explainer | Turns a result into up to 3 reasons people can read |
| `app/signals` | Warning signs | Hand-written warning signs and why they matter (decisions 040, 041, 043) |
| `training/` | Retraining (run by hand) | Loads and cleans the dataset, trains, evaluates and saves the model; scores the reference set |
| `models/` | Model store | The saved model, its checksum and its metrics |
| `scripts/` | Smoke test | Checks a deployed site works (`scripts/smoke_test.py`) |
| `data/` | Data | Training dataset and the Stage 11 reference set |
| `tests/` | Tests | One test file per component |
| `docs/` | Documentation | Decisions, UI design spec, learning log, self-review |

`create_app()` in `app/__init__.py` connects the components. Each package's `__init__.py` lists what other packages may use from it; packages only talk through those names.

## Prototype vs target architecture

| Component | In the target design | In the prototype | Label | Why |
| --- | --- | --- | --- | --- |
| Web UI | Check, result and problem-with-input pages that call the API | The same pages, plus example messages (`app/web`) | Built | Part of the core check workflow (019) |
| REST API: `POST /api/check` and input validation | Validates input and returns `{label, confidence, status, reasons}` | The same endpoint and checks (`app/api`) | Built | Part of the core check workflow (019) |
| Rate limiting | A limit on checks per client (013) | One fixed limit: 20 checks an hour per IP address, counted in memory (035, 037) | Simplified | Counting in memory suits one free-tier server (019, 035) |
| Check Service | Runs a check and applies the Be careful rules | The same (`app/check_service`) | Built | Part of the core check workflow (019) |
| Text Preprocessor | Cleans the text | The same (`app/preprocessor`) | Built | Part of the core check workflow (019) |
| Classifier | ML model inside the app, no external AI service (009, 011) | TF-IDF + logistic regression, model v3 (`app/classifier`) | Built | Part of the core check workflow (019) |
| Explainer | Up to 3 reasons for a result | Up to 3 named warning signs with why they matter, or a fallback (`app/explainer`, 043) | Built | Part of the core check workflow (019) |
| Warning signs | Hand-written signs added to the architecture after Stage 11 (041, 043) | The same (`app/signals`) | Built | The model alone missed family-impersonation scams (041) |
| Model Store | Model files in Azure Blob Storage (017, proposed) | The model file ships with the app in `models/`, checked against its checksum | Simplified | Only the storage behind Load model changes (019) |
| Retraining Pipeline | A monthly job, approved by a person before going live (016) | A training script run by hand (`python -m training.train`) | Simplified | A person still runs and checks every retrain; only the schedule is dropped (016, 019) |
| Feedback API: `POST /api/feedback` | "Report a wrong result" (014) | Not built | Deferred | Feedback loop is target design only (014, 019) |
| Feedback Service | Handles reports, with opt-in consent and redaction (014, 015) | Not built | Deferred | Feedback loop is target design only (014, 019) |
| Feedback Store | Reported messages in Azure SQL Database (015, 017, proposed) | Not built | Deferred | Feedback loop is target design only (014, 019) |
| Monitoring | Application Insights: response times and error rates, never message text (018, proposed) | App Service's built-in logs, plus a `/health` check (044) | Deferred | App Service's built-in logs are enough for the prototype (018, 019) |
| Hosting | Azure App Service, able to run several copies behind a load balancer (008) | Free F1 tier, one instance, one Gunicorn process (020, 037) | Simplified | Free with Azure for Students; more processes would multiply the in-memory rate limit (007, 020, 037) |

The prototype keeps the target's logical architecture (the same components and interfaces) and only simplifies the physical deployment: one free-tier App Service instance with the model file bundled, instead of separate Azure storage, database and monitoring services. The reasoning behind each label is in [docs/decisions.md](docs/decisions.md).

## Path to production

**What would break first under real load**
- **The rate limit.** It's counted in memory (decisions 035, 037), so it's only correct with one Gunicorn process on one instance. Each extra process or instance would keep its own count, multiplying the 20-checks-an-hour limit.
- **The free F1 tier.** It sleeps after about 20 minutes idle and is slow to wake (the page shows "Waking up the checker…", decision 044), and it has a daily CPU quota (020). With one process and 4 threads, only a few checks can run at once (037).
- **Memory per process.** Each process loads its own copy of scikit-learn and the model: about 160 MB, almost all of it scikit-learn (the model itself adds about 2 MB). Adding processes uses up a small tier's memory quickly.

**What I would split out first, and why**
- **The classifier, as its own service,** behind the Classify interface it already has (decision 006 kept this option open), so it can scale and be updated on its own. The check service wouldn't change: `create_app()` would pass it a small client with the same `classify()` method, which calls the model service over HTTP instead of running the model in the same process. That client needs timeouts and the existing "checker unavailable" fallback. The cleaned message text would now cross the network, so it must stay inside our own Azure setup, over HTTPS, and never be logged (011, 012).

**What else would change**
- **A shared rate-limit store,** such as Redis, so every process and instance counts together (037).
- **A paid App Service tier** with more than one instance behind the load balancer (008), and Always On so it doesn't sleep.
- **Application Insights** for response times and error rates, never message text (018).
- **The deferred "report a wrong result" feedback service and store,** with opt-in consent and redaction (014, 015). Reports would feed the monthly, human-approved retraining (016) rather than go straight into the model, because users often don't know whether a text really was a scam (028).

## Data

SMS Phishing Dataset for Machine Learning and Pattern Recognition – Mishra, S. and Soni, D. (2022), Mendeley Data, doi: 10.17632/f45bkkt8pr.1. Licensed CC BY 4.0.

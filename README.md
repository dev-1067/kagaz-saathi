# Kagaz Saathi (कागज़ साथी)

**Got a strange message? Ask Kagzi first.** Paste any SMS, WhatsApp message, bill or notice (or upload a photo). Kagaz Saathi
tells you if it is genuine, suspicious or a scam, lists the exact reasons, explains it in **English, Hindi or Marathi** with
voice, tells you what to do next (and by when), offers one-tap reporting to **1930 / Chakshu**, and can alert a family member.

**Also inside:** *Scam X-ray* (the exact words behind each reason, highlighted), *Money already gone?* (1930 first, steps by payment type and a ready complaint, nothing leaves the device), and *Practice: scam or real?* rounds for parents.

Built by Team HackBots for the *Campus to Cloud Hackathon sponsored by AWS* (Techfest, IIT Bombay 2026-27).

## Run it locally (no account, no internet needed)
```powershell
pip install -r requirements-dev.txt        # only for training and tests; the app itself is Python standard library + SQLite
python -m kagaz.server                     # http://localhost:8030
```
Open http://localhost:8030 and click **Try the live demo**, or create an account. Three demo personas (Parent, Student, Family) have seeded history.

## What is inside
| Part | Where | Notes |
|---|---|---|
| Classifier | `model/`, `kagaz/notice_model.json` | TF-IDF (char 2-5 + word 1-2) + logistic regression trained by SGD epoch by epoch; exported to pure Python (no numpy at run time) |
| Analyzer | `kagaz/analyzer.py` | Model + transparent rules (asks for OTP/PIN, fee first, threat, secrecy, remote-access app, fake/short links). Every verdict lists its reasons |
| Content | `kagaz/content.py` | Explanations in English, Hindi, Marathi (fixed text, nothing translated at run time); helplines; official-domain list |
| Web app | `web/`, `kagaz/server.py` | Landing page, sign-up/sign-in, dashboard, checker, history, family circle, scam guide, helplines, accuracy page |
| Storage | `kagaz/store.py`, `infra/dynamo_store.py` | SQLite locally, DynamoDB on AWS (same interface). Salted PBKDF2 passwords, HttpOnly sessions |
| AWS | `infra/` | Lambda Function URL + DynamoDB + CloudWatch, one SAM template (optional SES). **Deployed and tested live.** See `infra/DEPLOY.md` |

## Results (all reproducible)
| Test | Result |
|---|---|
| **Frozen set 7: 100 messages (50 scam, 50 real) written before the last round of work, never trained or tuned on** | **97% correct** (previous version: 83%). 49/50 scams flagged (42 "scam", 7 "suspicious"); 48/50 real messages left alone, 2 "suspicious", **0 called "scam"** |
| 16-way classifier alone, 150 template-style messages not used for training | 100% (an easy test: use the row above) |
| Development sets (stress sets 1 to 4 and set 6, 154 messages), used to find and fix weaknesses | All scams flagged in stress sets 1 to 4, no real message called "scam" |
| Evasion test: 6 safe-sounding sentences pasted onto 223 known scams (1,338 variants) | 0 become "genuine" (`python model/eval_evasion.py`) |
| Unit + API + AWS-mock tests | 41 pass (`python -m pytest tests --ignore=tests/e2e.py`) |
| Browser test of every page and button (Chromium) | 14 steps, 0 console errors (`python tests/e2e.py`, server running) |

**Honest limits.** Every test message, including the frozen set, was written by the team that built the model, so real-world accuracy
will be lower on new scam styles. The AWS stack passes tests against a *mock* of AWS (moto) and the
browser test was run against the **real deployment** (Lambda + DynamoDB, Sydney); Textract is blocked on Free-plan accounts, so photos are read in the browser. Hindi and Marathi text has not been reviewed by a native speaker.
Abuse protection: per-network and per-account rate limits stored in the database (SQLite / DynamoDB), 30 KB request cap. Share target: install the site to the phone home screen and share a WhatsApp message to it. A wrong verdict is possible; the app always says to verify in the official app and to call 1930 if money was lost.

## Reproduce training
```powershell
python model/make_fresh_test.py   # frozen test + dev sets (written for this project)
python model/make_data.py         # training templates -> model/data/train.jsonl
python model/train.py             # trains, picks settings on dev only, scores the test set once, exports the model
python model/make_stress.py ; python model/eval_stress.py
python model/make_blind7.py ; python model/eval_blind7.py
```

## Deploy to AWS
See [`infra/DEPLOY.md`](infra/DEPLOY.md). You create the AWS account and student verification yourself; the package and template are ready.

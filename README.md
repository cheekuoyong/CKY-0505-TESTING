# Social Media Tracker

Track and analyze accounts across **X (Twitter)**, **Instagram**, and **Threads** in one unified dashboard.

## Features

- Fetch recent posts from multiple accounts per platform
- Combined timeline sorted by recency
- Analysis: engagement stats, sentiment, trending keywords & hashtags, posting heatmap, cross-platform themes, top posts
- Rich terminal output + JSON + HTML report

## Quick Start (Demo — no API keys needed)

```bash
cd social_media_tracker
pip install -r requirements.txt
python -m textblob.download_corpora   # for sentiment analysis
python demo.py
```

## Setup with Real API Keys

### 1. Copy and fill in credentials

```bash
cp .env.example .env
# Edit .env with your credentials
```

### 2. Get API access

| Platform | Where to get credentials |
|---|---|
| **X / Twitter** | [developer.twitter.com](https://developer.twitter.com) → Create App → Bearer Token (Free tier: 500k reads/month) |
| **Instagram** | Provide `IG_USERNAME` + `IG_PASSWORD` for personal accounts via instagrapi, OR use [Meta Graph API](https://developers.facebook.com/docs/instagram-api) for business accounts |
| **Threads** | [developers.facebook.com/docs/threads](https://developers.facebook.com/docs/threads) → Create App → Get Access Token |

### 3. Configure accounts to track

Edit `config.yaml`:

```yaml
accounts:
  x:
    - elonmusk
    - OpenAI
  instagram:
    - natgeo
    - nasa
  threads:
    - zuck
    - mosseri
```

### 4. Run

```bash
# All platforms
python main.py

# Specific platforms only
python main.py --platforms x ig

# Override accounts on the fly
python main.py --accounts @nasa @ESA

# Recurring — runs every 60 min (set in config.yaml)
python main.py --schedule

# Analyze cached data without re-fetching
python main.py --report-only
```

## Output

```
reports/
  report_20260505_120000.json   ← full machine-readable analysis
  report_20260505_120000.html   ← visual dashboard (open in browser)
data/
  combined_20260505_120000.json ← raw post data
```

## Project Structure

```
social_media_tracker/
├── main.py               # CLI entry point
├── demo.py               # Demo mode (mock data)
├── config.yaml           # Accounts & settings
├── requirements.txt
├── trackers/
│   ├── base_tracker.py   # Post dataclass + BaseTracker
│   ├── x_tracker.py      # X / Twitter v2 API
│   ├── instagram_tracker.py  # Instagram (instagrapi)
│   └── threads_tracker.py    # Threads API
├── analyzer/
│   ├── data_combiner.py  # Merge & persist posts
│   └── insights.py       # Analysis engine
└── utils/
    ├── config_loader.py
    └── reporter.py       # Terminal + HTML + JSON output
```

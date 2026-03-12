# Niche Intelligence Dashboard

Stats-first approach to faceless content creation. Analyze trends before producing content.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run analysis
python niche_analyzer.py
```

## Features

- Google Trends analysis (no API key needed)
- Reddit engagement tracking (optional)
- Opportunity scoring algorithm
- CSV export for further analysis

## Setup (Optional Reddit Integration)

1. Create Reddit app at https://www.reddit.com/prefs/apps
2. Copy `config.example.json` to `config.json`
3. Add your credentials

## How It Works

The opportunity score (0-100) combines:
- Current search interest (30%)
- Average interest over time (20%)
- Trend direction bonus (20 points if rising)
- Reddit engagement (30% if configured)

## Output

Results ranked by opportunity score, showing:
- Which niches are trending up
- Current vs average interest
- Reddit engagement metrics
- Volatility indicators

Use this data to decide what content to create before investing time in production.

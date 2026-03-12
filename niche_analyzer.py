#!/usr/bin/env python3
"""
Niche Intelligence Dashboard
Optimized for: Gen Z | Educational + Storytelling + Mystery/Dark content
"""

import pandas as pd
from pytrends.request import TrendReq
import praw
from datetime import datetime
import time
from typing import List, Dict

# ─────────────────────────────────────────────
# 🎯 YOUR OPTIMIZED NICHE LIST
# Short keywords (1-3 words) = reliable Trends data
# Curated for Gen Z + Mystery/Dark/Educational
# ─────────────────────────────────────────────
TARGET_NICHES = [
    'true crime',
    'dark history',
    'dark psychology',
    'conspiracy theories',
    'cults',
    'ancient mysteries',
    'brain facts',
    'corporate fraud',
    'survival stories',
    'rare diseases',
]

# ─────────────────────────────────────────────
# Bonus: sub-keywords per niche for deeper research
# ─────────────────────────────────────────────
NICHE_SUBTOPICS = {
    'true crime':          ['cold case murders', 'missing persons mystery', 'unsolved disappearances'],
    'dark history':        ['historical atrocities', 'forgotten history', 'history they dont teach'],
    'dark psychology':     ['manipulation tactics', 'persuasion psychology', 'psychological tricks'],
    'conspiracy theories': ['government secrets', 'conspiracy explained', 'cover up stories'],
    'cults':               ['brainwashing techniques', 'cult survivor stories', 'cult documentary'],
    'ancient mysteries':   ['lost civilizations', 'ancient egypt secrets', 'unexplained ruins'],
    'brain facts':         ['neuroscience facts', 'psychology mind tricks', 'how brain works'],
    'corporate fraud':     ['CEO crimes exposed', 'business crime cases', 'financial scandal'],
    'survival stories':    ['extreme survival cases', 'survival psychology', 'real survival stories'],
    'rare diseases':       ['medical mystery cases', 'unexplained conditions', 'rare disease stories'],
}


class NicheAnalyzer:
    def __init__(
        self,
        reddit_client_id: str = None,
        reddit_client_secret: str = None,
        reddit_user_agent: str = None
    ):
        self.pytrends = TrendReq(hl='en-US', tz=360)

        self.reddit = None
        if reddit_client_id and reddit_client_secret:
            self.reddit = praw.Reddit(
                client_id=reddit_client_id,
                client_secret=reddit_client_secret,
                user_agent=reddit_user_agent or 'NicheAnalyzer/1.0'
            )

    # ──────────────────────────────────────────
    def analyze_google_trends(
        self, keywords: List[str], timeframe: str = 'today 3-m'
    ) -> pd.DataFrame:
        """Fetch Google Trends interest data in batches of 5."""
        results = []

        for i in range(0, len(keywords), 5):
            batch = keywords[i : i + 5]
            try:
                self.pytrends.build_payload(batch, timeframe=timeframe)
                iot = self.pytrends.interest_over_time()

                if not iot.empty:
                    for kw in batch:
                        if kw in iot.columns:
                            series = iot[kw]
                            # Momentum: compare last 2 weeks vs previous 6 weeks
                            # Clamp denominator to minimum of 5 to avoid near-zero explosion
                            recent   = series.iloc[-2:].mean()
                            previous = series.iloc[-8:-2].mean() if len(series) >= 8 else series.mean()
                            denom    = max(abs(previous), 5)
                            momentum = ((recent - previous) / denom) * 100  # % change, clamped

                            results.append({
                                'keyword':          kw,
                                'avg_interest':     round(series.mean(), 1),
                                'current_interest': round(series.iloc[-1], 1),
                                'momentum_pct':     round(momentum, 1),   # + = rising fast
                                'trend_direction':  'rising' if series.iloc[-1] > series.mean() else 'falling',
                                'volatility':       round(series.std(), 1),
                            })

                time.sleep(2)  # Respect rate limits
            except Exception as e:
                print(f"  ⚠️  Trends error for {batch}: {e}")

        return pd.DataFrame(results)

    # ──────────────────────────────────────────
    def analyze_reddit(
        self,
        keywords: List[str],
        subreddits: List[str] = None,
        limit: int = 100
    ) -> pd.DataFrame:
        """Scrape Reddit post volume & engagement for each keyword."""
        if not self.reddit:
            print("  ℹ️  Reddit API not configured — skipping Reddit layer.")
            return pd.DataFrame()

        # Dark/mystery-relevant subreddits for Gen Z
        default_subs = subreddits or [
            'all', 'morbidreality', 'UnresolvedMysteries',
            'psychology', 'TrueCrime', 'history', 'darkhistory',
            'Damnthatsinteresting', 'interestingasfuck'
        ]
        results = []

        for kw in keywords:
            total_posts = total_score = total_comments = 0

            for sub_name in default_subs:
                try:
                    sub = self.reddit.subreddit(sub_name)
                    for post in sub.search(kw, limit=limit, time_filter='month'):
                        total_posts  += 1
                        total_score  += post.score
                        total_comments += post.num_comments
                    time.sleep(0.8)
                except Exception as e:
                    print(f"  ⚠️  Reddit error [{kw} / r/{sub_name}]: {e}")

            if total_posts > 0:
                results.append({
                    'keyword':         kw,
                    'reddit_posts':    total_posts,
                    'avg_score':       round(total_score    / total_posts, 1),
                    'avg_comments':    round(total_comments / total_posts, 1),
                    'engagement_rate': round((total_score + total_comments) / total_posts, 1),
                })

        return pd.DataFrame(results)

    # ──────────────────────────────────────────
    def calculate_opportunity_score(
        self, trends_df: pd.DataFrame, reddit_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Weighted opportunity score tuned for Gen Z viral potential.

        Weights:
          35%  Momentum (rising fast = more relevant)
          25%  Current interest
          15%  Average interest (sustained demand)
          15%  Reddit engagement (social proof)
          10%  Trend direction bonus
        """
        if trends_df.empty:
            print("  ⚠️  No trends data — cannot score.")
            return pd.DataFrame()

        merged = trends_df.copy()

        if not reddit_df.empty:
            merged = pd.merge(merged, reddit_df, on='keyword', how='left').fillna(0)

        # Normalise momentum to 0-100
        mom_min, mom_max = merged['momentum_pct'].min(), merged['momentum_pct'].max()
        if mom_max > mom_min:
            merged['momentum_norm'] = (
                (merged['momentum_pct'] - mom_min) / (mom_max - mom_min) * 100
            )
        else:
            merged['momentum_norm'] = 50

        # Normalise Reddit engagement
        if 'engagement_rate' in merged.columns and merged['engagement_rate'].max() > 0:
            merged['reddit_norm'] = (
                merged['engagement_rate'] / merged['engagement_rate'].max() * 100
            )
        else:
            merged['reddit_norm'] = 0

        trend_bonus = (merged['trend_direction'] == 'rising').astype(int) * 10

        merged['opportunity_score'] = (
            merged['momentum_norm']    * 0.35 +
            merged['current_interest'] * 0.25 +
            merged['avg_interest']     * 0.15 +
            merged['reddit_norm']      * 0.15 +
            trend_bonus
        ).round(1)

        return merged.sort_values('opportunity_score', ascending=False).reset_index(drop=True)


# ─────────────────────────────────────────────
def print_results(results: pd.DataFrame):
    """Pretty-print ranked niches to console."""
    print("\n" + "=" * 70)
    print("  🏆  NICHE OPPORTUNITY RANKING  (Gen Z · Mystery · Storytelling)")
    print("=" * 70)

    has_reddit = 'reddit_posts' in results.columns

    for rank, row in results.iterrows():
        momentum_arrow = "🚀" if row['momentum_pct'] > 10 else ("📈" if row['momentum_pct'] > 0 else "📉")
        print(f"\n  #{rank + 1}  {row['keyword'].upper()}")
        print(f"       Opportunity Score : {row['opportunity_score']:.1f} / 100")
        print(f"       Current Interest  : {row['current_interest']:.0f}  |  Avg: {row['avg_interest']:.0f}")
        print(f"       Momentum          : {momentum_arrow}  {row['momentum_pct']:+.1f}%  ({row['trend_direction']})")
        if has_reddit and row.get('reddit_posts', 0) > 0:
            print(f"       Reddit Posts      : {row['reddit_posts']:.0f}  |  Avg Engagement: {row['engagement_rate']:.1f}")

    print("\n" + "=" * 70)


# ─────────────────────────────────────────────
def main():
    print("\n🔍  Niche Intelligence Dashboard")
    print(f"    Target audience : Gen Z (16-24)")
    print(f"    Content style   : Educational · Storytelling · Mystery/Dark")
    print(f"    Niches to scan  : {len(TARGET_NICHES)}\n")

    # ── CREDENTIALS (fill in if you have them) ──────────────────────────
    REDDIT_CLIENT_ID     = None   # e.g. "abc123"
    REDDIT_CLIENT_SECRET = None   # e.g. "xyz456"
    REDDIT_USER_AGENT    = None   # e.g. "NicheBot/1.0 by u/yourname"
    # ────────────────────────────────────────────────────────────────────

    analyzer = NicheAnalyzer(
        reddit_client_id     = REDDIT_CLIENT_ID,
        reddit_client_secret = REDDIT_CLIENT_SECRET,
        reddit_user_agent    = REDDIT_USER_AGENT,
    )

    # 1. Google Trends
    print("📊  Fetching Google Trends (last 3 months)...")
    trends_df = analyzer.analyze_google_trends(TARGET_NICHES, timeframe='today 3-m')

    # 2. Reddit (skipped if no credentials)
    print("🔴  Analysing Reddit engagement...")
    reddit_df = analyzer.analyze_reddit(TARGET_NICHES)

    # 3. Score & rank
    print("🎯  Calculating opportunity scores...")
    results = analyzer.calculate_opportunity_score(trends_df, reddit_df)

    if results.empty:
        print("  ❌  No results to display. Check your API connections.")
        return

    # 4. Display
    print_results(results)

    # 5. Export
    timestamp = datetime.now().strftime('%Y%m%d_%H%M')
    csv_path  = f'niche_analysis_{timestamp}.csv'
    results.to_csv(csv_path, index=False)
    print(f"\n✅  Full data saved → {csv_path}")

    # 6. Show sub-topics for top 3 niches
    print("\n💡  RECOMMENDED SUB-TOPICS FOR YOUR TOP 3 NICHES:")
    for i, row in results.head(3).iterrows():
        kw       = row['keyword']
        subtopics = NICHE_SUBTOPICS.get(kw, [])
        print(f"\n  {row['keyword'].upper()}")
        for st in subtopics:
            print(f"    → {st}")


if __name__ == "__main__":
    main()
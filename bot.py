"""
Crypto Twitter Alert Bot
- Scrapes Twitter via Nitter (no API needed)
- Filters by engagement (likes, retweets)
- Sends top posts to Telegram every hour
"""

import os
import json
import time
import hashlib
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

# ── Config (from GitHub Secrets) ─────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID   = os.environ["TELEGRAM_CHAT_ID"]

# Nitter public instances (fallback list)
NITTER_INSTANCES = [
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
    "https://nitter.1d4.us",
]

# ── Search queries ─────────────────────────────────────────────────────────────
SEARCHES = [
    {
        "label": "🧵 Crypto Long-form Threads",
        "query": "crypto thread 1/ -scam -giveaway -bot lang:en",
        "min_likes": 150,
        "min_retweets": 30,
    },
    {
        "label": "🔍 DeFi Alpha & Analysis",
        "query": "DeFi onchain analysis alpha -scam -rug -giveaway lang:en",
        "min_likes": 100,
        "min_retweets": 20,
    },
    {
        "label": "🖼️ NFT & Web3",
        "query": "NFT Web3 ecosystem -scam -giveaway -mint -bot lang:en",
        "min_likes": 100,
        "min_retweets": 15,
    },
    {
        "label": "📊 Macro & BTC/ETH",
        "query": "bitcoin ethereum macro outlook analysis -scam lang:en",
        "min_likes": 200,
        "min_retweets": 40,
    },
]

# ── Dedup store (simple file-based) ──────────────────────────────────────────
SEEN_FILE = "/tmp/seen_tweets.json"

def load_seen():
    try:
        with open(SEEN_FILE) as f:
            data = json.load(f)
        # Keep only last 24h of seen IDs
        cutoff = time.time() - 86400
        return {k: v for k, v in data.items() if v > cutoff}
    except Exception:
        return {}

def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(seen, f)

def tweet_id(url):
    return hashlib.md5(url.encode()).hexdigest()[:12]

# ── Nitter scraper ────────────────────────────────────────────────────────────
def get_nitter_base():
    """Return first working Nitter instance."""
    for instance in NITTER_INSTANCES:
        try:
            r = requests.get(instance, timeout=8)
            if r.status_code == 200:
                return instance
        except Exception:
            continue
    raise RuntimeError("All Nitter instances are down.")

def parse_stat(text):
    """Convert '1.2K' or '345' to int."""
    text = text.strip().replace(",", "")
    if not text or text == "0":
        return 0
    try:
        if text.endswith("K"):
            return int(float(text[:-1]) * 1000)
        if text.endswith("M"):
            return int(float(text[:-1]) * 1_000_000)
        return int(text)
    except Exception:
        return 0

def scrape_nitter(base_url, query, min_likes=20, min_retweets=3):
    """Fetch search results from Nitter and return filtered tweets."""
    results = []
    encoded = requests.utils.quote(query)
    url = f"{base_url}/search?q={encoded}&f=tweets"

    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; CryptoBot/1.0)"}
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[WARN] Nitter fetch failed: {e}")
        return []

    soup = BeautifulSoup(r.text, "html.parser")
    tweets = soup.find_all("div", class_="timeline-item")

    for tweet in tweets:
        try:
            # Skip retweets
            if tweet.find("div", class_="retweet-header"):
                continue

            # Username
            username_el = tweet.find("a", class_="username")
            username = username_el.text.strip() if username_el else "unknown"

            # Tweet text
            content_el = tweet.find("div", class_="tweet-content")
            content = content_el.get_text(separator=" ").strip() if content_el else ""
            if not content:
                continue

            # Stats
            stats = tweet.find("div", class_="tweet-stats")
            likes = retweets = replies = 0
            if stats:
                icons = stats.find_all("span", class_="tweet-stat")
                for icon in icons:
                    icon_svg = icon.find("svg")
                    val = parse_stat(icon.get_text())
                    if icon_svg:
                        icon_use = icon_svg.find("use")
                        href = icon_use.get("xlink:href", "") if icon_use else ""
                        if "heart" in href or "like" in href:
                            likes = val
                        elif "retweet" in href:
                            retweets = val
                        elif "comment" in href or "reply" in href:
                            replies = val

            # Filter by engagement
            if likes < min_likes and retweets < min_retweets:
                continue

            # Tweet link
            link_el = tweet.find("a", class_="tweet-link")
            nitter_path = link_el["href"] if link_el else ""
            twitter_url = "https://twitter.com" + nitter_path if nitter_path else ""

            # Timestamp
            time_el = tweet.find("span", class_="tweet-date")
            timestamp = time_el.get_text(separator=" ").strip() if time_el else ""

            results.append({
                "username": username,
                "content": content[:400],
                "likes": likes,
                "retweets": retweets,
                "replies": replies,
                "url": twitter_url,
                "timestamp": timestamp,
            })

        except Exception as e:
            print(f"[WARN] Parse error: {e}")
            continue

    # Sort by likes desc
    results.sort(key=lambda x: x["likes"], reverse=True)
    return results[:5]  # Top 5 per query

# ── Telegram sender ───────────────────────────────────────────────────────────
def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    r = requests.post(url, json=payload, timeout=10)
    r.raise_for_status()
    time.sleep(0.5)  # Avoid Telegram rate limit

def format_tweet(tweet, label):
    likes    = tweet["likes"]
    rts      = tweet["retweets"]
    replies  = tweet["replies"]
    content  = tweet["content"].replace("<", "&lt;").replace(">", "&gt;")
    username = tweet["username"]
    url      = tweet["url"]

    return (
        f"<b>{label}</b>\n"
        f"👤 {username}\n\n"
        f"{content}\n\n"
        f"❤️ {likes}  🔁 {rts}  💬 {replies}\n"
        f"🔗 <a href='{url}'>View tweet</a>"
    )

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print(f"[{datetime.utcnow().isoformat()}] Starting crypto Twitter bot...")

    seen = load_seen()
    base_url = get_nitter_base()
    print(f"Using Nitter: {base_url}")

    total_sent = 0

    for search in SEARCHES:
        label       = search["label"]
        query       = search["query"]
        min_likes   = search["min_likes"]
        min_rts     = search["min_retweets"]

        print(f"Searching: {label}")
        tweets = scrape_nitter(base_url, query, min_likes, min_rts)

        new_tweets = []
        for t in tweets:
            tid = tweet_id(t["url"])
            if tid not in seen:
                new_tweets.append(t)
                seen[tid] = time.time()

        if new_tweets:
            # Section header
            send_telegram(
                f"━━━━━━━━━━━━━━━━\n"
                f"{label}\n"
                f"🕐 {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC\n"
                f"Found {len(new_tweets)} new high-engagement posts\n"
                f"━━━━━━━━━━━━━━━━"
            )
            for t in new_tweets:
                msg = format_tweet(t, label)
                try:
                    send_telegram(msg)
                    total_sent += 1
                except Exception as e:
                    print(f"[WARN] Telegram send failed: {e}")
        else:
            print(f"  No new posts for: {label}")

        time.sleep(2)  # Be polite to Nitter

    save_seen(seen)

    if total_sent == 0:
        print("No new posts found this run.")
    else:
        print(f"Sent {total_sent} alerts to Telegram.")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Demo mode — runs the full analysis pipeline with mock data.
No API keys required. Great for testing the output format.

Usage:
    python demo.py
"""

import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

sys.path.insert(0, str(Path(__file__).parent))

from trackers.base_tracker import Post
from analyzer import DataCombiner, InsightEngine
from utils import Reporter


def make_mock_posts() -> list[Post]:
    now = datetime.now(timezone.utc)
    return [
        # X posts
        Post(platform="X", account="elonmusk", post_id="x1",
             text="Excited about the future of AI and space exploration! #AI #SpaceX #innovation",
             created_at=now - timedelta(hours=2), likes=45200, comments=3100, shares=8900,
             views=2100000, url="https://x.com/elonmusk/status/x1",
             hashtags=["AI", "SpaceX", "innovation"], mentions=[]),
        Post(platform="X", account="elonmusk", post_id="x2",
             text="Tesla's new battery technology will change everything. #Tesla #EV #CleanEnergy",
             created_at=now - timedelta(hours=18), likes=38700, comments=2400, shares=6200,
             views=1800000, url="https://x.com/elonmusk/status/x2",
             hashtags=["Tesla", "EV", "CleanEnergy"], mentions=[]),
        Post(platform="X", account="OpenAI", post_id="x3",
             text="GPT-5 research update: new milestones in reasoning and safety. Read the full paper. #AI #MachineLearning",
             created_at=now - timedelta(hours=5), likes=22100, comments=1800, shares=9400,
             views=980000, url="https://x.com/OpenAI/status/x3",
             hashtags=["AI", "MachineLearning"], mentions=[]),
        Post(platform="X", account="OpenAI", post_id="x4",
             text="Safety and helpfulness go together. Our latest research demonstrates how RLHF improves both. #AI #Safety",
             created_at=now - timedelta(days=1), likes=15300, comments=900, shares=4100,
             views=720000, url="https://x.com/OpenAI/status/x4",
             hashtags=["AI", "Safety"], mentions=[]),

        # Instagram posts
        Post(platform="Instagram", account="natgeo", post_id="ig1",
             text="The Amazon rainforest at dawn — a reminder of what we're fighting to protect. 🌿\n#NatGeo #Amazon #ClimateChange #Wildlife #Conservation",
             created_at=now - timedelta(hours=8), likes=132000, comments=2800, views=0,
             url="https://www.instagram.com/p/ig1/", media_type="image",
             hashtags=["NatGeo", "Amazon", "ClimateChange", "Wildlife", "Conservation"], mentions=[]),
        Post(platform="Instagram", account="natgeo", post_id="ig2",
             text="Snow leopards: the ghost cats of the Himalayas. Critically endangered, rarely photographed.\n#SnowLeopard #Wildlife #Conservation #NatGeo",
             created_at=now - timedelta(days=2), likes=98400, comments=1900, views=0,
             url="https://www.instagram.com/p/ig2/", media_type="image",
             hashtags=["SnowLeopard", "Wildlife", "Conservation", "NatGeo"], mentions=[]),
        Post(platform="Instagram", account="nasa", post_id="ig3",
             text="Webb telescope captures the birth of a new star 1,300 light-years away 🌌\n#NASA #JWST #Space #Astronomy #Science",
             created_at=now - timedelta(hours=14), likes=241000, comments=5400, views=0,
             url="https://www.instagram.com/p/ig3/", media_type="image",
             hashtags=["NASA", "JWST", "Space", "Astronomy", "Science"], mentions=[]),

        # Threads posts
        Post(platform="Threads", account="zuck", post_id="th1",
             text="Llama 4 is now open source. We believe open AI is better for the world. What do you want to build with it? #AI #OpenSource #Llama",
             created_at=now - timedelta(hours=3), likes=18900, comments=4200,
             url="https://www.threads.net/@zuck/post/th1", media_type="text",
             hashtags=["AI", "OpenSource", "Llama"], mentions=[]),
        Post(platform="Threads", account="zuck", post_id="th2",
             text="Spent the weekend learning to surf. Still terrible at it but having fun. Work-life balance matters.",
             created_at=now - timedelta(days=2, hours=4), likes=31200, comments=2100,
             url="https://www.threads.net/@zuck/post/th2", media_type="text",
             hashtags=[], mentions=[]),
        Post(platform="Threads", account="mosseri", post_id="th3",
             text="Reels engagement is up 30% year over year. Creators are finding their audiences. #Instagram #Reels #Creators",
             created_at=now - timedelta(hours=10), likes=8400, comments=960,
             url="https://www.threads.net/@mosseri/post/th3", media_type="text",
             hashtags=["Instagram", "Reels", "Creators"], mentions=[]),
        Post(platform="Threads", account="mosseri", post_id="th4",
             text="We're testing a new AI-powered feed that shows you content from people you don't follow yet but probably will love. #AI #Discovery",
             created_at=now - timedelta(days=1, hours=2), likes=12100, comments=1800,
             url="https://www.threads.net/@mosseri/post/th4", media_type="text",
             hashtags=["AI", "Discovery"], mentions=[]),
    ]


def main():
    print("Running Social Media Tracker in DEMO mode (mock data)\n")
    posts = make_mock_posts()

    combiner = DataCombiner(output_dir="data")
    saved = combiner.save(posts, filename="demo_combined.json")
    print(f"Mock data saved: {saved}")

    engine = InsightEngine(posts)
    report = engine.full_report()

    reporter = Reporter(output_dir="reports")
    reporter.print_report(report)

    json_path = reporter.save_json(report)
    html_path = reporter.save_html(report)
    print(f"\nJSON report: {json_path}")
    print(f"HTML report: {html_path}")
    print(f"\nOpen the HTML report in your browser to view the full dashboard.")


if __name__ == "__main__":
    main()

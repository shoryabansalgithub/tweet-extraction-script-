"""
Cookie-based Twitter/X tweet extractor using twikit.

Usage examples:
  python extract_tweets.py --username jh3yy --max-tweets 500 --format json
  python extract_tweets.py --username elonmusk --max-tweets 1000 --format md --out output
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from twikit import Client


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract posts (no replies) from any public Twitter/X account using cookies.",
    )
    parser.add_argument(
        "--username",
        required=True,
        help="Target account username without @ (for example: jh3yy)",
    )
    parser.add_argument(
        "--max-tweets",
        type=int,
        default=1000,
        help="Maximum number of posts to save (default: 1000)",
    )
    parser.add_argument(
        "--format",
        choices=["json", "md"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument(
        "--out",
        default="output",
        help="Output directory (default: output)",
    )
    parser.add_argument(
        "--cookies",
        default="cookies.json",
        help="Path to cookies JSON file (default: cookies.json)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay in seconds between page requests (default: 1.0)",
    )
    return parser.parse_args()


def load_cookies(path: Path) -> dict[str, str]:
    if not path.exists():
        raise FileNotFoundError(
            f"Cookies file not found: {path}. Copy cookies_template.json to cookies.json and paste your values."
        )

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    auth_token = data.get("auth_token")
    ct0 = data.get("ct0")
    if not auth_token or not ct0:
        raise ValueError("cookies.json must contain both 'auth_token' and 'ct0'.")

    return {"auth_token": str(auth_token), "ct0": str(ct0)}


def is_reply(tweet: Any) -> bool:
    in_reply_to = getattr(tweet, "in_reply_to_status_id", None)
    text = str(getattr(tweet, "text", "")).strip()
    return bool(in_reply_to) or text.startswith("@")


def build_tweet_record(tweet: Any, username: str) -> dict[str, Any]:
    return {
        "id": str(getattr(tweet, "id", "")),
        "text": str(getattr(tweet, "text", "")),
        "created_at": str(getattr(tweet, "created_at", "")),
        "retweet_count": int(getattr(tweet, "retweet_count", 0) or 0),
        "favorite_count": int(getattr(tweet, "favorite_count", 0) or 0),
        "reply_count": int(getattr(tweet, "reply_count", 0) or 0),
        "quote_count": int(getattr(tweet, "quote_count", 0) or 0),
        "view_count": int(getattr(tweet, "view_count", 0) or 0),
        "lang": str(getattr(tweet, "lang", "")),
        "url": f"https://twitter.com/{username}/status/{getattr(tweet, 'id', '')}",
    }


async def extract_posts(
    username: str,
    max_tweets: int,
    cookies_path: Path,
    delay: float,
) -> list[dict[str, Any]]:
    cookies = load_cookies(cookies_path)

    client = Client("en-US")
    client.http.cookies.set("auth_token", cookies["auth_token"], domain=".twitter.com")
    client.http.cookies.set("ct0", cookies["ct0"], domain=".twitter.com")
    client.http.headers["x-csrf-token"] = cookies["ct0"]

    user = await client.get_user_by_screen_name(username)
    print(f"Target: @{user.screen_name} ({user.name})")

    all_posts: list[dict[str, Any]] = []
    scanned_count = 0
    page = None

    while len(all_posts) < max_tweets:
        if page is None:
            page = await user.get_tweets("Tweets", count=100)
        else:
            next_cursor = getattr(page, "next_cursor", None)
            if not next_cursor:
                break
            page = await page.next()

        if not page:
            break

        batch_posts = 0
        for tweet in page:
            scanned_count += 1
            if is_reply(tweet):
                continue

            all_posts.append(build_tweet_record(tweet, username))
            batch_posts += 1

            if len(all_posts) >= max_tweets:
                break

        print(
            f"Progress: saved {len(all_posts)} posts | scanned {scanned_count} tweets"
        )

        if len(all_posts) >= max_tweets:
            break

        await asyncio.sleep(delay)

    print(
        f"Done: saved {len(all_posts)} posts and skipped {scanned_count - len(all_posts)} replies"
    )
    return all_posts


def write_json(path: Path, posts: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(posts, file, indent=2, ensure_ascii=False)


def write_markdown(path: Path, username: str, posts: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as file:
        file.write(f"# Posts from @{username}\n\n")
        file.write(f"Extracted: {datetime.now().isoformat(timespec='seconds')}\n\n")
        file.write(f"Total posts: {len(posts)}\n\n")
        file.write("Filter: posts only (replies excluded)\n\n")
        file.write("---\n\n")

        for index, post in enumerate(posts, start=1):
            file.write(f"## Post {index}\n\n")
            file.write(f"Date: {post['created_at']}\n\n")
            file.write(f"{post['text']}\n\n")
            file.write(
                "Stats: "
                f"likes {post['favorite_count']} | "
                f"retweets {post['retweet_count']} | "
                f"replies {post['reply_count']} | "
                f"quotes {post['quote_count']} | "
                f"views {post['view_count']}\n\n"
            )
            file.write(f"Link: {post['url']}\n\n")
            file.write("---\n\n")


async def main() -> None:
    args = parse_args()

    username = args.username.strip().lstrip("@").lower()
    if not username:
        raise ValueError("--username cannot be empty")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    posts = await extract_posts(
        username=username,
        max_tweets=max(1, args.max_tweets),
        cookies_path=Path(args.cookies),
        delay=max(0.0, args.delay),
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.format == "json":
        output_file = out_dir / f"{username}_posts_{timestamp}.json"
        write_json(output_file, posts)
    else:
        output_file = out_dir / f"{username}_posts_{timestamp}.md"
        write_markdown(output_file, username, posts)

    print(f"Saved file: {output_file}")


if __name__ == "__main__":
    asyncio.run(main())

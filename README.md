# Twitter Cookie Extractor (Local Script)

Extract posts (no replies) from any public Twitter/X account using your own browser cookies.

This package does not include login automation. You paste your own cookies in a local file.

## 1) Install

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

## 2) Add Your Cookies

1. Copy `cookies_template.json` to `cookies.json`.
2. Open `cookies.json`.
3. Paste your own values for:
   - `auth_token`
   - `ct0`

Expected format:

```json
{
  "auth_token": "PASTE_YOUR_AUTH_TOKEN_HERE",
  "ct0": "PASTE_YOUR_CT0_HERE"
}
```

## 3) Run Extraction

JSON output:

```bash
python extract_tweets.py --username jh3yy --max-tweets 1000 --format json
```

Markdown output:

```bash
python extract_tweets.py --username jh3yy --max-tweets 500 --format md
```

Custom output folder:

```bash
python extract_tweets.py --username sorenblank --out my-output
```

## Options

- `--username` required, without `@`
- `--max-tweets` max posts to save, default `1000`
- `--format` `json` or `md`, default `json`
- `--out` output directory, default `output`
- `--cookies` cookie file path, default `cookies.json`
- `--delay` delay between page requests in seconds, default `1.0`

## Notes

- Only posts are saved. Replies are filtered out.
- `cookies.json` is ignored by git in this folder.
- If cookies expire, update `cookies.json` with fresh values.

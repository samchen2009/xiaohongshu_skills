# xiaohongshu_skills (Xiaohongshu XHSAgent)

This skill describes how to use **xiaohongshu_skills_cli.py** to open the Xiaohongshu app, search, apply filters, and **scrape image+text notes and their share links into JSON**.

## Architecture

- **XHSAgent** extends **MobileAgent** and uses **UIAutomator** (backed by **UIAutomatorAndroid**).
- CLI entry: `xiaohongshu_skills_cli.py`; see `requirements.txt` (includes mobile_agent, uiautomator_android).

## How to run

From the repo root (skills) or from the `xiaohongshu_skills` directory (ensure PYTHONPATH includes parent or mobile_agent/uiautomator_android):

```bash
python xiaohongshu_skills/xiaohongshu_skills_cli.py <command> [args]
# or
PYTHONPATH=. python xiaohongshu_skills/xiaohongshu_skills_cli.py <command> [args]
```

## Commands

| Command | Description |
|---------|-------------|
| `open` | Open Xiaohongshu (optional `--stop` to stop then start) |
| `ensure-search-page` | Open Xiaohongshu and go to search page |
| `search KEYWORD` | Search by keyword inside the app |
| `dump-notes KEYWORD` | **Full flow**: search → filters (image+text / sort / publish time) → open each note → share & copy link → press(back) → output JSON (see options below) |
| `get-note-click-targets` | Parse clickable note positions on current search result page (`--limit N`) |
| `parse-search-result-xml FILE` | Parse local search result XML (no device) |
| `parse-note-xml FILE` | Parse local note detail XML (no device) |

## dump-notes flow

1. **open_app** → **ensure_search_page** → **search(keyword)** → **apply_filters** (sort, note type=image+text, publish time; click "收起").
2. **Dump** current screen and parse note cards; click by **poster image center** to open detail.
3. In detail: if **not image+text** (video/live, detected via XML), **press(back)** and skip (no link).
4. For image+text notes: **open_share_and_copy_link** (share → copy link); read clipboard via `cmd clipboard get-primary`, `content query --uri content://clipboard/clip`, or **u2 d.clipboard**.
5. **press(back)** to return to list; dump again and find next click target by **title** in current XML to avoid wrong taps.
6. Deduplicate visited notes (including duplicate links and non–image+text); after finishing current page, scroll and repeat until `--limit` is reached or no new content.

## Global options

- `--device` / `-d`: Device (Android serial or `IP:port`); omit for auto-detect.
- `--json`: Output full JSON (including `ok`/`result`); otherwise only print result or ok.

## dump-notes options

- `keyword`: Search keyword (required).
- `--sort-by`: Sort (综合 / 最新 / 最多点赞 / 最多评论); default 综合.
- `--publish-time`: Publish time (不限 / 一天内 / 一周内 / 半年内); default 不限.
- `--limit`: Max notes to scrape (default 20).
- `--output` / `-o`: Output JSON file path.

## Examples

```bash
# Open Xiaohongshu
python xiaohongshu_skills/xiaohongshu_skills_cli.py open

# Go to search page
python xiaohongshu_skills/xiaohongshu_skills_cli.py ensure-search-page

# Search
python xiaohongshu_skills/xiaohongshu_skills_cli.py search 3CE

# Full flow: search "3CE" → filter image+text → scrape 20 notes → output notes.json
python xiaohongshu_skills/xiaohongshu_skills_cli.py dump-notes 3CE --limit 20 --output notes.json

# Only parse clickable note positions on current page
python xiaohongshu_skills/xiaohongshu_skills_cli.py get-note-click-targets --limit 10

# Parse local XML (no device)
python xiaohongshu_skills/xiaohongshu_skills_cli.py parse-search-result-xml xiaohongshu_skills/mocks/search_result.xml
python xiaohongshu_skills/xiaohongshu_skills_cli.py parse-note-xml xiaohongshu_skills/mocks/note.xml
```

## Dependencies

See `requirements.txt` (includes mobile_agent, uiautomator_android, etc.). Device must have atx-agent (usually `python -m uiautomator2 init` once).

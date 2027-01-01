<p align="center">
  <img src="assets/banner.png" alt="dowse" width="620">
</p>

<h1 align="center">dowse</h1>

<p align="center">
  <strong>Find the tools worth your time.</strong><br>
  On-demand discovery of new security, hardware and reverse-engineering tooling.
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-0B0C0E?style=flat-square&labelColor=E8A33D">
  <a href="https://github.com/z7-codes/dowse/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/z7-codes/dowse/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-0B0C0E?style=flat-square&labelColor=E8A33D">
  <img alt="No telemetry" src="https://img.shields.io/badge/telemetry-none-0B0C0E?style=flat-square&labelColor=E8A33D">
</p>

---

`dowse` searches GitHub, Hacker News and Lobsters for tooling in security,
hardware, mobile and reverse engineering that is new and gaining traction. It
filters the noise, ranks by stars per day of age instead of raw popularity,
writes a plain-language brief for each result, and saves a markdown report.

It runs when you ask it to. No daemon, no schedule, no account, no telemetry.

## Design principles

1. **Recency beats fame.** Sorting by stars only ever returns the same handful of
   giant repositories. Score is `stars / (age_in_days + 10)`, so a three-week-old
   repo with 200 stars outranks a four-year-old repo with 5000.
2. **A ceiling, not just a floor.** `max_stars` defaults to 100 so the report stays
   on unknown tooling rather than the projects everyone already knows.
3. **No repeats.** Every reported repository goes into a local SQLite database
   keyed by repository identity, not raw URL. A tool is never shown twice, across
   runs, months or sources.
4. **Readable by a beginner.** Each entry carries five lines: what it is, what you
   can do with it, one advantage, one limitation, and its legal status.
5. **Yours to shape.** Topics, keywords, star bounds, age limit and provider all
   live in a plain JSON config.

## Sample output

    [1] firmware  63 stars
    https://github.com/opendevicedb/opendevicedb
      It is a public list of over 32,000 devices that already have open-source
      firmware or protocols available, so you do not have to reverse-engineer
      them from scratch.
      You can look up whether your router can run OpenWrt, or find a keyboard
      whose firmware you can modify with QMK.
      It saves you hours of research by telling you instantly if a device is
      already supported by open projects.
      It only covers devices that are already open, so if your device is not
      listed, you still have to do the hard work yourself.
      It is an official, legal directory of publicly available open-source
      information.

## Requirements

- Python 3.10 or newer
- Optional: any OpenAI-compatible endpoint and key (Venice, OpenAI, Groq,
  OpenRouter, a local Ollama) for the briefs
- Optional but recommended: a GitHub token with no scopes, for the search rate limit

Without an endpoint the tool still runs and still writes a report; the briefs are
simply omitted. Without a GitHub token GitHub allows 10 searches per minute
instead of 30.

## Install

    git clone https://github.com/z7-codes/dowse.git
    cd dowse
    python3 -m venv .venv
    . .venv/bin/activate
    pip install -e .

## Quick start

    dowse init
    export DOWSE_API_KEY='...'      # optional
    export GITHUB_TOKEN='ghp_...'   # recommended
    dowse doctor
    dowse run

`dowse run` returns up to 10 tools and writes a report to
`~/.local/share/dowse/reports/`.

## Searching

Pass `-q` to search a specific term instead of the rotating topic list. Up to
three terms per run.

    dowse run -q "bios unlock"
    dowse run -q "spi programmer" -q "jtag" --max-stars 500
    dowse run -q "frida" -n 5 --min-stars 40

The star ceiling still applies in search mode, so raise it with `--max-stars`
when a narrow term returns too few hits.

## Packs

A pack is a preset topic list. `-p` swaps it in for one run without touching the
config, and disables the generic feeds so results stay on topic.

    dowse packs                  # list packs and mark the configured one
    dowse run -p hardware
    dowse run -p mobile -n 5
    dowse run -p reverse --json

Available packs: `web`, `hardware`, `mobile`, `reverse`, `all`. Set the default in
the config with `sources.pack`.

## Watches

A watch is a saved search. `watch run` executes the saved terms and only reports
repositories that have not been reported before.

    dowse watch add "bios unlock"
    dowse watch add "spi programmer" "jtag"
    dowse watch list
    dowse watch run
    dowse watch rm 1

Up to three watches run per invocation. `watch run` accepts the same overrides as
`run`, including `--json` and `--max-stars`.

`max_push_age_days` (default 120) also applies: a repository with no push in that many days is dropped, because a dead tool wastes more time than an unknown one.


## Commands

| Command | Effect |
| --- | --- |
| `dowse run` | discover, rank, brief, write a report |
| `dowse run -q TERM` | search one term instead of the rotation |
| `dowse run -n 5` | fewer results |
| `dowse run --max-push-age 60` | reject repos with no recent push |
| `dowse run --refresh` | regenerate cached briefs |
| `dowse run --json` | emit JSON and write a .json report |
| `dowse run -p hardware` | use a topic pack for this run |
| `dowse packs` | list packs |
| `dowse watch add TERM` | save a search term |
| `dowse watch run` | run the saved searches |
| `dowse run --no-summary` | skip the model briefs |
| `dowse init` | write the default config |
| `dowse doctor` | check Python, config, key and report directory |
| `dowse history` | list previous reports |
| `dowse show` | print the newest report |
| `dowse open` | open the newest report |
| `dowse prune` | clear the seen-URL database |

Results are capped at 10 per run. `run` samples a rotating slice of the topic and
keyword lists, so one invocation stays inside the API rate limits while coverage
still rotates day to day.

## Brief cache

Every brief is stored in the local SQLite database keyed by repository URL, so a tool seen again is not re-summarised. `--refresh` regenerates it, `dowse prune` clears the cache along with the seen list.

## Machine-readable output

`--json` suppresses the terminal table, prints a JSON document and writes a `.json` report instead of markdown. Fields: name, url, source, category, stars, created, pushed, score, and a `brief` object with one key per line.

## Report format

Each entry carries a link, the star count, the source, and five labelled lines:
what it is, what you can do with it, advantage, limitation, legal status. Reports
are plain markdown, one file per run, timestamped.

`dowse show` prints the newest report to the terminal, `dowse open` hands it to
the system viewer. `dowse history` lists the older ones.

## Configuration

`~/.config/dowse/config.json`, written by `dowse init`. Every default is
overridable: topic list, keyword list, minimum and maximum stars, maximum age,
sample sizes, result count, report directory.

Keys are read from the environment, never from the config, so the config stays
safe to commit. `dowse doctor` checks presence only, not validity.

## Providers

Any OpenAI-compatible `/chat/completions` endpoint works. Point `llm.base_url`,
`llm.model` and `llm.api_key_env` at your provider, or set `llm.enabled` to
`false` to turn briefs off entirely.

`llm.providers` takes an ordered list and is tried before the single settings.
A failed call moves to the next provider, so a rate limit or an outage on one
provider does not lose the run.

    "llm": {
      "providers": [
        {"base_url": "https://api.venice.ai/api/v1", "model": "deepseek-v4-flash", "api_key_env": "DOWSE_API_KEY"},
        {"base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile", "api_key_env": "GROQ_API_KEY"}
      ]
    }

## Limits and caveats

- The briefs are written by a model. They describe what a tool claims to do, not
  what has been verified. Check the repository before relying on it.
- Star counts are a proxy for attention, not quality. A capped, age-weighted score
  reduces the noise but does not remove it.
- GitHub search returns at most 1000 results per query and rate-limits hard without
  a token.
- Legal status is a three-way guess (official, grey area, commercial). It is not
  legal advice.
- Feeds are generic. Some results will be tangential; tune the topic list.

## Exit codes

`0` success, `1` configuration problem, `130` interrupted.

## Development

    pip install -e ".[dev]"
    pytest -q

## Contributing

Issues and pull requests are welcome. Keep the ranking logic and the filters
tested when you touch them.

## License

MIT.

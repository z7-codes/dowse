# dowse

> Find the tools worth your time.

`dowse` looks through GitHub, Hacker News and Lobsters for security, hardware,
mobile and reverse-engineering tooling that is new and gaining traction. It
filters the noise, ranks by stars per day of age rather than raw popularity,
writes a short beginner-level brief per tool, and saves a markdown report.

It runs when you ask it to. No daemon, no schedule, no telemetry.

## Why the ranking is not by stars

Sorting by stars only ever returns the same handful of giant repositories. A
repo created three weeks ago with 200 stars is more interesting than one created
four years ago with 5000. `dowse` scores `stars / (age_in_days + 10)`, so recent
traction wins. Forks, archived repos, awesome-lists, repos without a
description, and repos above the star ceiling are dropped.

The ceiling is deliberate. `max_stars` defaults to 100 so the report stays on
small, unknown tooling instead of the same famous projects everyone already
knows.

## Requirements

- Python 3.10 or newer
- Optional: any OpenAI-compatible endpoint and key (Venice, OpenAI, Groq,
  OpenRouter, a local Ollama), used for the summaries
- Optional but recommended: a GitHub token with no scopes, for the search rate limit

Without an endpoint the tool still runs and still writes a report; the summaries
are simply skipped. Without a GitHub token GitHub allows 10 searches per minute
instead of 30.

## Install

```bash
git clone https://github.com/z7-codes/dowse.git
cd dowse
python3 -m venv .venv
. .venv/bin/activate
pip install -e .

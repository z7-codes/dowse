"""Command line interface."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime

from . import __version__, config as config_module, render, sources, store
from .rank import rank
from .sources.naming import repo_key
from .summarize import available, summarize

HARD_CAP = 10
QUERY_MIN_STARS = 3
WATCH_MAX_TERMS = 3


def _fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def cmd_init(args: argparse.Namespace) -> int:
    try:
        path = config_module.write_default()
    except FileExistsError:
        return _fail(f"config already exists at {config_module.CONFIG_PATH}")
    print(f"wrote {path}")
    print("next: export DOWSE_API_KEY=... (optional) and export GITHUB_TOKEN=... (recommended)")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    cfg = config_module.load()
    checks = [
        ("python", sys.version_info >= (3, 10), sys.version.split()[0]),
        ("config", os.path.exists(config_module.CONFIG_PATH), config_module.CONFIG_PATH),
        ("llm key", available(cfg), f"{cfg['llm']['api_key_env']} -> {cfg['llm']['base_url']}"),
        ("github token", bool(os.environ.get(cfg["github"]["token_env"])), cfg["github"]["token_env"]),
        ("report dir", os.path.isdir(cfg["output"]["report_dir"]), cfg["output"]["report_dir"]),
    ]
    fatal = 0
    for name, ok, detail in checks:
        print(f"[{'ok' if ok else 'warn'}] {name}: {detail}")
        if not ok and name in {"python", "config"}:
            fatal += 1
    print("\nllm key and github token are both optional.")
    return 1 if fatal else 0


def cmd_packs(args: argparse.Namespace) -> int:
    cfg = config_module.load()
    for name, topics in cfg["sources"]["packs"].items():
        marker = "*" if name == cfg["sources"]["pack"] else " "
        print(f"{marker} {name:<10} {len(topics)} topics")
    return 0


def cmd_prune(args: argparse.Namespace) -> int:
    print(f"cleared {store.prune(store.connect())} seen entries and the brief cache")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    rows = store.history(store.connect(), args.limit)
    if not rows:
        print("no reports yet")
        return 0
    for path, stamp, found in rows:
        print(f"{stamp[:19]}  {found:>3} tools  {path}")
    return 0


def _brief(cfg: dict, item: dict, connection, refresh: bool) -> str:
    """Return a brief, reusing the cached one unless a refresh is requested."""
    key = repo_key(item["url"])
    if not refresh:
        cached = store.get_brief(connection, key)
        if cached:
            return cached
    text = summarize(cfg, item)
    if not text.startswith("("):
        store.set_brief(connection, key, text)
        connection.commit()
    return text


def _load_config(args: argparse.Namespace) -> dict:
    cfg = config_module.load()
    config_module.apply_pack(cfg, cfg["sources"].get("pack", "all"))
    if getattr(args, "pack", None):
        config_module.apply_pack(cfg, args.pack)
    if args.max is not None:
        cfg["output"]["max_tools"] = min(args.max, HARD_CAP)
    if args.min_stars is not None:
        cfg["github"]["min_stars"] = args.min_stars
    if args.max_stars is not None:
        cfg["github"]["max_stars"] = args.max_stars
    if args.max_push_age is not None:
        cfg["github"]["max_push_age_days"] = args.max_push_age
    if args.no_summary:
        cfg["output"]["summarize"] = False
    return cfg


def _execute(cfg: dict, queries: list[str], connection, args: argparse.Namespace) -> int:
    if queries and args.min_stars is None:
        cfg["github"]["min_stars"] = min(cfg["github"]["min_stars"], QUERY_MIN_STARS)

    now = datetime.now()
    seen = lambda url: store.is_seen(connection, repo_key(url))  # noqa: E731
    quiet = args.json

    if not quiet:
        if queries:
            print(f"searching: {', '.join(queries)}")
        else:
            print(
                f"collecting pack {cfg['sources']['pack']} "
                f"({cfg['sources']['per_run_topics']} topics, "
                f"{cfg['sources']['per_run_keywords']} keywords)"
            )

    ranked = rank(sources.collect(cfg, now, queries or None), cfg, now, seen)
    picked = ranked[: cfg["output"]["max_tools"]]
    if not picked:
        print("nothing new matched the filters")
        return 0

    use_llm = cfg["output"]["summarize"] and available(cfg)
    summaries = []
    for item in picked:
        cached = None if args.refresh else store.get_brief(connection, repo_key(item["url"]))
        if cached:
            summaries.append(cached)
            continue
        if use_llm:
            if not quiet:
                print(f"summarizing {item['name']}")
            summaries.append(_brief(cfg, item, connection, True))
        else:
            summaries.append("")

    title = " / ".join(queries)
    if quiet:
        body, suffix = render.as_json(picked, summaries, now, title), ".json"
    else:
        render.terminal(picked, summaries)
        body, suffix = render.markdown(picked, summaries, now, title), ".md"

    path = render.write(cfg["output"]["report_dir"], body, now, suffix)
    for item in picked:
        store.mark_seen(connection, repo_key(item["url"]))
    connection.commit()
    store.record_report(connection, path, len(picked))

    if quiet:
        print(body)
    else:
        print(f"report: {path}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    if args.pack and args.pack not in config_module.PACKS:
        return _fail(f"unknown pack: {args.pack}")
    cfg = _load_config(args)
    queries = [q.strip() for q in (args.query or []) if q.strip()]
    return _execute(cfg, queries, store.connect(), args)


def cmd_watch_add(args: argparse.Namespace) -> int:
    connection = store.connect()
    added = 0
    for term in args.term:
        term = term.strip()
        if not term:
            continue
        if store.add_watch(connection, term):
            print(f"watching: {term}")
            added += 1
        else:
            print(f"already watched: {term}")
    return 0 if added or args.term else 1


def cmd_watch_list(args: argparse.Namespace) -> int:
    rows = store.list_watches(store.connect())
    if not rows:
        print("no watches yet")
        return 0
    for ident, term in rows:
        print(f"{ident:>3}  {term}")
    return 0


def cmd_watch_rm(args: argparse.Namespace) -> int:
    connection = store.connect()
    removed = [i for i in args.id if store.remove_watch(connection, i)]
    print(f"removed {len(removed)} watch(es)")
    return 0 if removed else 1


def cmd_watch_run(args: argparse.Namespace) -> int:
    connection = store.connect()
    terms = store.watch_terms(connection)
    if not terms:
        return _fail("no watches yet, add one with: dowse watch add \"term\"")
    cfg = _load_config(args)
    if len(terms) > WATCH_MAX_TERMS:
        print(f"using the first {WATCH_MAX_TERMS} watches")
    return _execute(cfg, terms[:WATCH_MAX_TERMS], connection, args)


def _latest(connection) -> str | None:
    rows = store.history(connection, 1)
    return rows[0][0] if rows else None


def cmd_show(args: argparse.Namespace) -> int:
    path = _latest(store.connect())
    if not path:
        return _fail("no reports yet")
    if not os.path.exists(path):
        return _fail(f"missing report: {path}")
    with open(path, encoding="utf-8") as handle:
        print(handle.read())
    return 0


def cmd_open(args: argparse.Namespace) -> int:
    path = _latest(store.connect())
    if not path:
        return _fail("no reports yet")
    if not os.path.exists(path):
        return _fail(f"missing report: {path}")
    subprocess.run(["xdg-open", path], check=False)
    print(path)
    return 0


def _run_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-n", "--max", type=int, help=f"how many tools (default 10, cap {HARD_CAP})")
    parser.add_argument("-p", "--pack", metavar="NAME", help="topic pack: web, hardware, mobile, reverse, all")
    parser.add_argument("--min-stars", type=int, help="override the minimum GitHub stars")
    parser.add_argument("--max-stars", type=int, help="override the maximum GitHub stars")
    parser.add_argument("--max-push-age", type=int, metavar="DAYS",
                        help="reject repos with no push in this many days")
    parser.add_argument("--refresh", action="store_true", help="regenerate cached briefs")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a terminal table")
    parser.add_argument("--no-summary", action="store_true", help="skip the model briefs")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dowse",
        description="Discover new security, hardware and reverse-engineering tools on demand.",
    )
    parser.add_argument("--version", action="version", version=f"dowse {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help=f"discover up to {HARD_CAP} new tools and write a report")
    run.add_argument("-q", "--query", action="append", metavar="TERM",
                     help="search a specific term instead of the rotation, repeatable")
    _run_args(run)
    run.set_defaults(func=cmd_run)

    sub.add_parser("init", help="write the default config").set_defaults(func=cmd_init)
    sub.add_parser("doctor", help="check environment and configuration").set_defaults(func=cmd_doctor)
    sub.add_parser("packs", help="list topic packs").set_defaults(func=cmd_packs)
    sub.add_parser("prune", help="forget every URL already reported").set_defaults(func=cmd_prune)

    history = sub.add_parser("history", help="list past reports")
    history.add_argument("-l", "--limit", type=int, default=20)
    history.set_defaults(func=cmd_history)

    watch = sub.add_parser("watch", help="saved searches")
    watch_sub = watch.add_subparsers(dest="watch_command", required=True)

    watch_add = watch_sub.add_parser("add", help="save a search term")
    watch_add.add_argument("term", nargs="+")
    watch_add.set_defaults(func=cmd_watch_add)

    watch_sub.add_parser("list", help="list saved searches").set_defaults(func=cmd_watch_list)

    watch_rm = watch_sub.add_parser("rm", help="remove saved searches by id")
    watch_rm.add_argument("id", nargs="+", type=int)
    watch_rm.set_defaults(func=cmd_watch_rm)

    watch_run = watch_sub.add_parser("run", help="run the saved searches")
    _run_args(watch_run)
    watch_run.set_defaults(func=cmd_watch_run)

    show = sub.add_parser("show", help="print the newest report")
    show.set_defaults(func=cmd_show)

    open_cmd = sub.add_parser("open", help="open the newest report")
    open_cmd.set_defaults(func=cmd_open)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\ninterrupted")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())

from datetime import datetime, timedelta

from dowse.rank import JUNK_NAME, keep, rank, score

NOW = datetime(2026, 1, 1, 12, 0, 0)
CONFIG = {
    "github": {
        "min_stars": 15,
        "max_stars": 100,
        "max_age_days": 1500,
        "max_push_age_days": 120,
    }
}


def make(stars=50, age=30, name="owner/tool", description="does a thing", pushed_age=5):
    return {
        "source": "github",
        "category": "security",
        "name": name,
        "url": f"https://github.com/{name}",
        "description": description,
        "stars": stars,
        "created": (NOW - timedelta(days=age)).date(),
        "pushed": (NOW - timedelta(days=pushed_age)).date(),
        "boost": 0.0,
        "archived": False,
        "fork": False,
    }


def never_seen(url):
    return False


def test_fresh_repo_outranks_old_repo_with_more_stars():
    fresh = make(stars=60, age=10, name="a/fresh")
    old = make(stars=90, age=900, name="a/old")
    assert score(fresh, NOW) > score(old, NOW)


def test_junk_names_are_rejected():
    assert JUNK_NAME.search("someone/awesome-security")
    assert not keep(make(name="someone/awesome-security"), CONFIG, NOW, never_seen)


def test_low_star_and_stale_repos_are_rejected():
    assert not keep(make(stars=3), CONFIG, NOW, never_seen)
    assert not keep(make(age=2000), CONFIG, NOW, never_seen)


def test_high_star_repos_are_rejected():
    assert not keep(make(stars=5000), CONFIG, NOW, never_seen)


def test_repo_without_recent_push_is_rejected():
    assert not keep(make(pushed_age=400), CONFIG, NOW, never_seen)
    assert keep(make(pushed_age=10), CONFIG, NOW, never_seen)


def test_missing_description_is_rejected():
    assert not keep(make(description=""), CONFIG, NOW, never_seen)


def test_rank_sorts_by_score_descending():
    items = [make(stars=50, age=5, name="a/one"), make(stars=80, age=300, name="a/two")]
    assert rank(items, CONFIG, NOW, never_seen)[0]["name"] == "a/one"

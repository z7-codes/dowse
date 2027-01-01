import json
from datetime import date, datetime

from dowse.render import as_json

NOW = datetime(2026, 1, 1, 12, 0, 0)
ITEM = {
    "name": "owner/tool",
    "url": "https://github.com/owner/tool",
    "source": "github",
    "category": "security",
    "stars": 40,
    "created": date(2025, 12, 1),
    "pushed": date(2025, 12, 28),
    "score": 1.2,
}
BRIEF = "One.\nTwo.\nThree.\nFour.\nFive."


def test_json_has_expected_shape():
    payload = json.loads(as_json([ITEM], [BRIEF], NOW, "bios unlock"))
    assert payload["query"] == "bios unlock"
    tool = payload["tools"][0]
    assert tool["name"] == "owner/tool"
    assert tool["created"] == "2025-12-01"
    assert tool["brief"]["what_it_is"] == "One."
    assert tool["brief"]["legal"] == "Five."


def test_json_is_valid_without_brief():
    payload = json.loads(as_json([ITEM], [""], NOW))
    assert payload["tools"][0]["brief"] == {}

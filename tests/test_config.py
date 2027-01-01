from dowse.config import DEFAULTS, PACKS, apply_pack


def base():
    return {"sources": {"pack": "all", "packs": PACKS, "topics": PACKS["all"]}}


def test_apply_pack_swaps_topics():
    cfg = base()
    assert apply_pack(cfg, "hardware")
    assert cfg["sources"]["pack"] == "hardware"
    assert cfg["sources"]["topics"] == PACKS["hardware"]


def test_apply_pack_rejects_unknown():
    cfg = base()
    assert not apply_pack(cfg, "nope")
    assert cfg["sources"]["pack"] == "all"


def test_defaults_carry_the_new_keys():
    assert "max_push_age_days" in DEFAULTS["github"]
    assert DEFAULTS["sources"]["pack"] in PACKS

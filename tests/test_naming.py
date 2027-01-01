from dowse.sources.naming import repo_key, repo_name


def test_key_ignores_scheme_www_case_and_git():
    variants = [
        "https://github.com/Owner/Tool",
        "http://www.github.com/owner/tool/",
        "https://github.com/owner/tool.git",
    ]
    assert {repo_key(v) for v in variants} == {"github.com/owner/tool"}


def test_key_keeps_non_github_urls_usable():
    assert repo_key("https://example.com/a/") == "example.com/a"


def test_repo_name_extracts_slug():
    assert repo_name("https://github.com/owner/tool") == "owner/tool"
    assert repo_name("https://example.com/x") == "https://example.com/x"

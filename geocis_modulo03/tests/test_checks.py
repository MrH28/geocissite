from geocis_qa.checks import normalize_base_url, is_internal, extract_page_links

def test_normalize_base_url_adds_https_and_slash():
    assert normalize_base_url("example.org") == "https://example.org/"

def test_normalize_base_url_rejects_invalid():
    try:
        normalize_base_url("ftp://example.org")
    except ValueError:
        assert True
    else:
        assert False

def test_is_internal_uses_hostname():
    assert is_internal("https://example.org/page", "https://example.org/")
    assert not is_internal("https://other.org/page", "https://example.org/")

def test_extract_page_links_resolves_relative_and_ignores_mailto():
    html = """
    <a href="/sobre/">Sobre</a>
    <a href="https://external.org/info">Externo</a>
    <a href="mailto:contato@example.org">E-mail</a>
    <a href="#top">Topo</a>
    """
    links = extract_page_links("https://example.org/", html, "https://example.org/")
    assert "https://example.org/sobre/" in links
    assert "https://external.org/info" in links
    assert len(links) == 2

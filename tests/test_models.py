import pytest

from netprobe.models import parse_target


def test_https_defaults():
    t = parse_target("example.com/a?b=1")
    assert (t.scheme, t.host, t.port, t.path) == ("https", "example.com", 443, "/a?b=1")
    assert t.url == "https://example.com/a?b=1"


def test_http_custom_port_in_host_header():
    t = parse_target("http://localhost:8080")
    assert (t.is_tls, t.port, t.path, t.host_header) == (False, 8080, "/", "localhost:8080")


def test_rejects_other_schemes():
    with pytest.raises(ValueError):
        parse_target("ftp://example.com")

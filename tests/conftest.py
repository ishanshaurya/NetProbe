import pytest

from netprobe.demo import make_self_signed


@pytest.fixture(scope="session")
def cert_pair(tmp_path_factory):
    pair = make_self_signed(tmp_path_factory.mktemp("certs"))
    if pair is None:
        pytest.skip("openssl CLI not available")
    return pair

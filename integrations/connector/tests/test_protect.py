import os

import pytest

from puppet_connector.protect import protect, unprotect


def test_what_is_protected_can_be_read_again_and_is_not_in_plain_sight():
    kept = protect(b"a secret")
    assert unprotect(kept) == b"a secret"
    if os.name == "nt":
        assert b"a secret" not in kept
        with pytest.raises(OSError):
            unprotect(kept[:-5] + b"wrong")

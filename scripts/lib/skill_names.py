"""One name per skill repository, whichever organisation name a record carries.

The GitHub organisation `netresearch` is called `lufox-digital` since
2026-12-04. Stored results, provision paths and recorded decisions keep the
name they were written with, so every comparison of two records goes through
`current` first. Records are never rewritten.
"""

from __future__ import annotations

import re

FORMER_OWNER = "netresearch"
OWNER = "lufox-digital"

# The owner as a whole path segment: at the start of `owner/repo@ref`, or behind
# the host in a cache path. `x-netresearch/` and `netresearch-x/` are others.
_FORMER = re.compile(rf"(^|github\.com/){FORMER_OWNER}/")


def current(name: str) -> str:
    """`name` with the organisation's current name; anything else unchanged."""
    return _FORMER.sub(rf"\g<1>{OWNER}/", name)

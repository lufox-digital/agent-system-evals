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

# The owner at the start of `owner/repo@ref`, or behind the host in the cache path
# of a provision entry, `name@/…/skills/github.com/owner/repo/commit`. A Git ref can
# hold the same words, and it stays as it is.
_FORMER = re.compile(
    rf"^((?:[^@/]+@/[^@]*?/skills/github\.com/)?){FORMER_OWNER}/"
)


def current(name: str) -> str:
    """`name` with the organisation's current name; anything else unchanged."""
    return _FORMER.sub(rf"\g<1>{OWNER}/", name)


def same_provision(a: dict, b: dict) -> bool:
    """Did both arms get the same stack?

    The digest covers the skills' cache paths, and those name the organisation.
    Two runs of the same commits, one from before the rename, differ there and
    nowhere else, so unequal digests are checked against the provision itself.
    """
    if a.get("provision_digest") == b.get("provision_digest"):
        return True
    pa, pb = a.get("provision"), b.get("provision")
    if not pa or not pb:
        return False

    def normalised(provision: dict) -> dict:
        skills = provision.get("skills") or []
        return {
            **provision,
            "skills": sorted(current(entry) for entry in skills),
        }

    return normalised(pa) == normalised(pb)

"""All cases, in one list. Case ids must be unique."""

from cases import CASES as STAGE2
from cases_more import ALL as STAGE3

CASES = STAGE2 + STAGE3
BY_ID = {}
for _c in CASES:
    if _c.id in BY_ID:
        raise SystemExit("duplicate case id: %s" % _c.id)
    BY_ID[_c.id] = _c

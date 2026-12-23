"""All cases, in one list. Case ids must be unique."""

from cases import CASES as STAGE2
from cases_more import ALL as STAGE3
from cases_db import ALL as DATABASES
from cases_tests import ALL as TESTRUNNERS
from cases_pkg import ALL as PACKAGES

CASES = STAGE2 + STAGE3 + DATABASES + TESTRUNNERS + PACKAGES
BY_ID = {}
for _c in CASES:
    if _c.id in BY_ID:
        raise SystemExit("duplicate case id: %s" % _c.id)
    BY_ID[_c.id] = _c

"""All cases, in one list. Case ids must be unique."""

from cases import CASES as STAGE2
from cases_more import ALL as STAGE3
from cases_db import ALL as DATABASES
from cases_tests import ALL as TESTRUNNERS
from cases_pkg import ALL as PACKAGES
from cases_six import all_cases as _six_a
from cases_six_b import all_cases as _six_b
from cases_six_c import all_cases as _six_c
from cases_six_d import all_cases as _six_d
from cases_six_e import all_cases as _six_e

STAGE6 = _six_a() + _six_b() + _six_c() + _six_d() + _six_e()
from agent_trial import ALL as TRIALS

CASES = STAGE2 + STAGE3 + DATABASES + TESTRUNNERS + PACKAGES + STAGE6 + TRIALS
BY_ID = {}
for _c in CASES:
    if _c.id in BY_ID:
        raise SystemExit("duplicate case id: %s" % _c.id)
    BY_ID[_c.id] = _c

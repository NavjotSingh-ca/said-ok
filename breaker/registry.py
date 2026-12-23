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
from cases_six_f import all_cases as _six_f
from cases_db2 import all_cases as _db2
from cases_host import all_cases as _host
from cases_docs import all_cases as _docs
from cases_eleven import all_cases as _eleven
from cases_twelve import all_cases as _twelve

STAGE6 = _six_a() + _six_b() + _six_c() + _six_d() + _six_e() + _six_f() + _db2() + _host() + _docs() + _eleven() + _twelve()
from agent_trial import ALL as TRIALS

CASES = STAGE2 + STAGE3 + DATABASES + TESTRUNNERS + PACKAGES + STAGE6 + TRIALS
BY_ID = {}
for _c in CASES:
    if _c.id in BY_ID:
        raise SystemExit("duplicate case id: %s" % _c.id)
    BY_ID[_c.id] = _c

# Stage 10: the same commands under faults that were not tried yet (cases_ten.py).
import cases_ten as _ten  # noqa: E402

for _c in _ten.all_cases(BY_ID):
    if _c.id.lower() in {i.lower() for i in BY_ID}:
        raise SystemExit("duplicate case id: %s" % _c.id)
    BY_ID[_c.id] = _c
    CASES.append(_c)

# These lie on Alpine, where BusyBox provides them, and had no check of their own.
# The same safer form as elsewhere: pipe through cat, which reports write errors
# (BusyBox cat too: it ended with 1 on a full disk in our plain repeats).
from cases import Cure as _Cure  # noqa: E402

CAT_CURE_FOR = ["comm--disk-full-middle", "factor--dev-full", "factor--disk-full-middle",
                "md5sum--dev-full", "md5sum--disk-full", "sha1sum--disk-full", "sha256sum--disk-full",
                "sha512sum--dev-full", "sha512sum--disk-full", "wc-l--disk-full", "wc-l--dev-full",
                "awk-NR--dev-full", "awk-NR--disk-full-middle", "grep-l--dev-full", "grep-l--disk-full",
                "grep-n--dev-full", "grep-n--disk-full-middle", "hexdump-C--dev-full", "hexdump-C--disk-full-middle",
                "id--dev-full", "id--disk-full", "ls-R--dev-full", "ls-R--disk-full",
                "uname-a--dev-full", "uname-a--disk-full", "wc-w--dev-full", "wc-w--disk-full",
                # macOS's own tools that said 0 on a full disk (FAT run, not published)
                "column-t--disk-full-middle", "fmt--disk-full-middle", "printenv--disk-full-middle",
                "rev--disk-full-middle", "seq--disk-full-middle", "tail--disk-full-middle",
                "tail-c--disk-full-middle", "tail-n-plus--disk-full-middle",
                "md5sum-many--disk-full-middle", "sha256sum-many--disk-full-middle",
                "comm--dev-full", "sha1sum--dev-full", "sha256sum--dev-full"]
for _i in CAT_CURE_FOR:
    _c = BY_ID[_i]
    if not _c.cures and _c.command.endswith(" > {out}"):
        _c.cures.append(_Cure("set -o pipefail; " + _c.command[: -len(" > {out}")] + " | cat > {out}",
                              "set -o pipefail, and pipe through cat, which reports write errors"))

from cases_eleven import add_cures as _add_cures  # noqa: E402
_add_cures(BY_ID)

from cases_twelve import add_cures as _add_cures_12  # noqa: E402
_add_cures_12(BY_ID)

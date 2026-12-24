# Adding a command

Thank you for helping. A result only goes in when it passes every rule in [METHOD.md](METHOD.md), and the test program checks those rules for you.

## The short way: tell us

Open an issue with the form "This command said OK when it failed". Give the command, what went wrong, and how to make it happen again.

## The full way: add a case

You need Docker and Python 3.

1. Pick the file in `breaker/` that fits: `cases_more.py` (tools, archives, languages, shell), `cases_db.py` (databases), `cases_tests.py` (test runners), `cases_pkg.py` (package managers).
2. Add a `Case(...)` with:
   - an id like `tool-form--fault`, for example `curl-o--http-404`;
   - the command **as its documentation or popular guides write it**, with `{out}` for the output file and `{url}` for our local server;
   - the promise, in one sentence, and a link to where the documentation says it;
   - a fault from `breaker/faults.py` (or a new one, with its proof);
   - a checker that decides from the result itself, never from the tool's exit code or text, and that has a `damage()` so the test program can show it says no;
   - a setup that writes the input into the run's empty folder.
3. Run it: `./break run YOUR-CASE-ID`. The first good runs must pass, the checker must notice the damaged result, and each fault run needs proof.
4. If it lies, add a cure: a short check or a safer form. It is tested both under the fault and in good runs. Add a note to `data/notes.json` saying whether the manual documents it, and where you looked.
5. Rebuild: `python3 tools/build_data.py && python3 tools/build_lookup.py && python3 tools/build_readme.py && python3 tools/build_site.py`, then run the tests: `python3 -m unittest discover -s tests` and `node --test tests/*.test.mjs`.
6. Open a pull request with the raw record in `data/raw/`.

## Rules that are never bent

- Every server in a test runs inside the test container. No test talks to anyone else's server.
- Tests run as an ordinary user, in a new empty folder, in a throwaway container with the network off.
- No result, number or quote is typed by hand. Everything published comes from `data/raw/`.
- Be fair to the makers: describe exactly what happened. "Lie" is a short word, not an accusation.

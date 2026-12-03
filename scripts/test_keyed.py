"""Replay the hand merge of gyroflow#1141's Cargo.toml (2026-12-03) through keyed_merge() and check the
stop cases.

    python3 scripts/test_keyed.py scripts <clone of yasumorishima/gyroflow with upstream fetched>
"""
import subprocess
import sys

sys.path.insert(0, sys.argv[1])
import auto_resolve as ar  # noqa: E402

repo = sys.argv[2]
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + detail) if detail and not ok else ''}")


def show(rev, f):
    return ar.blob(repo, rev, f)


# 1. the real conflict: PR head e531fa03 against upstream f2809fe2, the hand result is f8b64e7
f = "src/core/Cargo.toml"
start, up, hand = "e531fa03092ffce7cf91b77ee9ccf4780ab4cd1b", "f2809fe2f011bcfe95fe8263a6978c61d19693b8", "f8b64e78f5f6eecd0da14fd43a370362835dfde5"
base = subprocess.run(["git", "merge-base", start, up], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
got = ar.keyed_merge(f, show(base, f), show(start, f), show(up, f))
want = show(hand, f)
check("gyroflow#1141 src/core/Cargo.toml equals the hand merge byte for byte", got.encode() == want.encode())
check("CRLF kept", got.count("\r\n") == got.count("\n") and "\r\n" in got)

# 2. synthetic cases (LF and CRLF)
for nl in ("\n", "\r\n"):
    j = lambda *ls: "".join(x + nl for x in ls)  # noqa: E731
    head = ["[dependencies]"]
    B = j(*head, 'a = "1"', 'c = "1"', 'z = "1"')
    O = j(*head, 'a = "1"', 'b = "1"', 'c = "1"', 'z = "1"')
    T = j(*head, 'a = "2"', 'c = "2"', 'z = "1"')
    check(f"PR adds b between bumps a and c ({nl!r})",
          ar.keyed_merge("Cargo.toml", B, O, T) == j(*head, 'a = "2"', 'b = "1"', 'c = "2"', 'z = "1"'))
    # upstream removes c next to the PR's addition
    T2 = j(*head, 'a = "2"', 'z = "1"')
    check(f"upstream removal is kept ({nl!r})",
          ar.keyed_merge("Cargo.toml", B, O, T2) == j(*head, 'a = "2"', 'b = "1"', 'z = "1"'))

    def stops(name, b, o, t, needle):
        try:
            r = ar.keyed_merge("Cargo.toml", b, o, t)
            check(name, False, f"merged instead of stopping: {r!r}")
        except ar.Stop as e:
            check(name, needle in str(e), str(e))

    stops(f"both change one name stops ({nl!r})", B, j(*head, 'a = "3"', 'b = "1"', 'c = "1"', 'z = "1"'), T,
          "both this PR and upstream changed `a`")
    stops(f"a comment in the hunk stops ({nl!r})", B, j(*head, 'a = "1"', '# note', 'c = "1"', 'z = "1"'), T,
          "not `name = value`")
    stops(f"a table header in the hunk stops ({nl!r})", B,
          j(*head, 'a = "1"', "[features]", 'c = "1"', 'z = "1"'), T, "not `name = value`")

    stops(f"both add one name with different lines stops ({nl!r})", B,
          j(*head, 'a = "1"', 'b = "1"', 'c = "1"', 'z = "1"'), j(*head, 'a = "2"', 'b = "9"', 'c = "2"', 'z = "1"'),
          "both this PR and upstream changed `b`")
    # both add the same line: kept once
    check(f"both add the same line ({nl!r})", ar.keyed_merge(
        "Cargo.toml", B, O, j(*head, 'a = "2"', 'b = "1"', 'c = "2"', 'z = "1"')) ==
        j(*head, 'a = "2"', 'b = "1"', 'c = "2"', 'z = "1"'))
    # the PR adds b in the hunk while upstream adds b further down the same table: duplicate key
    far = ['y%d = "1"' % i for i in range(6)]
    B3 = j(*head, 'a = "1"', 'c = "1"', *far, 'z = "1"')
    O3 = j(*head, 'a = "1"', 'b = "1"', 'c = "1"', *far, 'z = "1"')
    T3 = j(*head, 'a = "2"', 'c = "2"', *far, 'z = "1"', 'b = "2"')
    stops(f"a name added again outside the hunk stops ({nl!r})", B3, O3, T3, "not valid TOML")

# line endings: upstream LF, the PR's added line CRLF
stops("a CRLF line in an LF file stops", '[d]\na = "1"\nc = "1"\n', '[d]\na = "1"\nb = "1"\r\nc = "1"\n',
      '[d]\na = "2"\nc = "2"\n', "mixed line endings")
# a content line that looks like a marker is never written out
stops("a marker-like line stops", '[d]\na = "1"\nc = "1"\n', '[d]\na = "1"\n=======\nc = "1"\n',
      '[d]\na = "2"\nc = "2"\n', "")
# PR removes a name upstream left alone, next to an upstream bump
check("the PR's removal is kept", ar.keyed_merge("Cargo.toml", '[d]\na = "1"\nb = "1"\nc = "1"\n',
      '[d]\na = "1"\nc = "1"\n', '[d]\na = "2"\nb = "1"\nc = "2"\n') == '[d]\na = "2"\nc = "2"\n')

# 3. a clean merge passes through unchanged
B = '[d]\na = "1"\n\n\n\nz = "1"\n'
check("clean merge passes through", ar.keyed_merge("Cargo.toml", B, B.replace('a = "1"', 'a = "2"'),
      B.replace('z = "1"', 'z = "2"')) == '[d]\na = "2"\n\n\n\nz = "2"\n')

# 4. wait_ci: a failed fork CI is Transient only when its log names an outside cause the project lists
import types  # noqa: E402

p = dict(ar.PROJECTS["gyroflow"], ci_timeout_min=1)
run = {"id": 1, "html_url": "u", "status": "completed", "run_attempt": 2}
real = (ar.wait_run, ar.gh_json, ar.sh, ar.time.sleep)
ar.wait_run = lambda *a, **k: run
ar.gh_json = lambda path, **k: {"jobs": [{"name": n, "conclusion": "failure"} for n in p["required_jobs"]]}
ar.time.sleep = lambda s: None
for name, log, want in [
        ("MDK nightly mismatch is transient", "x\n[mdk] the MDK ABI headers and SDK are from different nightly "
         "builds (by upload time ...)\nerror: recipe `mdk` failed\n", ar.Transient),
        ("a compile error is not", "error[E0425]: cannot find value `x` in this scope\n", ar.Stop)]:
    ar.sh = lambda cmd, cwd=None, check=True, env=None, _log=log: types.SimpleNamespace(
        stdout=_log if cmd[:3] == ["gh", "run", "view"] else "", stderr="", returncode=0)
    try:
        ar.wait_ci(p, "0" * 40, "auto-merge/x")
        check(name, False, "returned")
    except ar.Stop as e:
        check(name, type(e) is want, f"{type(e).__name__}: {e}")
ar.wait_run, ar.gh_json, ar.sh, ar.time.sleep = real

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)

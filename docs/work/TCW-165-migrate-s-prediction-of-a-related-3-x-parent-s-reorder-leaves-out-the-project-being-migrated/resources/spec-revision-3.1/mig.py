import sys, os, io, contextlib
sys.path.insert(0, sys.argv[1]); import tcw.cli
for d in sys.argv[2:]:
    os.chdir(d); e = io.StringIO()
    with contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()):
        try: tcw.cli.main(["migrate", "--no-jira"])
        except SystemExit: pass
    print(d, [l for l in e.getvalue().splitlines() if "D8" in l][:2])

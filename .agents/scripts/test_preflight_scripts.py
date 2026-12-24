#!/usr/bin/env python3
"""Offline fixtures for preflight-each.py and preflight-brief.py, in
throwaway repos with a bare `origin`. preflight-each runs a
stand-in check (PREFLIGHT_EACH_CMD) and must leave no worktree behind, on
success, failure, SIGTERM, and SIGINT (to it, or its whole process
group, with and without --jobs), must kill a job's whole group (members
that ignore TERM or outlive the leader), must take its jobs down when
SIGKILLed (PR_SET_PDEATHSIG), and its sweep must remove only worktrees it
marked itself for a dead run on this host and boot -- never an unmarked,
mismatched, nested or main checkout, whatever its name. It also must keep
commit order under --jobs, clamp --jobs by memory (cgroup included; 1
when unreadable), and cache only passing checks by flake tree.
preflight-brief runs a fixture repo's own `preflight` recipe: order,
tails, fail-fast (a step waiting for a slot included), the serial-last step, the cached check, TEST_JOBS
split, a step that can't start, repeated signals. Stdlib (plus `just`
for preflight-brief); runs in `just preflight`.
"""
import importlib.util
import json
import os
import queue
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
EACH = HERE / "preflight-each.py"
BRIEF = HERE / "preflight-brief.py"
GIT_ENV = dict(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def _proc_start(pid):
    """/proc start time of a live, non-zombie pid, else None."""
    try:
        st = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return None
    fields = st[st.rindex(")") + 2:].split()
    return None if fields[0] == "Z" else int(fields[19])


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True,
                          env=dict(os.environ, **GIT_ENV)).stdout.strip()


def commit(cwd, name, text="x\n", msg=None):
    (Path(cwd) / name).write_text(text)
    git(cwd, "add", name)
    git(cwd, "commit", "-qm", msg or f"add {name}")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(os.path.realpath(self.tmp.name))
        bin_ = self.t / "bin"
        bin_.mkdir()
        self.env = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}",
                        **GIT_ENV)
        self.env.pop("AGENT_SCRATCH", None)
        # The settings of whatever preflight run started this test must not
        # reach the fixture runs (limits, cached check, status file, tail).
        for name in [name for name in self.env if name.startswith("PREFLIGHT_")]:
            del self.env[name]
        self.origin = self.t / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "experimental",
                        str(self.origin)], check=True)
        self.repo = self.t / "repo"
        subprocess.run(["git", "init", "-q", "-b", "experimental",
                        str(self.repo)], check=True)
        commit(self.repo, "base")
        git(self.repo, "remote", "add", "origin", str(self.origin))
        git(self.repo, "push", "-qu", "origin", "experimental")
        self.root = self.t / "scratch"

    def tearDown(self):
        self.tmp.cleanup()

    def run_(self, *args, cwd=None, script=EACH, env=None):
        return subprocess.run([str(script), *args], cwd=cwd or self.repo,
                              env=env or self.env, text=True,
                              capture_output=True)

    def worktrees(self):
        return [line[9:] for line in git(self.repo, "worktree", "list",
                                   "--porcelain").splitlines()
                if line.startswith("worktree ")]


class PreflightEach(Base):
    CHECK = ('if [ -e bad ]; then echo "FAIL  step"; echo boom; exit 1; fi;'
             ' echo "preflight passed: 3 steps"')

    def setUp(self):
        super().setUp()
        # Plenty of memory unless a test says otherwise: --jobs must not be
        # clamped by whatever the host running the tests has free.
        (self.t / "meminfo").write_text("MemAvailable: 1073741824 kB\n")
        self.env["PREFLIGHT_EACH_MEMINFO"] = str(self.t / "meminfo")
        # No cgroup limit unless a test sets one.
        self.env["PREFLIGHT_EACH_PROC_CGROUP"] = str(self.t / "no-such-cgroup")
        self.setup_tmpdir()
        git(self.repo, "switch", "-qc", "feat/e")
        commit(self.repo, "one", msg="feat: one")
        commit(self.repo, "bad", msg="feat: breaks it")
        git(self.repo, "rm", "-q", "bad")
        git(self.repo, "commit", "-qm", "fix: unbreak")

    def each(self, check, *args):
        return self.run_(*args, script=EACH,
                         env=dict(self.env, PREFLIGHT_EACH_CMD=check))

    def test_one_line_per_commit_and_failure_tail(self):
        result = self.each(self.CHECK)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertIn("3 commits in origin/experimental..HEAD", lines[0])
        self.assertRegex(lines[1], r"^ok   [0-9a-f]{8} feat: one  \(3 steps, \d+s\)$")
        self.assertRegex(lines[2], r"^FAIL [0-9a-f]{8} feat: breaks it")
        self.assertIn("     boom", lines)
        self.assertRegex(lines[-1], r"^ok   [0-9a-f]{8} fix: unbreak")
        self.assertEqual(self.worktrees(), [str(self.repo)])

    def test_all_green_and_range(self):
        result = self.each(self.CHECK, "HEAD~3..HEAD~2")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertEqual(self.worktrees(), [str(self.repo)])

    def test_empty_and_bad_range(self):
        result = self.each(self.CHECK, "HEAD..HEAD")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "no commits in HEAD..HEAD"))
        self.assertEqual(self.each(self.CHECK, "nope..nada").returncode, 2)

    def interrupt(self, sig, *args, group=False, jobs=1):
        """Start a run whose check sleeps, signal it once its worktrees
        exist (to the pid, or the whole process group as a terminal's ^C
        does), and assert it exits 130 promptly with none left."""
        before = self.worktrees()
        proc = subprocess.Popen([str(EACH), *args], cwd=self.repo, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=dict(self.env, PREFLIGHT_EACH_CMD="sleep 30"),
                             start_new_session=group)
        proc.stdout.readline()  # the header: the worktrees exist by now
        self.assertEqual(len(self.worktrees()), len(before) + jobs)
        time.sleep(0.3)      # let the checks start
        t0 = time.time()
        if group:
            os.killpg(proc.pid, sig)
        else:
            proc.send_signal(sig)
        _, err = proc.communicate(timeout=15)
        self.assertLess(time.time() - t0, 15)
        self.assertEqual(proc.returncode, 130, err)
        self.assertIn("interrupted", err)
        self.assertEqual(self.worktrees(), before)
        self.assertEqual(list(self.t.glob("tmp/preflight-each.*")), [])

    def setup_tmpdir(self):
        (self.t / "tmp").mkdir(exist_ok=True)
        self.env["TMPDIR"] = str(self.t / "tmp")

    def test_sigterm_cleans_up(self):
        self.setup_tmpdir()
        self.interrupt(signal.SIGTERM)

    def test_sigint_cleans_up(self):
        self.setup_tmpdir()
        self.interrupt(signal.SIGINT)

    def test_sigint_to_process_group_cleans_up(self):
        self.setup_tmpdir()
        self.interrupt(signal.SIGINT, group=True)

    def test_sighup_with_jobs_cleans_up(self):
        self.setup_tmpdir()
        self.interrupt(signal.SIGHUP, "--jobs", "2", group=True, jobs=2)

    def test_check_that_ignores_sigterm_is_killed_before_cleanup(self):
        self.setup_tmpdir()
        pidfile = self.t / "pid"
        proc = subprocess.Popen(
            [str(EACH)], cwd=self.repo, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=dict(self.env, PREFLIGHT_EACH_CMD=(
                f"trap '' TERM INT HUP; echo $$ > {pidfile}; exec sleep 30")))
        proc.stdout.readline()
        while not pidfile.exists() or not pidfile.read_text().strip():
            time.sleep(0.05)
        pid = int(pidfile.read_text())
        proc.send_signal(signal.SIGINT)
        proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 130)
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)
        self.assertEqual(self.worktrees(), [str(self.repo)])

    # -- the stale-worktree sweep ------------------------------------------
    def dead_pid(self):
        proc = subprocess.Popen(["true"])
        proc.wait()
        return proc.pid

    def marked(self, name, pid, host=None, boot=None, start=123, repo=None):
        """A worktree marked as preflight-each's own: locked with its
        reason, and the marker file in its admin dir."""
        repo = repo or self.repo
        host = host or socket.gethostname()
        boot = boot or Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        path = self.t / "tmp" / name
        reason = f"preflight-each:{host}:{boot}:{pid}:{start}"
        git(repo, "worktree", "add", "-q", "--detach", "--lock", "--reason",
            reason, str(path), "HEAD")
        admin = Path(git(path, "rev-parse", "--path-format=absolute", "--git-dir"))
        (admin / "preflight-each.json").write_text(json.dumps(
            {"host": host, "boot": boot, "pid": pid, "start": start,
             "path": str(path), "pgids": []}))
        return path

    def test_sweeps_only_marked_dead_runs_of_this_boot(self):
        dead = self.dead_pid()
        stale = self.marked(f"preflight-each.{dead}.abc", dead)
        other_boot = self.marked(f"preflight-each.{dead}.boot", dead, boot="other-boot")
        other_host = self.marked(f"preflight-each.{dead}.host", dead, host="elsewhere")
        alive = self.marked(f"preflight-each.{os.getpid()}.live", os.getpid(),
                            start=_proc_start(os.getpid()))
        result = self.each(self.CHECK, "HEAD~1..HEAD")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("removed 1 worktree(s) left by a killed run", result.stderr)
        self.assertFalse(stale.exists())
        for kept in (other_boot, other_host, alive):
            self.assertTrue(kept.exists())
            self.assertIn(str(kept), self.worktrees())

    def test_sweep_ignores_unmarked_and_mismatched_worktrees(self):
        dead = self.dead_pid()
        tmp = self.t / "tmp"
        # A user worktree with a matching name, dirty, no lock or marker.
        user = tmp / f"preflight-each.{dead}.user"
        git(self.repo, "worktree", "add", "-q", "--detach", str(user), "HEAD")
        (user / "base").write_text("user's edit\n")
        # Locked with the right reason but no marker file.
        lonely = tmp / f"preflight-each.{dead}.nomarker"
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        git(self.repo, "worktree", "add", "-q", "--detach", "--lock", "--reason",
            f"preflight-each:{socket.gethostname()}:{boot}:{dead}:1",
            str(lonely), "HEAD")
        # A marked one outside the temp dir.
        deeper = tmp / "sub"
        deeper.mkdir()
        nested = self.marked(f"sub/preflight-each.{dead}.nested", dead)
        # Huge numbers in the name and the reason: skipped, no crash.
        huge = self.marked("preflight-each.9999999999.huge", 10**30)
        result = self.each(self.CHECK, "HEAD~1..HEAD")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("removed", result.stderr)
        for kept in (user, lonely, nested, huge):
            self.assertIn(str(kept), self.worktrees())
        self.assertEqual((user / "base").read_text(), "user's edit\n")

    def test_sweep_never_touches_the_main_checkout(self):
        # The checkout preflight-each runs from is itself named like one of
        # its worktrees, sits in its temp dir, and carries a dead run's
        # marker in .git/: still never swept.
        dead = self.dead_pid()
        main = self.t / "tmp" / f"preflight-each.{dead}.repo"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(main)],
                       check=True, env=self.env)
        git(main, "switch", "-qc", "feat/m")
        commit(main, "m")
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        (main / ".git" / "preflight-each.json").write_text(json.dumps(
            {"host": socket.gethostname(), "boot": boot, "pid": dead,
             "start": 1, "path": str(main), "pgids": []}))
        result = self.run_(cwd=main, script=EACH,
                      env=dict(self.env, PREFLIGHT_EACH_CMD=self.CHECK))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((main / "m").exists())
        self.assertNotIn("removed", result.stderr)

    def test_sigkilled_run_takes_its_jobs_down_and_is_swept_next_time(self):
        pidfile = self.t / "pid"
        proc = subprocess.Popen(
            [str(EACH)], cwd=self.repo, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=dict(self.env, PREFLIGHT_EACH_CMD=f"echo $$ > {pidfile}; exec sleep 30"))
        proc.stdout.readline()
        while not pidfile.exists() or not pidfile.read_text().strip():
            time.sleep(0.05)
        job = int(pidfile.read_text())
        proc.kill()
        proc.communicate(timeout=10)
        deadline = time.time() + 5   # PR_SET_PDEATHSIG: the kernel TERMs it
        while time.time() < deadline and _proc_start(job) is not None:
            time.sleep(0.05)
        self.assertIsNone(_proc_start(job))
        self.assertEqual(len(self.worktrees()), 2)   # left behind, marked
        result = self.each(self.CHECK, "HEAD~1..HEAD")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("removed 1 worktree(s) left by a killed run", result.stderr)
        self.assertEqual(self.worktrees(), [str(self.repo)])
        self.assertEqual(list((self.t / "tmp").glob("preflight-each.*")), [])

    def test_job_member_outliving_its_leader_is_killed(self):
        pidfile = self.t / "member"
        result = self.each(f"sh -c 'trap \"\" TERM; exec sleep 30' & echo $! > {pidfile}; "
                      + self.CHECK, "HEAD~1..HEAD")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIsNone(_proc_start(int(pidfile.read_text())))
        self.assertEqual(self.worktrees(), [str(self.repo)])

    def test_jobs_keep_commit_order(self):
        # The first commit is the slowest, so with 3 jobs it finishes last;
        # its line must still print first.
        slow = 'if [ -e bad ] || [ -e one ]; then :; else sleep 1; fi; ' + self.CHECK
        result = self.each(slow, "--jobs", "3")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        heads = [out_line for out_line in result.stdout.splitlines() if not out_line.startswith("     ")]
        self.assertIn("(3 worktrees)", heads[0])
        self.assertRegex(heads[1], r"^ok   [0-9a-f]{8} feat: one ")
        self.assertRegex(heads[2], r"^FAIL [0-9a-f]{8} feat: breaks it")
        self.assertRegex(heads[3], r"^ok   [0-9a-f]{8} fix: unbreak")
        self.assertIn("     boom", result.stdout.splitlines())
        self.assertEqual(self.worktrees(), [str(self.repo)])

    def test_jobs_clamped_by_memory(self):
        meminfo = self.t / "meminfo"
        meminfo.write_text("MemTotal: 99 kB\nMemAvailable: 7340032 kB\n")  # 7 GiB
        env = dict(self.env, PREFLIGHT_EACH_CMD=self.CHECK,
                   PREFLIGHT_EACH_MEMINFO=str(meminfo))
        # No flake/ here, so every commit counts as its own tree: 2 jobs
        # need 2 checks + 2 rests, more than 7 GiB; 1 job fits.
        result = self.run_("--jobs", "2", script=EACH, env=env)
        self.assertIn("--jobs 2 reduced to 1: MemAvailable 7.0 GiB", result.stderr)
        self.assertIn("(worktree ", result.stdout.splitlines()[0])
        meminfo.write_text("MemAvailable: 1024 kB\n")  # never below one job
        result = self.run_("--jobs", "3", script=EACH, env=env)
        self.assertIn("reduced to 1", result.stderr)
        self.assertEqual(result.returncode, 1)  # still ran, still found `bad`
        self.assertEqual(self.run_("--jobs", "0", script=EACH, env=env).returncode, 2)

    def test_jobs_capped_when_meminfo_unreadable_or_malformed(self):
        for text in (None, "MemAvailable: lots kB\n", "MemTotal: 5 kB\n"):
            with self.subTest(text=text):
                meminfo = self.t / "meminfo2"
                meminfo.unlink(missing_ok=True)
                if text is not None:
                    meminfo.write_text(text)
                result = self.run_("--jobs", "3", script=EACH, env=dict(
                    self.env, PREFLIGHT_EACH_CMD=self.CHECK,
                    PREFLIGHT_EACH_MEMINFO=str(meminfo)))
                self.assertIn("--jobs 3 reduced to 1: can't read MemAvailable", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn("(worktree ", result.stdout.splitlines()[0])

    def test_jobs_clamped_by_cgroup_headroom(self):
        root = self.t / "cg"
        (root / "a" / "b").mkdir(parents=True)
        (root / "a" / "memory.max").write_text(f"{8 * 2**30}\n")
        (root / "a" / "memory.current").write_text(f"{1 * 2**30}\n")
        (root / "a" / "b" / "memory.max").write_text("max\n")
        (self.t / "proc-cgroup").write_text("0::/a/b\n")
        env = dict(self.env, PREFLIGHT_EACH_CMD=self.CHECK,
                   PREFLIGHT_EACH_CGROUP_ROOT=str(root),
                   PREFLIGHT_EACH_PROC_CGROUP=str(self.t / "proc-cgroup"))
        result = self.run_("--jobs", "3", script=EACH, env=env)
        self.assertIn("reduced to 1: cgroup memory.max headroom 7.0 GiB", result.stderr)
        (root / "a" / "memory.max").write_text(f"{100 * 2**30}\n")
        result = self.run_("--jobs", "3", script=EACH, env=env)
        self.assertNotIn("reduced", result.stderr)
        self.assertIn("(3 worktrees)", result.stdout.splitlines()[0])

    def test_check_cached_by_flake_tree(self):
        # flake tree A, then a doc-only commit (still A), then B, whose
        # check fails, then a doc-only commit on B: a failure is never
        # cached, so that commit runs the check again.
        git(self.repo, "switch", "-qc", "feat/cache", "origin/experimental")
        (self.repo / "flake").mkdir()
        commit(self.repo, "flake/a.nix", msg="flake: A")
        commit(self.repo, "doc1", msg="doc: one")
        commit(self.repo, "flake/b.nix", msg="flake: B")
        commit(self.repo, "doc2", msg="doc: two")
        ran = self.t / "ran"
        check = (f'sha=$(git rev-parse --short=8 HEAD); '
                 f'if [ -n "$PREFLIGHT_CACHED_CHECK" ]; then '
                 f'  echo "$sha cached $PREFLIGHT_CACHED_CHECK" >> {ran}; '
                 f'else '
                 f'  echo "$sha ran" >> {ran}; '
                 f'  v=ok; [ -e flake/b.nix ] && v=fail; '
                 f'  echo "{{\\"just check\\": \\"$v\\"}}" > "$PREFLIGHT_STATUS_FILE"; '
                 f'fi; echo "preflight passed: 1 steps"')
        for jobs in ("1", "4"):
            with self.subTest(jobs=jobs):
                ran.unlink(missing_ok=True)
                result = self.each(check, "--jobs", jobs)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                shas = git(self.repo, "rev-list", "--reverse",
                           "origin/experimental..HEAD").split()
                short_shas = [sha[:8] for sha in shas]
                self.assertEqual(sorted(ran.read_text().splitlines()), sorted([
                    f"{short_shas[0]} ran", f"{short_shas[1]} cached {short_shas[0]}",
                    f"{short_shas[2]} ran", f"{short_shas[3]} ran"]))
                self.assertEqual(self.worktrees(), [str(self.repo)])


class PreflightBrief(Base):
    """preflight-brief against a fixture repo's own steps file
    (flake/scripts/preflight-steps.toml) and justfile."""

    def setUp(self):
        super().setUp()
        if shutil.which("just") is None:
            self.skipTest("just not on PATH")

    def write_steps(self, steps):
        """Write the fixture's steps file. A step is a command string, or a
        dict with `run` and the optional `serial_last` and `group` keys."""
        steps_file = self.repo / "flake" / "scripts" / "preflight-steps.toml"
        steps_file.parent.mkdir(parents=True, exist_ok=True)
        rows = []
        for step in steps:
            entry = {"run": step} if isinstance(step, str) else step
            pairs = ", ".join(f"{key} = {json.dumps(value)}"
                              for key, value in entry.items())
            rows.append(f"    {{ {pairs} }},\n")
        steps_file.write_text("steps = [\n" + "".join(rows) + "]\n")

    def brief(self, steps, recipes="", env=None):
        self.write_steps(steps)
        (self.repo / ".justfile").write_text(recipes)
        return subprocess.run([str(BRIEF)], cwd=self.repo, text=True,
                              capture_output=True,
                              env=dict(self.env, **(env or {})))

    def test_green_in_recipe_order_with_notes(self):
        result = self.brief(["sleep 0.5; echo REVIEW a; echo REVIEW b",
                        "echo 'NOTE: hello'", "echo fast"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertRegex(lines[0], r"^ok    sleep 0\.5.*\s+\d+s  \(2 REVIEW notes\)$")
        self.assertRegex(lines[1], r"^ok    echo 'NOTE: hello'")
        self.assertEqual(lines[2], "      NOTE: hello")
        self.assertRegex(lines[3], r"^ok    echo fast")
        self.assertRegex(lines[4], r"^preflight passed: 3 steps in \d+s$")

    def test_failure_tail_stops_the_rest_and_skips_lint(self):
        t0 = time.time()
        result = self.brief(["echo ok-one",
                        "sleep 30",
                        "sleep 1; for i in $(seq 1 40); do echo line$i; done; exit 3",
                        {"run": "just lint", "serial_last": True}],
                       recipes="lint:\n    @touch linted\n")
        self.assertLess(time.time() - t0, 15)   # sleep 30 was stopped
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        out = result.stdout.splitlines()
        self.assertRegex(out[0], r"^ok    echo ok-one")
        self.assertRegex(out[1], r"^stop  sleep 30 .*\(stopped: sleep 1; for i in")
        self.assertRegex(out[2], r"^FAIL  sleep 1; for i in")
        self.assertIn("line40", out)
        self.assertIn("line11", out)        # the last 30 lines
        self.assertNotIn("line10", out)
        self.assertRegex(result.stdout, r"skip  just lint .*\(not run: sleep 1; for i in")
        self.assertRegex(out[-1], r"^preflight FAILED: 1 of 4 steps")
        self.assertFalse((self.repo / "linted").exists())

    def test_lint_runs_after_the_others(self):
        result = self.brief(["sleep 0.5; touch first",
                             {"run": "just lint", "serial_last": True}],
                       recipes="lint:\n    @test -e first\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_cached_check(self):
        recipes = "check:\n    @touch checked\n"
        status = self.t / "status.json"
        result = self.brief(["just check", "echo x"], recipes,
                       env={"PREFLIGHT_CACHED_CHECK": "abcd1234",
                            "PREFLIGHT_STATUS_FILE": str(status)})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertRegex(result.stdout, r"ok    just check .*\(cached: same flake tree as abcd1234\)")
        self.assertFalse((self.repo / "checked").exists())
        self.assertEqual(json.loads(status.read_text()),
                         {"just check": "cached", "echo x": "ok"})
        result = self.brief(["just check"], recipes,
                       env={"PREFLIGHT_STATUS_FILE": str(status)})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.repo / "checked").exists())
        self.assertEqual(json.loads(status.read_text()), {"just check": "ok"})

    def test_test_jobs_split_across_concurrent_suites(self):
        result = self.brief(["echo \"NOTE: a-test $TEST_JOBS\"",
                        "echo \"NOTE: b-test $TEST_JOBS\"", "true"],
                       env={"TEST_JOBS": "8"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("      NOTE: a-test 4", result.stdout.splitlines())
        result = self.brief(["echo \"NOTE: test $TEST_JOBS\""]
                            + [f"echo test{number}" for number in range(7)],
                       env={"TEST_JOBS": "8"})
        self.assertIn("      NOTE: test 2", result.stdout.splitlines())   # floor of 2

    def test_step_that_cannot_start_fails_without_hanging(self):
        # PATH holds what preflight-brief itself needs, but no bash.
        bin_ = self.t / "nobash"
        bin_.mkdir()
        for tool in ("just", "git", "python3", "env"):
            (bin_ / tool).symlink_to(shutil.which(tool))
        self.write_steps(["echo hi"])
        result = subprocess.run(["python3", str(BRIEF)], cwd=self.repo, text=True,
                           capture_output=True, timeout=30,
                           env=dict(self.env, PATH=str(bin_)))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertRegex(result.stdout, r"FAIL  echo hi")
        self.assertIn("could not start", result.stdout)

    def test_repeated_signals_stop_every_step_once(self):
        self.write_steps(["sleep 30", "sleep 31"])
        proc = subprocess.Popen([str(BRIEF)], cwd=self.repo, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=self.env)
        time.sleep(1.0)
        for _ in range(3):
            proc.send_signal(signal.SIGTERM)
            proc.send_signal(signal.SIGINT)
        _, err = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 130, err)
        self.assertEqual(err.count("interrupted"), 1)

    # Two steps that fail with exit 7 if they ever overlap: the second
    # `mkdir` fails while the first still holds the directory.
    EXCLUSIVE = "mkdir held || exit 7; sleep 1; rmdir held"

    def test_without_a_limit_overlapping_steps_overlap(self):
        # The control for the limit tests below: with no limit set, the
        # exclusive pair does collide, so a pass there means the limit held.
        result = self.brief([{"run": self.EXCLUSIVE, "group": "nix"},
                             {"run": self.EXCLUSIVE + "; true", "group": "nix"}])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAIL", result.stdout)

    def test_a_group_limit_keeps_the_groups_steps_apart(self):
        result = self.brief([{"run": self.EXCLUSIVE, "group": "nix"},
                             {"run": self.EXCLUSIVE + "; true", "group": "nix"},
                             "sleep 1"],
                            env={"PREFLIGHT_NIX_JOBS": "1"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_group_limit_does_not_hold_back_other_steps(self):
        started = time.time()
        result = self.brief([{"run": "sleep 2", "group": "nix"},
                             {"run": "sleep 2.0", "group": "nix"},
                             "sleep 2.1", "sleep 2.2"],
                            env={"PREFLIGHT_NIX_JOBS": "1"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # The two group steps take 4s one after the other; the others run
        # beside them. Serial would be 8s.
        self.assertLess(time.time() - started, 6.5)

    def test_the_all_steps_limit_applies_to_every_step(self):
        result = self.brief([self.EXCLUSIVE, self.EXCLUSIVE + "; true"],
                            env={"PREFLIGHT_JOBS": "1"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_limit_that_is_not_a_positive_integer_stops_the_run(self):
        for value in ("0", "-1", "two"):
            result = self.brief([{"run": "echo x", "group": "nix"}],
                                env={"PREFLIGHT_NIX_JOBS": value})
            self.assertNotEqual(result.returncode, 0, value)
            self.assertIn("PREFLIGHT_NIX_JOBS", result.stdout + result.stderr)
            self.assertNotIn("ok    echo x", result.stdout, value)

    def test_a_failure_stops_a_step_still_waiting_for_a_slot(self):
        result = self.brief(["touch hold-the-slot; sleep 1; exit 3",
                             "test -e hold-the-slot && touch waited-and-ran"],
                            env={"PREFLIGHT_JOBS": "1"})
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertFalse((self.repo / "waited-and-ran").exists())
        self.assertRegex(result.stdout, r"stop  test -e hold-the-slot")

    def test_a_failure_is_reported_before_its_slot_is_free(self):
        # The test above needs a busy machine to fail on the wrong order.
        # Here a second passes between freeing the slot and what follows, so
        # a waiting step has time to start if nothing stops it.
        spec = importlib.util.spec_from_file_location("preflight_brief", BRIEF)
        brief = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(brief)

        class SlowRelease(threading.Semaphore):
            def release(self, count=1):
                super().release(count)
                time.sleep(1)

        slots = {"": SlowRelease(1)}
        marker = self.repo / "waited-and-ran"
        steps = [brief.Step(index, {"run": command, "serial_last": False,
                                    "group": None}, str(self.repo), slots)
                 for index, command in enumerate(
                     ("sleep 0.5; exit 3", f"touch {marker}"))]
        done = queue.Queue()
        env = dict(self.env, PWD=str(self.repo))
        threads = [threading.Thread(target=step.run, args=(env, done))
                   for step in steps]
        threads[0].start()
        while not slots[""]._value == 0:   # the first step has the slot
            time.sleep(0.01)
        threads[1].start()
        for thread in threads:
            thread.join(timeout=20)
        self.assertFalse(marker.exists())
        # The failed step is reported first, so the run blames that one.
        self.assertEqual([done.get_nowait().index for _ in steps], [0, 1])
        self.assertEqual(brief.stopped, {1})

    def test_steps_do_not_inherit_this_runs_limits(self):
        # A step that starts a preflight of its own (these fixtures do, when
        # the real preflight runs them) must not be bound by this run's
        # limits.
        result = self.brief(['echo "NOTE: [${PREFLIGHT_NIX_JOBS-}${PREFLIGHT_JOBS-}${PREFLIGHT_TAIL-}]"'],
                            env={"PREFLIGHT_NIX_JOBS": "1", "PREFLIGHT_JOBS": "2",
                                 "PREFLIGHT_TAIL": "9"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("      NOTE: []", result.stdout.splitlines())

    def test_tail_length_follows_preflight_tail(self):
        result = self.brief(["for i in $(seq 1 20); do echo line$i; done; exit 3"],
                            env={"PREFLIGHT_TAIL": "5"})
        out = result.stdout.splitlines()
        self.assertIn("line20", out)
        self.assertIn("line16", out)
        self.assertNotIn("line15", out)

    def test_a_malformed_steps_file_names_the_file(self):
        steps_file = self.repo / "flake" / "scripts" / "preflight-steps.toml"
        steps_file.parent.mkdir(parents=True, exist_ok=True)
        steps_file.write_text('steps = [ { run = "echo x", gruop = "nix" } ]\n')
        result = subprocess.run([str(BRIEF)], cwd=self.repo, text=True,
                                capture_output=True, env=self.env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown key", result.stdout + result.stderr)
        self.assertIn("gruop", result.stdout + result.stderr)

    def test_step_member_outliving_its_leader_is_killed(self):
        pidfile = self.t / "member"
        result = self.brief([f"sh -c 'trap \"\" TERM; exec sleep 30' & echo $! > {pidfile}"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIsNone(_proc_start(int(pidfile.read_text())))


if __name__ == "__main__":
    # flake/scripts/parallel_unittest.py: same tests, across processes
    sys.path.insert(0, str(HERE.parents[1] / "flake" / "scripts"))
    import parallel_unittest
    parallel_unittest.main()

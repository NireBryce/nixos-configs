#!/usr/bin/env python3
"""Did preflight pass -- and if not, which step and why -- in one line per
step instead of preflight's few hundred, and in the time of its slowest
step instead of the sum of all of them. Replaces the
`just preflight 2>&1 | grep -E "^OK|FAIL|all checks|..." | tail` agents
kept hand-writing to skim it (skill ship, step 1).

The steps are the ones in flake/scripts/preflight-steps.toml, which is also
what `just preflight` runs (this script is the recipe's body), so a step
added there is picked up with no edit here. Each runs as written
(`bash -c`, from the repository root) with none of just's `{{...}}`
substitutions, so a step uses literal paths (`flake/scripts/x.sh`) or it
dies with `{{: command not found`. Found live, 2026-09-29, on a
`{{scripts}}` step.

Concurrency (2026-10-03; serial before, ~130s, of which ~45s `just check`
and ~40-60s `just guards-test`): every step starts at once, each in its
own process group, except a step marked `serial_last` in the steps file,
which runs alone after the rest have passed. Safe because the concurrent steps write nothing in the repo
tree: measured by running all of them against a marker file (only git's
own index refresh under .git/ moved, which git serializes with
index.lock; a concurrent reader skips the refresh, it does not fail). The
test steps build their fixtures in mkdtemp dirs, never the checkout.
`just lint` is the exception: lint.py rewrites the tracked
flake/scripts/lint-baseline.json when a count drops, and `just check`
hashes the flake/ tree while it evaluates -- so it goes last, alone.
A new step that writes into the tree gets `serial_last = true`.

The suites using flake/scripts/parallel_unittest.py would each start a
process per CPU; run side by side that oversubscribes the machine. So
every step gets TEST_JOBS = max(2, base // n), n being the concurrent
steps whose command names a test (`test` in it), base the inherited
TEST_JOBS (preflight-each sets it under --jobs) or the CPU count.

Limits on how many steps run at once, for a machine with little memory
or where two steps must not overlap (all unset by default, so every step
starts at once):
  PREFLIGHT_JOBS=<n>        at most n steps at a time, whatever they are
  PREFLIGHT_<GROUP>_JOBS=<n>  at most n steps of that `group` in the steps
                            file at a time (PREFLIGHT_NIX_JOBS for `nix`)
A step waiting for a slot has not started, and a failure elsewhere stops it
from ever starting. PREFLIGHT_TAIL=<n> sets how many of a failed step's
last lines are printed (default 30).

Output, one line per step in the recipe's order, printed as soon as every
step before it has finished:
    ok    <step>   <s>s  (<n> REVIEW notes)    -- plus its NOTE lines
    FAIL  <step>   <s>s                        -- then its last 30 lines
    stop  <step>   (stopped: <step> failed)    -- killed, see below
    skip  <step>   (not run: <step> failed)    -- serial_last, never started
Fail-fast like the serial version, which stopped at the first failure: the
first step to fail (in time, not order) stops every step still running.
Every step that did fail is printed with its tail. wiki-lint's REVIEW
notes don't fail it; they're counted on its line so they aren't lost. A
step's warn-only NOTE lines (hooks-path-note.sh) are echoed under it.
A step that can't be started at all is a FAIL with the error as its tail.
Exit 0 only if every step passed. Stopping a step means: TERM its group,
then KILL it, and wait until the group is empty (procgroup.py); steps
carry PR_SET_PDEATHSIG on Linux, so they are TERMed if this process is
SIGKILLed. SIGINT/SIGTERM/SIGHUP stop every step and exit 130.

For preflight-each (not meant to be set by hand):
  PREFLIGHT_CACHED_CHECK=<sha>  report `just check` as passed instead of
      running it -- the flake tree at <sha> is identical and passed it,
      and the flake reads nothing outside flake/ (preflight-each.py's
      header). Only passes are cached.
  PREFLIGHT_STATUS_FILE=<path>  write {step: ok|fail|stop|skip|cached}
      as JSON when done, so the caller can cache `just check`'s verdict.
"""
import json
import os
import queue
import signal
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "flake", "scripts"))
import preflight_steps  # noqa: E402
import procgroup  # noqa: E402

CHECK_STEP = "just check"
STEPS_FILE = os.path.join("flake", "scripts", "preflight-steps.toml")


def limit_from_env(name, environ=None):
    """The positive integer in environment variable `name`, or None when it
    is unset or empty. A value that is not a positive integer stops the run:
    a typo must not silently remove a memory limit."""
    raw = (os.environ if environ is None else environ).get(name, "").strip()
    if not raw:
        return None
    try:
        limit = int(raw)
    except ValueError:
        limit = 0
    if limit < 1:
        sys.exit(f"preflight-brief: {name}={raw!r} is not a positive integer")
    return limit


TAIL = limit_from_env("PREFLIGHT_TAIL") or 30
SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)

procs = {}          # index -> Popen, while running
# Reentrant: the signal handler runs stop_all on the main thread, which may
# already hold it inside stop_all.
procs_lock = threading.RLock()
stopped = set()     # indices that were still running when stop_all fired
stopping = False


def read_steps():
    """The steps file of the repository being checked (the current
    directory, after main() moved to the top level)."""
    return preflight_steps.load(STEPS_FILE)


def make_slots(steps):
    """{name: Semaphore} for the limits set in the environment: "" is the
    all-steps limit (PREFLIGHT_JOBS), any other name a step group's
    (PREFLIGHT_<GROUP>_JOBS)."""
    slots = {}
    limit = limit_from_env("PREFLIGHT_JOBS")
    if limit:
        slots[""] = threading.Semaphore(limit)
    for group in sorted({step["group"] for step in steps if step["group"]}):
        limit = limit_from_env(f"PREFLIGHT_{group.upper()}_JOBS")
        if limit:
            slots[group] = threading.Semaphore(limit)
    return slots


def stop_all():
    """Stop every running step (procgroup.stop); a step not yet started
    never starts."""
    global stopping
    with procs_lock:
        stopping = True
        stopped.update(procs)
        running = list(procs.values())
    procgroup.stop(running)


def on_signal(signum, _frame):
    for signal_number in SIGNALS:
        signal.signal(signal_number, signal.SIG_IGN)
    print("interrupted", file=sys.stderr, flush=True)
    stop_all()
    sys.exit(130)


class Step:
    def __init__(self, index, step, logdir, slots=None):
        self.index, self.cmd = index, step["run"]
        self.serial_last, self.group = step["serial_last"], step["group"]
        # The group's slot first, then the all-steps one: a step waiting for
        # the group holds no all-steps slot, so it cannot starve other steps.
        slots = slots or {}
        self.slots = [slots[name] for name in (self.group, "") if name in slots]
        self.log = os.path.join(logdir, f"{index}.log")
        self.state = None        # ok | fail | stop | skip | cached
        self.secs = 0
        self.rc = None
        self.why = ""

    def wait_for_slots(self):
        """Take this step's slots; False if the run was stopped first. The
        wait is in short timeouts so a stop is noticed."""
        taken = []
        for slot in self.slots:
            while not slot.acquire(timeout=0.2):
                if stopping:
                    for held in taken:
                        held.release()
                    return False
            taken.append(slot)
        self.taken = taken
        return True

    def run(self, env, done):
        """Run in a thread: wait for a slot, start, wait, record, and always
        post to `done`."""
        global stopping
        start = time.time()
        rc = 1
        self.taken = []
        try:
            if not self.wait_for_slots():
                with procs_lock:
                    stopped.add(self.index)
                raise StopIteration
            start = time.time()
            with open(self.log, "wb") as log:
                with procs_lock:
                    if stopping:
                        stopped.add(self.index)
                        proc = None
                    else:
                        try:
                            # bash -u -o pipefail: what the serial version's
                            # `eval` ran under.
                            proc = procgroup.spawn(
                                ["bash", "-u", "-o", "pipefail", "-c", self.cmd],
                                stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, env=env)
                        except OSError as error:
                            log.write(f"could not start: {error}\n".encode())
                            proc = None
                        else:
                            procs[self.index] = proc
                rc = proc.wait() if proc else (-signal.SIGTERM if self.index in stopped else 1)
                if proc:
                    # The step is over: stop anything it left running.
                    procgroup.stop([proc], grace=0.5)
        except StopIteration:
            # Stopped while waiting for a slot: it never started.
            rc = -signal.SIGTERM
        except Exception as error:  # noqa: BLE001 -- reported as this step's failure
            try:
                with open(self.log, "ab") as log:
                    log.write(f"preflight-brief: {error!r}\n".encode())
            except OSError:
                pass
            rc = 1
        finally:
            # Report a failure before freeing the slot, or a step waiting for
            # it could start first (#822). `stopping` and the report go
            # together under the lock: a waiting step takes the lock before
            # it reports that it was stopped, so its report comes second and
            # the run names the step that failed.
            with procs_lock:
                procs.pop(self.index, None)
                self.secs = round(time.time() - start)
                self.rc = rc
                if rc != 0:
                    stopping = True
                done.put(self)
            for held in self.taken:
                held.release()

    def lines(self):
        try:
            with open(self.log, errors="replace") as log_file:
                return log_file.read().splitlines()
        except OSError:
            return []


def report(step, width):
    if step.state == "ok":
        lines = step.lines()
        notes = sum(1 for log_line in lines if log_line.startswith("REVIEW"))
        extra = f"  ({notes} REVIEW notes)" if notes else ""
        print(f"ok    {step.cmd:<{width}} {step.secs:4d}s{extra}")
        for log_line in lines:
            if log_line.startswith("NOTE"):
                print(f"      {log_line}")
    elif step.state == "fail":
        print(f"FAIL  {step.cmd:<{width}} {step.secs:4d}s\n")
        for log_line in step.lines()[-TAIL:]:
            print(log_line)
        print()
    elif step.state == "cached":
        print(f"ok    {step.cmd:<{width}}    -  ({step.why})")
    else:
        print(f"{step.state:<4}  {step.cmd:<{width}}    -  ({step.why})")
    sys.stdout.flush()


def next_done(done):
    """done.get(), in short timeouts: a signal the kernel delivers to a
    worker thread only sets CPython's flag, and the handler runs when the
    main thread next executes bytecode -- never, while it sits in an
    untimed lock wait. Seen as a hang under repeated SIGINT/SIGTERM."""
    while True:
        try:
            return done.get(timeout=0.2)
        except queue.Empty:
            pass


def test_jobs(env, concurrent):
    try:
        base = int(env.get("TEST_JOBS", "")) or 0
    except ValueError:
        base = 0
    base = base or os.cpu_count() or 1
    test_count = sum(1 for step in concurrent if "test" in step.cmd) or 1
    return str(max(2, base // test_count))


def main():
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    if top.returncode != 0:
        sys.exit(2)
    os.chdir(top.stdout.strip())
    step_list = read_steps()
    slots = make_slots(step_list)
    for signal_number in SIGNALS:
        signal.signal(signal_number, on_signal)

    width = 44
    cached = os.environ.get("PREFLIGHT_CACHED_CHECK", "")
    # What a step inherits: not the settings of this run. A step that starts
    # a preflight of its own (the fixture tests do) must not be bound by
    # this run's limits, cached check or status file.
    env = {name: value for name, value in os.environ.items()
           if name not in ("PREFLIGHT_CACHED_CHECK", "PREFLIGHT_STATUS_FILE",
                           "PREFLIGHT_JOBS", "PREFLIGHT_TAIL")
           and not (name.startswith("PREFLIGHT_") and name.endswith("_JOBS"))}
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="preflight-brief.") as logdir:
        steps = [Step(index, step, logdir, slots)
                 for index, step in enumerate(step_list)]
        concurrent = [one_step for one_step in steps if not one_step.serial_last]
        serial = [one_step for one_step in steps if one_step.serial_last]
        env["TEST_JOBS"] = test_jobs(env, concurrent)
        done = queue.Queue()
        first_fail = None
        pending = 0

        def finish(step):
            nonlocal first_fail
            if step.rc == 0:
                step.state = "ok"
            elif step.index in stopped and first_fail is not None:
                step.state = "stop"
                step.why = f"stopped: {first_fail.cmd} failed"
            else:
                step.state = "fail"
                if first_fail is None:
                    first_fail = step

        for one_step in concurrent:
            if one_step.cmd == CHECK_STEP and cached:
                one_step.state, one_step.why = "cached", f"cached: same flake tree as {cached}"
                continue
            threading.Thread(target=one_step.run, args=(env, done), daemon=True).start()
            pending += 1

        printed = 0

        def flush_ready(upto):
            nonlocal printed
            while printed < upto and steps[printed].state is not None:
                report(steps[printed], width)
                printed += 1

        while pending:
            one_step = next_done(done)
            pending -= 1
            had_fail = first_fail is not None
            finish(one_step)
            if first_fail is not None and not had_fail:
                stop_all()
            flush_ready(len(steps))

        for one_step in serial:
            if first_fail is not None:
                one_step.state, one_step.why = "skip", f"not run: {first_fail.cmd} failed"
                continue
            flush_ready(one_step.index)
            threading.Thread(target=one_step.run, args=(env, done), daemon=True).start()
            finish(next_done(done))
        flush_ready(len(steps))

        status = os.environ.get("PREFLIGHT_STATUS_FILE")
        if status:
            with open(status, "w") as status_file:
                json.dump({one_step.cmd: one_step.state for one_step in steps}, status_file)

    wall = round(time.time() - started)
    if first_fail is None:
        print(f"preflight passed: {len(steps)} steps in {wall}s")
        sys.exit(0)
    failed = sum(1 for one_step in steps if one_step.state == "fail")
    print(f"preflight FAILED: {failed} of {len(steps)} steps ({wall}s)")
    sys.exit(1)


if __name__ == "__main__":
    main()

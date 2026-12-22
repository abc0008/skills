#!/usr/bin/env python3
"""Tests for gate.py, hooks.py and finance_checks.py. Run: python3 scripts/test_gates.py"""
import csv
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
FIN = os.path.join(HERE, "finance_checks.py")
ENV = {k: v for k, v in os.environ.items() if k not in ("GATES_ROOT", "CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID")}
ENV["PYTHONDONTWRITEBYTECODE"] = "1"


class Project(unittest.TestCase):
    """The work: src/out.txt must say 'good', and its first line is a score where lower is better."""
    target = 10

    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.write("src/out.txt", "100\nnothing\n")
        self.write("tests/check.sh", "grep -q good src/out.txt || { echo 'not good yet'; exit 1; }\n")
        self.write("tpl.json", json.dumps(self.contract()))
        subprocess.run([sys.executable, os.path.join(HERE, "gate.py"), "init", "tpl.json"], cwd=self.d,
                       env=dict(ENV, CLAUDE_CODE_SESSION_ID="s1"), check=True, capture_output=True)

    def contract(self):
        return {"goal": "g", "reader": "r", "no_open_questions": "a test", "artifacts": ["src/**"], "frozen": ["tests/**"],
                "loops": 9, "patience": 2, "gates": [
                    {"id": "C1", "kind": "check", "claim": "says good", "run": "sh tests/check.sh", "known_bad": "baseline",
                     "expect": "not good", "blind_spot": "tone", "covered_by": "R1"},
                    {"id": "S1", "kind": "score", "claim": "is small", "run": "head -1 src/out.txt", "better": "lower",
                     "target": self.target, "min_gain": 2, "blind_spot": "x", "covered_by": "R1"},
                    {"id": "R1", "kind": "review", "claim": "reads well"},
                    {"id": "H1", "kind": "human", "claim": "ok", "authorizes": "publish the page"}]}

    def write(self, name, text):
        path = os.path.join(self.d, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, name):
        with open(os.path.join(self.d, name)) as f:
            return f.read()

    def edit(self, change):
        c = json.loads(self.read(".gates/contract.json"))
        change(c)
        self.write(".gates/contract.json", json.dumps(c))

    def g(self, *args, code=None):
        p = subprocess.run([sys.executable, ".gates/bin/gate.py", *args], cwd=self.d, capture_output=True, text=True, env=ENV)
        out = p.stdout + p.stderr
        if code is not None:
            self.assertEqual(p.returncode, code, out)
        return out

    def ready(self):
        self.g("lock", "--reason", "first", code=0)
        self.g("prove", code=0)

    def loop(self, text, approach="plan a", code=0, *more):
        self.write("src/out.txt", text)
        return self.g("run", "--by", "opus", "--approach", approach, "--tried", "t", *more, code=code)

    def version(self):
        return self.g("brief").split("THE WORK (version ")[1].split(")")[0]

    def verdict(self, who="gated-reviewer", result="PASS", defects=(), version=None, evidence="read all of out.txt and compared it"):
        self.write("v.json", json.dumps({"reviewer": who, "version": version or self.version(),
                   "gates": [{"id": "R1", "result": result, "evidence": evidence}], "defects": list(defects)}))
        return self.g("verdict", "v.json")

    def hook(self, name, session="s1", **data):
        p = subprocess.run([sys.executable, ".gates/bin/hooks.py", name], cwd=self.d, capture_output=True, text=True,
                           env=dict(ENV, CLAUDE_PROJECT_DIR=self.d), input=json.dumps({"session_id": session, "cwd": self.d, **data}))
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout and (json.loads(p.stdout) if p.stdout.startswith("{") else p.stdout)


class Rules(Project):
    def test_whole_way_through(self):
        self.ready()
        self.assertIn("CLIMB", self.loop("50\ngood\n"))
        self.assertIn("NEEDS-REVIEW", self.loop("9\ngood\n"))
        self.assertIn("NEEDS-APPROVAL", self.verdict())
        self.assertIn("COMPLETE", self.g("approve", "--gate", "H1", "--by", "Alex", "--words", "yes publish"))
        self.assertIn("The climb", self.g("status", code=0))
        self.assertIn("Loop 2: plan a", self.read(".gates/log.md"))

    def test_contract_wants_decisions_blind_spots_and_review(self):
        for change in (lambda c: c.pop("no_open_questions"), lambda c: c["gates"][0].pop("known_bad"),
                       lambda c: c["gates"][0].pop("expect"), lambda c: c["gates"][0].pop("blind_spot"),
                       lambda c: c["gates"][1].pop("target"), lambda c: c["gates"].pop(2),
                       lambda c: c.update(frozen=["nope/**"]), lambda c: c.update(goal="<GOAL>")):
            before = self.read(".gates/contract.json")
            self.edit(change)
            self.g("lock", "--reason", "x", code=2)
            self.write(".gates/contract.json", before)
        self.edit(lambda c: c.update(decisions=[{"question": "q?", "choice": "a", "by": "assumed"}]))
        self.g("lock", "--reason", "x", code=0)
        self.assertIn("not confirmed by a person", self.g("status"))

    def test_check_that_already_passes_is_not_proven(self):
        self.write("src/out.txt", "100\ngood\n")
        self.g("lock", "--reason", "x", code=0)
        self.assertIn("passed a case it should reject", self.g("prove", code=1))
        self.assertIn("Not proven", self.loop("5\ngood\n", code=2))

    def test_failing_for_the_wrong_reason_is_not_proven(self):
        self.edit(lambda c: c["gates"][0].update(expect="some other message"))
        self.g("lock", "--reason", "x", code=0)
        self.assertIn("without the expected text", self.g("prove", code=1))

    def test_score_that_already_meets_target_is_not_proven(self):
        self.edit(lambda c: c["gates"][1].update(target=500))
        self.g("lock", "--reason", "x", code=0)
        self.assertIn("already meets the target", self.g("prove", code=1))

    def test_break_is_applied_then_undone(self):
        self.write("src/out.txt", "100\ngood\n")
        self.edit(lambda c: c["gates"][0].update(known_bad={"break": {"file": "src/out.txt", "find": "good", "replace": "bad"}}))
        self.ready()
        self.assertEqual(self.read("src/out.txt"), "100\ngood\n")

    def test_break_still_proves_after_the_line_is_gone(self):
        self.write("src/out.txt", "100\ngood\n")
        self.edit(lambda c: c["gates"][0].update(known_bad={"break": {"file": "src/out.txt", "find": "100\ngood", "replace": "bad"}}))
        self.ready()
        self.loop("50\nvery good\n")
        self.write("tests/more.sh", "true")
        self.g("unlock", "--reason", "x")
        self.g("lock", "--reason", "x")
        self.g("prove", code=0)
        self.assertEqual(self.read("src/out.txt"), "50\nvery good\n")

    def test_known_bad_command(self):
        self.edit(lambda c: c["gates"][0].update(known_bad="echo not good; exit 1"))
        self.ready()

    def test_files_come_back_after_a_crash_mid_proof(self):
        self.ready()
        sha = json.loads(self.read(glob.glob(os.path.join(self.d, ".gates/objects/*.json"))[0]))["src/out.txt"]
        self.write("src/out.txt", "half broken")
        self.write(".gates/swap.json", json.dumps({"pid": 2 ** 22 + 7, "keep": {"src/out.txt": sha}}))
        self.assertIn("back as they were", self.g("status"))
        self.assertEqual(self.read("src/out.txt"), "100\nnothing\n")

    def test_proof_against_baseline_still_works_after_building(self):
        self.ready()
        self.loop("50\ngood\n")
        self.g("unlock", "--reason", "add a gate", code=0)
        self.edit(lambda c: c["gates"].insert(0, {"id": "C9", "kind": "check", "claim": "c", "run": "sh tests/check.sh",
                  "known_bad": "baseline", "expect": "not good", "blind_spot": "b", "covered_by": "R1"}))
        self.g("lock", "--reason", "reviewer found a hole", code=0)
        out = self.g("prove", code=0)
        self.assertIn("C1  already proven", out)
        self.assertIn("C9  caught", out)
        self.assertEqual(self.read("src/out.txt"), "50\ngood\n")
        self.assertIn("reviewer found a hole", self.g("status"))

    def test_changing_a_frozen_file_stops_the_loop(self):
        self.ready()
        self.write("tests/check.sh", "exit 0\n")
        self.assertIn("changed while locked", self.loop("5\nx\n", code=2))
        self.assertIn("RULES-CHANGED", self.g("status", code=1))

    def test_broken_check_uses_no_loop(self):
        self.edit(lambda c: c["gates"].append({"id": "C2", "kind": "check", "claim": "c", "run": "exit 7", "known_bad": "exit 1",
                                               "blind_spot": "b", "covered_by": "R1"}))
        self.ready()
        out = self.loop("5\ngood\n")
        self.assertIn("CHECK-BROKEN", out)
        self.assertIn("0 of 9 loops", out)

    def test_flaky_check_is_not_a_pass(self):
        self.edit(lambda c: c["gates"][0].update(run="test -e flag || { echo not good; exit 1; }"))
        self.ready()
        self.loop("5\ngood\n")
        self.write("flag", "")
        self.assertIn("CHECK-BROKEN", self.loop("5\ngood\n"))

    def test_check_that_edits_the_work_is_refused(self):
        self.edit(lambda c: c["gates"][0].update(run="echo x >> src/out.txt", known_bad="echo not good; exit 1"))
        self.ready()
        self.assertIn("must only read", self.loop("5\ngood\n", code=2))


class Climbing(Project):
    def test_noise_is_not_progress_and_best_can_be_restored(self):
        self.ready()
        self.loop("50\ngood\n")
        self.assertIn("SAME", self.loop("49\ngood\n"))
        self.assertIn("WORSE", self.loop("80\ngood\n", "plan b"))
        self.write("src/extra.txt", "left over")
        self.g("restore", "best", code=0)
        self.assertEqual(self.read("src/out.txt"), "50\ngood\n")
        self.assertFalse(os.path.exists(os.path.join(self.d, "src/extra.txt")))
        self.g("restore", "3", code=0)
        self.assertEqual(self.read("src/out.txt"), "80\ngood\n")

    def test_noise_shrinks_with_the_score(self):
        self.edit(lambda c: c["gates"][1].update(min_gain=0, target=None,
                  run="n=$(cat n 2>/dev/null || echo 0); echo $((n + 1)) > n; [ $n -lt 3 ] && echo $((1000 + n * 100)) || head -1 src/out.txt"))
        self.ready()  # the baseline reads 1000, 1100, 1200: noise 200
        self.loop("10\ngood\n")
        self.assertIn("BETTER", self.loop("6\ngood\n"))
        self.assertIn("SAME", self.loop("5.8\ngood\n"))

    def test_measuring_again_pools_instead_of_replacing(self):
        self.edit(lambda c: c["gates"][1].update(target=None, min_gain=0, run="cat score"))
        self.write("score", "100")
        self.ready()
        for value, text in (("10", "a"), ("20", "a"), ("30", "a"), ("12", "b")):
            self.write("score", value)
            out = self.loop(f"x\ngood {text}\n")
        self.assertIn("BETTER", out)  # 12 against a median of 20, not against the last reading

    def test_a_lucky_close_win_is_measured_again(self):
        # The reading is 100 for everyone, except that the first look at version two gets a lucky 80.
        self.edit(lambda c: c["gates"][1].update(target=None, min_gain=0,
                  run="if grep -q two src/out.txt && [ ! -e seen ]; then touch seen; echo 80; else n=$(cat n 2>/dev/null || echo 0); "
                      "echo $((n + 1)) > n; echo $((100 + n % 2)); fi"))
        self.ready()
        self.loop("0\ngood one\n")
        out = self.loop("0\ngood two\n")
        self.assertIn("Close call", out)
        self.assertIn("SAME", out)
        self.assertEqual(self.read("src/out.txt"), "0\ngood two\n")

    def test_wobble_within_a_run_is_not_progress(self):
        self.edit(lambda c: c["gates"][1].update(target=None, min_gain=0, repeat=3,
                  run="n=$(cat n 2>/dev/null || echo 0); echo $(((n + 1) % 3)) > n; echo $(($(head -1 src/out.txt) + n * 4))"))
        self.write("src/out.txt", "1000\nnothing\n")
        self.ready()
        self.loop("50\ngood\n")
        self.assertIn("SAME", self.loop("45\ngood\n"))
        self.assertIn("BETTER", self.loop("30\ngood\n"))

    def test_losing_a_gate_to_gain_a_score_is_not_better(self):
        self.ready()
        self.loop("50\ngood\n")
        self.assertIn("MIXED", self.loop("20\nnope\n"))
        self.assertIn("best is loop 1", self.g("status") + self.g("run", "--by", "o", "--approach", "x", "--tried", "t"))

    def test_levelled_off_approach_must_change_and_be_written_down(self):
        self.ready()
        self.loop("50\ngood\n")
        self.loop("51\ngood\n")
        self.assertIn("CHANGE-APPROACH", self.loop("52\ngood\n"))
        self.assertIn("different approach", self.loop("53\ngood\n", code=2))
        self.assertIn("gate.py learn", self.loop("53\ngood\n", "plan b", 2))
        self.g("learn", "plan a tops out near 50", code=0)
        self.assertIn("plan a tops out near 50 (loop 3)", self.read(".gates/learnings.md"))
        self.loop("53\ngood\n", "plan b")
        self.assertIn("REPLAN", self.loop("54\ngood\n", "plan b"))
        self.g("learn", "plan b too")
        self.assertIn("REPLAN first", self.loop("55\ngood\n", "plan c", 2))
        self.g("replan", "--notes", "index it", code=0)
        self.assertIn("BETTER", self.loop("30\ngood\n", "plan c"))

    def test_budget_stops_and_only_extend_adds(self):
        self.edit(lambda c: c.update(loops=2))
        self.ready()
        self.loop("50\ngood\n")
        self.assertIn("STOPPED", self.loop("40\ngood\n"))
        self.loop("5\ngood\n", code=3)
        self.g("extend", "--loops", "1", "--by", "Alex", "--words", "one more", code=0)
        self.assertIn("NEEDS-REVIEW", self.loop("5\ngood\n"))

    def test_relocking_does_not_refill_the_budget(self):
        self.edit(lambda c: c.update(loops=1))
        self.ready()
        self.loop("50\ngood\n")
        self.g("unlock", "--reason", "y")
        self.write("tests/more.sh", "true")
        self.g("lock", "--reason", "y")
        self.g("prove")
        self.loop("5\ngood\n", code=3)

    def test_diff_shows_the_change(self):
        self.ready()
        self.loop("5\ngood\n")
        self.assertIn("+good", self.g("diff", code=0))

    def test_ignored_files_stay_out_of_the_version(self):
        subprocess.run(["git", "init", "-q"], cwd=self.d)
        self.write(".gitignore", "*.log\n")
        self.ready()
        self.loop("50\ngood\n")
        self.write("src/debug.log", "noise")
        self.assertIn("1 of 9", self.g("run", "--by", "o", "--approach", "a", "--tried", "t"))

    def test_final_check_waits(self):
        self.edit(lambda c: c["gates"].append({"id": "C2", "kind": "check", "when": "final", "claim": "suite", "run": "true",
                                               "known_bad": "false", "blind_spot": "x", "covered_by": "R1"}))
        self.ready()
        self.assertIn("C2  SKIPPED", self.loop("50\ngood\n"))
        self.assertIn("C2  PASS", self.loop("5\ngood\n"))


class OpenEnded(Project):
    target = None

    def test_climbs_until_two_approaches_level_off(self):
        self.ready()
        self.assertIn("keep improving S1", self.loop("50\ngood\n"))
        self.loop("51\ngood\n")
        self.assertIn("CHANGE-APPROACH", self.loop("52\ngood\n"))
        self.g("learn", "tops out")
        self.assertIn("restore best", self.loop("53\ngood\n", "plan b"))
        self.g("restore", "best")
        out = self.g("run", "--by", "o", "--approach", "plan a", "--tried", "best again", "--final", code=0)
        self.assertIn("NEEDS-REVIEW", out)

    def test_must_try_something_else_after_the_best(self):
        self.ready()
        self.loop("50\ngood\n", "plan a")
        self.loop("40\ngood\n", "plan b")
        self.loop("41\ngood\n", "plan b")
        self.assertIn("different idea", self.loop("42\ngood\n", "plan b"))

    def test_no_gain_over_baseline_is_not_success(self):
        self.edit(lambda c: c["gates"].pop(0))
        self.edit(lambda c: c.update(loops=3))
        self.ready()
        self.loop("99\nx\n")
        self.loop("100\ny\n")
        self.assertIn("has not beaten the baseline", self.loop("101\nz\n", "plan b"))


class Reviewing(Project):
    def setUp(self):
        super().setUp()
        self.ready()
        self.loop("5\ngood\n")

    def test_builder_cannot_review(self):
        self.assertIn("Builders do not review", self.verdict(who="Opus"))

    def test_change_after_go_voids_it(self):
        old = self.version()
        self.verdict()
        self.write("src/out.txt", "5\ngood and more\n")
        self.assertIn("NEEDS-RUN", self.g("status", code=1))
        self.assertIn("current one is", self.verdict(version=old))

    def test_minor_points_do_not_send_work_back(self):
        minor = [{"severity": "minor", "what": "comma"}]
        self.assertIn("not recorded", self.verdict(result="FAIL", defects=minor))
        self.assertIn("NEEDS-APPROVAL", self.verdict(defects=minor))

    def test_second_opinion_cannot_erase_a_no_go(self):
        self.assertIn("NO-GO", self.verdict(result="FAIL", defects=[{"severity": "major", "what": "wrong"}]))
        self.assertIn("CLIMB", self.verdict(who="kinder"))

    def test_unchecked_brief_or_thin_evidence_is_not_a_go(self):
        self.assertIn("INCOMPLETE", self.verdict(result="UNCHECKED"))
        self.assertIn("no evidence", self.verdict(evidence="fine"))
        self.write("v.md", self.g("brief"))
        self.assertIn("not recorded", self.g("verdict", "v.md", code=2))

    def test_no_approval_before_review(self):
        self.g("approve", "--gate", "H1", "--by", "Alex", "--words", "ok", code=1)

    def test_look_needs_fresh_evidence_and_words(self):
        self.g("unlock", "--reason", "add a look")
        self.edit(lambda c: c["gates"].append({"id": "L1", "kind": "look", "claim": "looks right"}))
        self.g("lock", "--reason", "add a look")
        self.g("prove")
        self.write("shot.txt", "old")
        time.sleep(0.05)
        self.assertIn("NEEDS-LOOK", self.loop("6\ngood\n"))
        look = ("look", "--gate", "L1", "--evidence", "shot.txt", "--result", "PASS", "--saw")
        self.assertIn("older than", self.g(*look, "the page shows six rows and a total", code=2))
        time.sleep(0.05)
        self.write("shot.txt", "new")
        self.assertIn("actually saw", self.g(*look, "fine", code=2))
        self.assertIn("NEEDS-REVIEW", self.g(*look, "the page shows six rows and a total", code=0))


class Hooks(Project):
    def test_stop_holds_until_the_gates_are_met(self):
        self.assertFalse(self.hook("stop"), "free to end the turn while questions are open")
        self.ready()
        self.assertEqual(self.hook("stop")["decision"], "block")
        self.loop("50\ngood\n")
        self.assertIn("work on S1", self.hook("stop")["reason"])
        self.assertFalse(self.hook("stop", session="someone else"))
        self.assertFalse(self.hook("stop", background_tasks=[{"id": "1", "status": "running"}]))
        self.g("pause", "--reason", "asked to stop")
        self.assertFalse(self.hook("stop"))
        self.g("resume")
        self.loop("5\ngood\n")
        self.assertIn("NEEDS-REVIEW", self.hook("stop")["reason"])
        self.verdict()
        self.assertFalse(self.hook("stop"), "a person has to decide now")

    def test_stop_lets_go_when_nothing_moves(self):
        self.ready()
        for _ in range(3):
            self.assertEqual(self.hook("stop")["decision"], "block")
        self.assertIn("let go", self.hook("stop")["systemMessage"])
        self.assertEqual(self.hook("stop")["decision"], "block")

    def test_edits_to_rules_and_record_are_refused(self):
        def denied(name):
            r = self.hook("pre-tool", tool_name="Edit", tool_input={"file_path": os.path.join(self.d, name)})
            return bool(r) and r["hookSpecificOutput"]["permissionDecision"] == "deny"
        self.assertFalse(denied("tests/check.sh"))
        self.assertFalse(denied(".gates/contract.json"))
        self.assertTrue(denied(".gates/ledger.jsonl"))
        self.ready()
        for name in ("tests/check.sh", "tests/new/other.sh", ".gates/contract.json", ".gates/bin/gate.py", ".gates/log.md"):
            self.assertTrue(denied(name), name)
        for name in ("src/out.txt", ".gates/learnings.md", "../elsewhere.txt", "testing.md"):
            self.assertFalse(denied(name), name)
        self.g("unlock", "--reason", "rule was wrong")
        self.assertFalse(denied("tests/check.sh"))

    def test_context_survives_compaction_and_new_sessions(self):
        self.ready()
        self.loop("50\ngood\n", "index first")
        self.g("learn", "sorting is not the slow part")
        text = self.hook("session-start", source="compact")["hookSpecificOutput"]["additionalContext"]
        for part in ("Goal: g", "index first", "sorting is not the slow part"):
            self.assertIn(part, text)
        self.assertIn("not driving", self.hook("session-start", session="s2")["hookSpecificOutput"]["additionalContext"])
        self.assertIn("Keep in the summary", self.hook("pre-compact", trigger="auto"))

    def test_setup_keeps_other_settings_and_can_be_undone(self):
        mine = {"permissions": {"deny": ["Read(.env)"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine.sh"}]}]}}
        self.write(".claude/settings.local.json", json.dumps(mine))
        self.write(".claude/agents/other.md", "x")
        setup = [sys.executable, os.path.join(HERE, "gate.py"), "setup"]
        for _ in range(2):
            subprocess.run(setup, cwd=self.d, env=ENV, check=True, capture_output=True)
        s = json.loads(self.read(".claude/settings.local.json"))
        self.assertEqual(len(s["hooks"]["Stop"]), 2)
        self.assertEqual(s["permissions"]["deny"], mine["permissions"]["deny"])
        self.assertEqual(len(glob.glob(os.path.join(self.d, ".claude/workflows/gated-*.js"))), 4)
        cmd = s["hooks"]["Stop"][1]["hooks"][0]["command"]
        self.ready()
        run = lambda d: subprocess.run(["sh", "-c", cmd], cwd=self.d, input='{"session_id": "s1"}', text=True, capture_output=True,
                                       env=dict(ENV, CLAUDE_PROJECT_DIR=d))
        self.assertIn('"block"', run(self.d).stdout)
        self.assertEqual(run(self.d + "/nowhere").returncode, 0)
        subprocess.run(setup + ["--remove"], cwd=self.d, env=ENV, check=True, capture_output=True)
        self.assertEqual(json.loads(self.read(".claude/settings.local.json")), mine)
        self.assertEqual(os.listdir(os.path.join(self.d, ".claude/agents")), ["other.md"])

    def settings(self):
        return json.loads(self.read(".claude/settings.local.json"))

    def setup_cmd(self, *more):
        subprocess.run([sys.executable, os.path.join(HERE, "gate.py"), "setup", *more], cwd=self.d, env=ENV, check=True, capture_output=True)

    def test_access_is_one_batch_given_once_and_taken_back(self):
        mine = {"permissions": {"allow": ["Bash(git add *)", "Bash(mine *)"], "ask": ["Bash(git push *)"]}}
        self.write(".claude/settings.local.json", json.dumps(mine))
        self.write("package.json", "{}")
        self.edit(lambda c: c.update(access={"tools": ["mcp__playwright__*"], "allow": ["Bash(vercel *)"], "directories": ["../shared"]}))
        self.g("lock", "--reason", "x")
        self.assertIn("gate.py access", self.g("prove"))
        out = self.g("access", code=0)
        for part in ("npm", "mcp__playwright__*", "git push *", "git reset --hard"):
            self.assertIn(part, out)
        self.assertEqual(self.settings(), mine, "listing changes nothing")
        self.assertIn("setup", self.g("access", "--grant", code=2))
        self.setup_cmd()
        self.assertIn("Bash(*gate.py access --grant*)", self.settings()["permissions"]["ask"])
        self.g("access", "--grant", code=0)
        self.g("access", "--grant", code=0)
        p = self.settings()["permissions"]
        self.assertEqual(len(p["allow"]), len(set(p["allow"])))
        self.assertNotIn("Bash(bash *)", p["allow"], "a shell would carry a push past the ask list")
        for rule in ("Bash(sh tests/check.sh)", "Bash(npm *)", "Edit(*)", "WebSearch", "mcp__playwright__*", "Bash(vercel *)"):
            self.assertIn(rule, p["allow"])
        self.assertNotIn("Bash(vercel *)", p["ask"], "the contract allowed it")
        self.assertNotIn("Bash", p["allow"], "only level 'all' opens every command")
        self.assertIn("Edit(/.claude/settings*.json)", p["deny"])
        self.setup_cmd("--remove")
        self.assertEqual(self.settings(), mine)

    def test_settings_go_to_the_repository_root_and_stay_out_of_git(self):
        top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, top, True)
        subprocess.run(["git", "init", "-q", top], check=True)
        app = shutil.copytree(self.d, os.path.join(top, "app"))
        for _ in range(2):
            subprocess.run([sys.executable, os.path.join(HERE, "gate.py"), "setup"], cwd=app, env=ENV, check=True, capture_output=True)
        self.assertTrue(os.path.exists(os.path.join(top, ".claude/settings.local.json")))
        status = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=top, capture_output=True, text=True).stdout
        self.assertNotIn("settings.local.json", status)
        self.assertIn("app/.claude/agents/gated-builder.md", status)

    def test_access_level_all(self):
        self.edit(lambda c: c.update(access={"level": "all"}))
        self.setup_cmd()
        self.ready()
        self.g("access", "--grant", code=0)
        p = self.settings()["permissions"]
        self.assertIn("Bash", p["allow"])
        self.assertIn("Bash(git push *)", p["ask"])

    def test_access_ends_with_the_goal(self):
        self.setup_cmd()
        self.ready()
        self.g("access", "--grant")
        self.loop("5\ngood\n")
        self.verdict()
        self.assertIn("taken back", self.g("approve", "--gate", "H1", "--by", "Alex", "--words", "yes"))
        self.assertEqual(self.settings()["permissions"], {"ask": ["Bash(*gate.py access --grant*)"]})

    def test_questions_are_free_early_and_turned_back_once_later(self):
        ask = lambda **k: self.hook("pre-tool", tool_name="AskUserQuestion", tool_input={"questions": []}, **k)
        self.assertFalse(ask())
        self.ready()
        self.assertFalse(ask(), "still free before the first loop")
        self.loop("50\ngood\n")
        self.assertFalse(ask(session="other"))
        self.assertIn("Decide this yourself", ask()["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertFalse(ask(), "asking again goes through")
        self.g("decide", "Keep blank lines?", "--choice", "yes", "--why", "the old output has them", code=0)
        self.assertTrue(ask(), "a new question is turned back again")
        self.assertIn("Decided while building", self.g("status"))
        self.assertIn("made while building", self.g("brief"))
        self.loop("5\ngood\n")
        self.verdict()
        self.assertFalse(ask(), "approval is the person's to give")

    def test_new_goal_archives_the_old_one_and_keeps_learnings(self):
        self.ready()
        self.loop("50\ngood\n")
        self.g("learn", "keep me")
        init = [sys.executable, os.path.join(HERE, "gate.py"), "init", "tpl.json"]
        self.assertEqual(subprocess.run(init, cwd=self.d, env=ENV, capture_output=True).returncode, 2)
        out = subprocess.run(init + ["--archive"], cwd=self.d, env=ENV, capture_output=True, text=True)
        self.assertIn("keep me", out.stdout)
        self.assertIn("NOT-LOCKED", self.g("status"))
        self.assertTrue(os.path.exists(os.path.join(self.d, ".gates/archive/01/log.md")))


class Finance(unittest.TestCase):
    def fin(self, *args):
        p = subprocess.run([sys.executable, FIN, *args], capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def test_samples(self):
        for s in ("tieout", "variance"):
            f = lambda n: os.path.join(SKILL, "assets", "sample-" + s, n)
            for only in ("control", "coverage", "sums", "trace", "residual", "text"):
                self.assertEqual(self.fin("check", f("config.json"), f("good.csv"), "--only", only)[0], 0, (s, only))
                bad = ("bad_control.json", "good.csv") if only == "control" else ("config.json", f"bad_{only}.csv")
                self.assertEqual(self.fin("check", *map(f, bad), "--only", only)[0], 1, (s, only))
            self.assertEqual(self.fin("score", f("config.json"), f("good.csv"), f("answers.csv"))[0], 0)

    def edited(self, change):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        shutil.copytree(os.path.join(SKILL, "assets", "sample-tieout"), d, dirs_exist_ok=True)
        with open(os.path.join(d, "good.csv"), newline="") as f:
            data = list(csv.DictReader(f))
        change(data)
        with open(os.path.join(d, "r.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, data[0].keys())
            w.writeheader()
            w.writerows(data)
        return os.path.join(d, "config.json"), os.path.join(d, "r.csv")

    def test_reused_evidence_and_false_alarm(self):
        c, f = self.edited(lambda r: r.append(dict(r[0])))
        self.assertIn("double counted", self.fin("check", c, f, "--only", "trace")[1])
        c, f = self.edited(lambda r: r.append(dict(r[0], account="1450 Accrued interest", amount="0")))
        self.assertIn("false alarm", self.fin("check", c, f, "--only", "coverage")[1])

    def test_text_rounding(self):  # the first break is 48,250.00
        for text, code in (("$48.3K", 0), ("$48K", 0), ("($48,250)", 0), ("$0.05M", 0), ("$48.9K", 1),
                           ("100% timing", 0), ("90% timing", 1), ("posted 31 Oct, 2 items", 0)):
            c, f = self.edited(lambda r: r[0].update(text=text))
            self.assertEqual(self.fin("check", c, f, "--only", "text")[0], code, text)

    def test_missing_file_is_broken_not_failed(self):
        c, _ = self.edited(lambda r: None)
        self.assertEqual(self.fin("check", c, "nope.csv", "--only", "sums")[0], 3)

    def test_templates(self):
        for s in ("tieout", "variance", None):
            d = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, d)
            run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, "gate.py"), *a], cwd=d, capture_output=True, text=True, env=ENV)
            self.assertEqual(run("init", os.path.join(SKILL, "assets", f"contract-{s}.json" if s else "contract.json")).returncode, 0)
            self.assertIn("placeholders", run("lock", "--reason", "x").stderr)
            if not s:
                continue
            p = os.path.join(d, ".gates", "contract.json")
            with open(p) as f:
                text = f.read()
            with open(p, "w") as f:
                f.write(text.replace("<", "").replace(">", ""))
            self.assertIn("match no files", run("lock", "--reason", "x").stderr)
            os.makedirs(os.path.join(d, s, "sources"))
            for n in ("config.json", os.path.join("sources", "x.csv")):
                with open(os.path.join(d, s, n), "w") as f:
                    f.write("{}")
            self.assertEqual(run("lock", "--reason", "x").returncode, 0)
            out = run("prove")
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()

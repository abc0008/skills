#!/usr/bin/env python3
"""Shows that each gate refuses what it should. Run: python3 .jonbot/kit/scripts/test_jonbot.py

Works in throwaway projects in the temporary folder, never in yours."""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "examples")]
sys.dont_write_bytecode = True
import calc  # noqa: E402
import make_example as ex  # noqa: E402

REQS = [{"id": "R1", "quote": "a load of 12 kN", "limit": {"value": "12", "unit": "kN"}},
        {"id": "R2", "quote": "diameter 12.0 ± 0.1 mm", "limit": {"value": "12.0", "plus": "0.1", "minus": "0.1", "unit": "mm"}},
        {"id": "R3", "quote": "stress must not exceed 107 MPa", "limit": {"max": "107", "unit": "MPa"}},
        {"id": "R4", "quote": "-20 to 60 °C", "limit": {"min": "-20", "max": "60", "unit": "degC"}}]
DOC = {"inputs": [{"id": "P", "value": "12", "unit": "kN", "requirement": "R1"}, {"id": "d", "value": "12.0", "low": "11.9", "high": "12.1", "unit": "mm", "requirement": "R2"}],
       "steps": [{"id": "s", "formula": "4*P/(pi*d^2)", "unit": "MPa", "explain": "load spread over the area", "source": "definition", "check": "P/(pi*(d/2)*(d/2))"}],
       "results": [{"requirement": "R3", "step": "s"}]}


class Sums(unittest.TestCase):
    def go(self, rid="R3", reqs=REQS, confirmed=None, files=None, **change):
        doc = copy.deepcopy(DOC)
        doc.update(change)
        return calc.judge(calc.work(doc, reqs, confirmed, (files or {}).get), rid)

    def with_limit(self, top):
        reqs = copy.deepcopy(REQS)
        reqs[2] = {"id": "R3", "quote": f"stress must not exceed {top} MPa", "limit": {"max": str(top), "unit": "MPa"}}
        return reqs

    def test_known_conversions(self):
        for a, u, b, w in ((1, "in", "25.4", "mm"), (1, "lbf", "4.4482216152605", "N"), (212, "degF", "100", "degC"), (-40, "degC", "-40", "degF"), (1, "gal_us", "3.785411784", "L"),
                           (1, "hp", "745.69987158227022", "W"), (1, "lbf*ft", "1.3558179483314004", "N*m"), (1, "slug", "14.593902937206364", "kg"), (1, "ton_refrig", "3516.8528420667", "W")):
            self.assertAlmostEqual(float(calc.from_si(calc.to_si(calc.num(a), u), w)) / float(b), 1, 12, u)
        self.assertAlmostEqual(float(calc.unit("psi")[0]), 6894.757293168361, 9)

    def test_units_with_two_meanings_are_refused(self):
        for u in ("lb", "gal", "ton", "oz", "psig", "C", "W/degC"):
            with self.assertRaises(calc.Bad, msg=u):
                calc.unit(u)

    def test_numbers_keep_their_sign(self):
        self.assertEqual([float(x) for x in calc.numbers("-20 to 60, 10-20, 25x40 mm, 1,200, 1 1/2 in, M8")], [-20, 60, 10, 20, 25, 40, 1200, 1.5, 1, 1, 2])

    def test_the_worst_case_decides(self):
        ok, why = self.go()
        self.assertFalse(ok)  # 106.1 at nominal, 107.9 at the smallest diameter
        self.assertIn("breaks at most 107 MPa", why)
        self.assertEqual(self.go(reqs=self.with_limit(108)), (True, "106.103 MPa"))
        self.assertIn("needs at most 100", self.go(reqs=self.with_limit(100))[1])

    def test_a_spec_tolerance_cannot_be_left_out(self):
        self.assertIn("must cover that whole range", self.go(inputs=[DOC["inputs"][0], {"id": "d", "value": "12.0", "unit": "mm", "requirement": "R2"}])[1])

    def test_inputs_must_match_their_source(self):
        bad = lambda **k: self.go(inputs=[dict(DOC["inputs"][0], **k), DOC["inputs"][1]], reqs=self.with_limit(200))[1]
        self.assertIn("not a number in R1", bad(value="11"))
        self.assertIn("does not give this in N", bad(unit="N"))
        self.assertIn("say where this comes from", bad(requirement=None))

    def test_wrong_formulas_are_caught(self):
        step = lambda **k: self.go(steps=[dict(DOC["steps"][0], **k)], reqs=self.with_limit(200))[1]
        self.assertIn("adds or subtracts", step(formula="P + d"))
        self.assertIn("the formula gives", step(formula="P/d"))
        self.assertIn("two methods disagree", step(check="2*P/(pi*d^2)"))
        self.assertIn("same formula again", step(check="4*P/(pi*d^2)"))
        self.assertIn("needs a name and a source", step(formula="4*P/(3.14159*d^2)"))
        self.assertIn("second method", step(check=None))
        self.assertIn("can only use", step(formula="__import__('os').getcwd()"))
        self.assertIn("where the formula comes from", step(source=""))

    def test_assumptions_need_a_range_or_a_person(self):
        doc = dict(inputs=[DOC["inputs"][1]], reqs=self.with_limit(108))
        guess = {"id": "P", "value": "12", "unit": "kN", "why": "nobody gave the load"}
        self.assertIn("how wrong could it be", self.go(assumptions=[guess], **doc)[1])
        ranged = dict(guess, low="10", high="14")
        self.assertIn("as P, d vary", self.go(assumptions=[ranged], **doc)[1].replace("d, P", "P, d"))
        self.assertTrue(self.go(assumptions=[ranged], confirmed={"P": "12 kN"}, **doc)[0])
        self.assertFalse(self.go(assumptions=[ranged], confirmed={"P": "11 kN"}, **doc)[0], "a changed value needs a new yes")

    def convert(self, rid="R2", text=None, **k):
        text = text or f"{k.get('value', '')} ± {k.get('plus', '')} {k.get('min', '')} {k.get('max', '')}"
        return self.go(rid, conversions=[dict(k, requirement=rid, appears=[{"file": "note", "text": text}])], files={"note": k.pop("note", text)})

    def test_rounding_may_not_widen_a_limit(self):
        self.assertIn("lets through values the spec forbids", self.convert(value="0.472", plus="0.004", minus="0.004", unit="in")[1])
        self.assertTrue(self.convert(value="0.4725", plus="0.0038", minus="0.0038", unit="in")[0])
        self.assertIn("tighter than the spec asks", self.convert(value="0.472", plus="0.003", minus="0.003", unit="in")[1])
        self.assertIn("tolerance in the spec is missing", self.convert(value="0.4724", unit="in")[1])
        self.assertIn("cannot be converted", self.convert(value="0.4725", plus="0.0038", minus="0.0038", unit="lbf")[1])

    def test_dropped_and_added_limits(self):
        self.assertIn("dropped it", self.convert("R4", max="140", unit="degF")[1])
        self.assertIn("added one", self.convert("R3", min="1", max="15.5", unit="ksi")[1])
        self.assertTrue(self.convert("R4", min="-4", max="140", unit="degF")[0])
        self.assertIn("does not contain", self.convert("R4", text="4 to 140", min="-4", max="140", unit="degF")[1], "a lost minus sign")

    def test_plain_figures_keep_their_precision(self):
        self.assertTrue(self.convert("R1", value="2698", unit="lbf")[0])
        self.assertIn("more than the figure", self.convert("R1", value="2400", unit="lbf")[1])
        self.assertIn("do not add one", self.convert("R1", value="2698", plus="5", minus="5", unit="lbf")[1])

    def test_the_deliverable_must_carry_the_proven_number(self):
        k = dict(value="0.4725", plus="0.0038", minus="0.0038", unit="in")
        self.assertIn("is not in note", self.go("R2", conversions=[dict(k, requirement="R2", appears=[{"file": "note", "text": "0.4725 ± 0.0038"}])], files={"note": "0.4725 ± 0.0039"})[1])
        self.assertIn("does not contain", self.convert(text="0.4726 ± 0.0038", **k)[1])

    def test_units_are_matched_whole(self):
        for words, u, yes in (("a load of 12 kN", "kN", True), ("a load of 12 kN", "N", False), ("12 kN/m", "kN", False), ("40 mm²", "mm", False), ("40 mm²", "mm^2", True), ("12 mm in the wall", "in", False),
                              ("0.5 in max", "in", True), ("0.5-in plate", "in", True), ("30 N·m", "N*m", True), ("30 N·m", "N", False), ("-20 to 60 °C", "degC", True), ("5 gal", "gal_us", True), ("5 MW", "mW", False)):
            self.assertEqual(calc.has_unit(words, u), yes, (words, u))

    def test_a_limit_must_be_in_the_words(self):
        self.assertEqual(calc.check_limit({"max": "150", "unit": "MPa"}, "must not exceed 150 MPa"), [])
        self.assertIn("not a number in the quoted words", calc.check_limit({"max": "21.8", "unit": "ksi"}, "must not exceed 150 MPa")[0])
        self.assertIn("unit mW is not", calc.check_limit({"max": "5", "unit": "mW"}, "at most 5 MW")[0])
        self.assertIn("not a number", calc.check_limit({"min": "20", "unit": "degC"}, "down to -20 °C")[0])


class Runs(unittest.TestCase):
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.x = ex.Project(self.d)
        self.g, self.write, self.read = self.x.gate, self.x.write, self.x.read

    def start(self, change=None):
        self.g("start", "wb7-spec.md", "--ask", ex.ASK)
        plan = ex.plan(self.x.py)
        if change:
            change(plan)
        self.write(self.x.run + "/plan.json", json.dumps(plan))

    def locked(self, *flags):
        self.start()
        out = self.g("lock", "--skip-plan-review", "test")
        self.assertIn("BUILD", out)

    def built(self):
        self.write("jonbot/calc.json", json.dumps({**{k: [] for k in ex.STRENGTH}, "conversions": ex.conversions(True)}))
        self.write("wb7-us.md", ex.SHEET.format(load="562", deflection="0.0196", thickness="0.4724 ± 0.0078", yield_="36.3"))

    def check(self):
        return self.g("check", "--by", "builder", "--tried", "t")

    def hook(self, event, host="desktop", **data):
        import subprocess
        p = subprocess.run([sys.executable, ".jonbot/kit/scripts/gate.py", "hook", event, "--host", host], cwd=self.d, input=json.dumps(data), capture_output=True, text=True, env=self.x.env())
        return json.loads(p.stdout or "{}")


class TheAskIsHonored(Runs):
    def refuse(self, words, change):
        self.start(change)
        self.assertIn(words, self.g("lock", "--skip-plan-review", "test"))
        self.g("cancel")

    def test_every_line_must_be_accounted_for(self):
        self.refuse("All edges must be free of burrs", lambda p: (p["requirements"].pop(), p["milestones"][0]["criteria"].pop(1)))

    def test_a_dropped_condition_is_noticed(self):
        self.refuse("unless the bracket is used outdoors", lambda p: p["requirements"][5].update(quote="The safety factor on yield must be at least 2.0"))

    def test_words_cannot_be_reworded(self):
        self.refuse("is not in the ask or the spec", lambda p: p["requirements"][6].update(quote="Deflection at the load should not exceed 0.50 mm."))

    def test_limits_cannot_drift(self):
        self.refuse("max 0.55 is not a number", lambda p: p["requirements"][6]["limit"].update(max="0.55"))
        self.refuse("max 0.0197 is not a number", lambda p: p["requirements"][6].update(limit={"max": "0.0197", "unit": "in"}))

    def test_only_a_person_settles_what_the_spec_means(self):
        self.refuse("Only the person can settle", lambda p: p["requirements"][5]["unclear"].update(by="assumed"))

    def test_every_requirement_needs_proof(self):
        self.refuse("R13: no criterion proves it", lambda p: p["milestones"][0]["criteria"].pop(1))

    def test_the_plan_reviewer_rules_on_every_requirement(self):
        self.start(lambda p: p["context"].append({"quote": "Drawings are in third-angle projection.", "why": "only a convention"}))
        self.assertIn("independent look", self.g("lock"))
        self.g("packet", "plan")
        text = self.read(self.x.run + "/packets/plan.md")
        self.assertIn("2.5", text)
        self.assertIn("No, it goes in the pump house", text)
        v = json.loads(text[text.rindex('{\n  "role"'):])
        v.update(reviewer="someone", findings=[])
        for q in v["requirements"]:
            q.update(result="PASS", evidence="same number, unit and direction")
        self.write(".jonbot/tmp/v.json", json.dumps(v))
        self.assertIn("does not rule on D1", self.g("review", ".jonbot/tmp/v.json"))
        for s in v["signals"]:
            s.update(ok="true", why="the person answered this one")
        v["requirements"][5].update(result="FAIL", evidence="the outdoor case was dropped here")
        self.write(".jonbot/tmp/v.json", json.dumps(v))
        self.assertIn("BLOCK", self.g("review", ".jonbot/tmp/v.json"))
        self.assertIn("independent look", self.g("lock"))

    def test_the_spec_cannot_change_during_a_run(self):
        self.locked()
        self.built()
        self.write("wb7-spec.md", ex.SPEC.replace("0.50 mm", "0.60 mm"))
        self.assertIn("is the original spec and it has changed", self.check())
        self.write("wb7-spec.md", ex.SPEC)
        kept = self.x.run + "/spec/01-wb7-spec.md.txt"
        self.write(kept, self.read(kept).replace("0.50 mm", "0.60 mm"))
        self.assertIn("TAMPERED", self.check())

    def test_a_change_needs_a_person_and_shows(self):
        self.locked()
        self.built()
        self.assertIn("give the new one too", self.g("change", "R11", "--to", "at least 240 MPa", "--by", "Jon", "--words", "fine"))
        self.assertIn("Recorded", self.g("change", "R11", "--to", "at least 240 MPa", "--limit", '{"min": "240", "unit": "MPa"}', "--by", "Jon", "--words", "use the 240 plate"))
        self.assertIn("tighter than the spec asks", self.check(), "the old conversion no longer fits")
        self.assertIn("1 changed by agreement", self.read("verifyANDexplain.html"))
        doc = {**{k: [] for k in ex.STRENGTH}, "conversions": ex.conversions(True)}
        doc["conversions"][6].update(min="34.9", appears=[{"file": "wb7-us.md", "text": "34.9 ksi min"}])
        self.write("jonbot/calc.json", json.dumps(doc))
        self.write("wb7-us.md", self.read("wb7-us.md").replace("36.3", "34.9"))
        self.assertIn("REVIEW", self.check())
        page = self.read("verifyANDexplain.html")
        self.assertIn("Steel with a yield strength of at least 250 MPa.", page)
        self.assertIn("use the 240 plate", page)
        self.assertIn("Changed by agreement", page)
        self.assertNotIn("No requirement was changed", page)

    def test_word_and_excel_specs_are_read(self):
        w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        with zipfile.ZipFile(os.path.join(self.d, "s.docx"), "w") as z:
            z.writestr("word/document.xml", f"<w:document {w}><w:body><w:p><w:r><w:t>Load must be 5 kN</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Bore</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>12 mm</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>")
        m = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        with zipfile.ZipFile(os.path.join(self.d, "s.xlsx"), "w") as z:
            z.writestr("xl/sharedStrings.xml", f"<sst {m}><si><t>Flow</t></si></sst>")
            z.writestr("xl/worksheets/sheet1.xml", f'<worksheet {m}><sheetData><row><c t="s"><v>0</v></c><c><v>40</v></c></row></sheetData></worksheet>')
        self.write("scan.pdf", "%PDF-nothing readable")
        self.assertIn("Cannot read the words in scan.pdf", self.g("start", "scan.pdf", "--ask", "please convert this spec"))
        self.g("start", "s.docx", "s.xlsx", "--ask", "please convert this spec")
        self.assertIn("Load must be 5 kN\nBore | 12 mm", self.read(self.x.run + "/spec/01-s.docx.txt"))
        self.assertIn("Flow | 40", self.read(self.x.run + "/spec/02-s.xlsx.txt"))
        out = self.g("cover")
        self.assertIn("4 places not accounted for", out)


class TheLoop(Runs):
    def test_spec_to_verified_page(self):
        log = "\n".join(ex.build(self.x))
        self.assertIn("lets through values the spec forbids", log)
        self.assertIn("COMPLETE", self.g("status"))
        page = self.read("verifyANDexplain.html")
        for part in (">Verified<", "13 of 13 requirements met", "No requirement was changed", "Unchanged since the start", "Nobody has confirmed it", "at worst", "<mfrac>", "third-angle"):
            self.assertIn(part, page)
        self.assertNotIn("Not accounted for", page)
        self.assertIsNone(re.search(r"(src|href)=['\"]https?:", page), "nothing to download")
        self.assertIn("exact files that were reviewed", self.g("ci"))
        self.write("wb7-us.md", self.read("wb7-us.md").replace("0.0196", "0.0200"))
        self.g("page")
        self.assertIn("Draft, not verified", self.read("verifyANDexplain.html"))
        self.assertIn("FAIL", self.g("ci"))

    def test_reviews_must_be_real(self):
        self.locked()
        self.built()
        self.assertIn("REVIEW", self.check())
        self.g("packet")
        long = "read it and it looks right to me"
        self.assertIn("must hold the number", self.x.answer("verifier", "v", long))
        self.assertIn("Builders do not review", self.x.answer("verifier", "Builder", long + " 562"))
        self.assertIn("PASS", self.x.answer("verifier", "v", long + " 562"))
        self.assertIn("three attacks", self.x.answer("critic", "c", long, attacks=["fine"]))
        self.write("wb7-us.md", self.read("wb7-us.md") + "\n")
        self.assertIn("voids it", self.x.answer("critic", "c", long, attacks=["tried one two three four"] * 3))

    def test_new_assumptions_are_put_to_the_reviewers(self):
        self.locked()
        self.built()
        self.write("jonbot/calc.json", json.dumps({**ex.STRENGTH, "conversions": ex.conversions(True)}))
        self.check()
        self.g("packet")
        self.assertIn("J1 E: assumed to be 200 GPa", self.read(self.x.run + "/packets/critic.md"))

    def test_a_person_can_confirm_an_assumption(self):
        self.locked()
        self.built()
        self.write("jonbot/calc.json", json.dumps({**ex.STRENGTH, "conversions": ex.conversions(True)}))
        self.check()
        self.g("confirm", "E", "--by", "Jon", "--words", "A36, so 200 is right")
        self.assertIn("BUILD", self.g("status"), "the check runs again after that")
        self.check()
        self.assertIn("Confirmed by Jon", self.read("verifyANDexplain.html"))

    def test_page_text_cannot_run_as_code(self):
        self.locked()
        self.built()
        doc = {**copy.deepcopy(ex.STRENGTH), "conversions": ex.conversions(True)}
        doc["steps"][0]["title"] = "<script>alert(1)</script>"
        self.write("jonbot/calc.json", json.dumps(doc))
        self.check()
        self.assertNotIn("<script>alert", self.read("verifyANDexplain.html"))

    def test_hooks(self):
        self.start()
        self.assertEqual(self.hook("pre-tool", tool_input={"file_path": "wb7-spec.md"})["permission"], "deny", "even before the plan is locked")
        self.assertEqual(self.hook("pre-tool", tool_input={"file_path": self.x.run + "/plan.json"}), {})
        self.g("lock", "--skip-plan-review", "test")
        for name in ("wb7-spec.md", "verifyANDexplain.html", ".jonbot/kit/scripts/calc.py", self.x.run + "/plan.json", self.x.run + "/spec/00-ask.txt"):
            self.assertEqual(self.hook("pre-tool", tool_input={"file_path": os.path.join(self.d, name)})["permission"], "deny", name)
        self.assertEqual(self.hook("pre-tool", tool_input={"file_path": "jonbot/calc.json"}), {})
        self.assertEqual(self.hook("pre-tool", "claude", tool_input={"file_path": "wb7-spec.md"})["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.hook("pre-tool", "terminal", toolInput={"path": "wb7-spec.md"})["decision"], "deny")
        self.hook("pre-tool", conversation_id="A", tool_input={"command": "python3 .jonbot/kit/scripts/gate.py resume"})
        self.assertIn("not proven yet", self.hook("stop", conversation_id="A", status="completed")["followup_message"])
        self.assertEqual(self.hook("stop", conversation_id="B", status="completed"), {}, "other conversations are left alone")

    def test_install_and_uninstall_leave_other_hooks_alone(self):
        mine = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "./mine.sh"}]}]}, "model": "x"}
        self.write(".claude/settings.json", json.dumps(mine))
        for _ in range(2):
            self.g("install", "--hosts", "desktop,terminal,codex,claude", "--critic-model", "other")
        self.assertEqual(len(json.loads(self.read(".claude/settings.json"))["hooks"]["Stop"]), 2)
        self.assertIn("model: other", self.read(".claude/agents/jonbot-critic.md"))
        self.assertIn("not seen yet", self.g("doctor"))
        self.g("uninstall")
        self.assertEqual(json.loads(self.read(".claude/settings.json")), mine)

    def test_demo(self):
        self.assertIn("fails now, good", self.g("demo"))
        self.assertIn("Every line", self.g("cover"))
        self.g("demo", "--clean")
        self.assertFalse(os.path.exists(os.path.join(self.d, "jonbot-demo")))


if __name__ == "__main__":
    unittest.main(verbosity=2)

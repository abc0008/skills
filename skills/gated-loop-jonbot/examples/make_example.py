#!/usr/bin/env python3
"""Builds the sample verifyANDexplain.html from start to finish, in a throwaway project.

The reviews in it are stand-ins, and say so. Run: python3 examples/make_example.py [OUTPUT.html]"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ASK = "Convert the WB-7 bracket spec into a US customary data sheet for our shop. Don't change any requirements. Show me that the strength and the deflection still work."
SPEC = """# Wall bracket WB-7

Revision C. Supersedes revision B.

## Loads

- The bracket must support a static load of 2.5 kN applied 180 mm from the wall.
- The safety factor on yield must be at least 2.0, unless the bracket is used outdoors, where it must be at least 2.5.
- Deflection at the load must not exceed 0.50 mm.

## Geometry

| Feature | Size |
|---|---|
| Plate thickness | 12.0 ± 0.2 mm |
| Plate depth | 45.0 ± 0.3 mm |
| Anchor hole | 14.0 +0.3 / -0 mm |

## Material and service

- Steel with a yield strength of at least 250 MPa.
- Service temperature: -20 to 60 °C.
- All edges must be free of burrs.

Drawings are in third-angle projection.
"""
SHEET = """# WB-7 wall bracket, US customary data sheet

| Item | Requirement |
|---|---|
| Static load | {load} lbf, applied 7.09 in from the wall |
| Safety factor on yield | at least 2.0 (indoor use) |
| Deflection at the load | {deflection} in max |
| Plate thickness | {thickness} in |
| Plate depth | 1.7717 ± 0.0117 in |
| Anchor hole | 0.5512 to 0.5629 in |
| Yield strength | {yield_} ksi min |
| Service temperature | -4 to 140 °F |
| Edges | Free of burrs |

Third-angle projection.
"""


def plan(py):
    run = lambda text: f'{py} -c "import sys; print(sys.argv[1] in open(\'wb7-us.md\', encoding=\'utf-8\').read())" "{text}"'
    calc = lambda i, r, c: {"id": i, "requirement": r, "kind": "calc", "claim": c}
    return {
        "goal": "Example: WB-7 wall bracket in US customary units",
        "requirements": [
            {"id": "R1", "quote": "Convert the WB-7 bracket spec into a US customary data sheet for our shop.", "means": "one data sheet, in inches, pounds-force and °F"},
            {"id": "R2", "quote": "Don't change any requirements.", "means": "nothing looser, tighter or missing"},
            {"id": "R3", "quote": "Show me that the strength and the deflection still work.", "means": "work both out and compare them with their limits"},
            {"id": "R4", "quote": "The bracket must support a static load of 2.5 kN applied", "also": ["2.5 kN"], "means": "2.5 kN held still", "limit": {"value": "2.5", "unit": "kN"}},
            {"id": "R5", "quote": "180 mm from the wall.", "means": "the load sits 180 mm out", "limit": {"value": "180", "unit": "mm"}},
            {"id": "R6", "quote": "The safety factor on yield must be at least 2.0, unless the bracket is used outdoors, where it must be at least 2.5.", "means": "2.0 indoors, 2.5 outdoors", "limit": {"min": "2.0"},
             "unclear": {"question": "Is this bracket used outdoors?", "answer": "No, it goes in the pump house", "by": "Jon (example)"}},
            {"id": "R7", "quote": "Deflection at the load must not exceed 0.50 mm.", "means": "it bends 0.50 mm or less", "limit": {"max": "0.50", "unit": "mm"}},
            {"id": "R8", "quote": "Plate thickness | 12.0 ± 0.2 mm", "means": "11.8 to 12.2 mm thick", "limit": {"value": "12.0", "plus": "0.2", "minus": "0.2", "unit": "mm"}},
            {"id": "R9", "quote": "Plate depth | 45.0 ± 0.3 mm", "means": "44.7 to 45.3 mm deep", "limit": {"value": "45.0", "plus": "0.3", "minus": "0.3", "unit": "mm"}},
            {"id": "R10", "quote": "Anchor hole | 14.0 +0.3 / -0 mm", "means": "14.0 to 14.3 mm", "limit": {"value": "14.0", "plus": "0.3", "minus": "0", "unit": "mm"}},
            {"id": "R11", "quote": "Steel with a yield strength of at least 250 MPa.", "means": "yield of 250 MPa or more", "limit": {"min": "250", "unit": "MPa"}},
            {"id": "R12", "quote": "Service temperature: -20 to 60 °C.", "means": "works from -20 to 60 °C", "limit": {"min": "-20", "max": "60", "unit": "degC"}},
            {"id": "R13", "quote": "All edges must be free of burrs.", "means": "no burrs on any edge"}],
        "context": [{"quote": "Revision C. Supersedes revision B.", "why": "It names the revision and asks for nothing"},
                    {"quote": "| Feature | Size |", "why": "the table's own headings"},
                    {"quote": "Drawings are in third-angle projection.", "why": "a drawing convention, repeated on the sheet"}],
        "decisions": [], "protected": [], "no_regression": "a document, with no test suite",
        "milestones": [
            {"id": "M1", "title": "The converted data sheet", "criteria": [
                {"id": "M1.1", "requirement": "R1", "claim": "the data sheet exists and is titled", "run": run("US customary data sheet"), "expect": "True"},
                {"id": "M1.2", "requirement": "R13", "claim": "the burr note is carried over", "run": run("Free of burrs"), "expect": "True"},
                calc("M1.3", "R4", "the load is converted"), calc("M1.4", "R5", "the distance is converted"), calc("M1.5", "R8", "the thickness stays inside the original limits"),
                calc("M1.6", "R9", "the depth stays inside the original limits"), calc("M1.7", "R10", "the hole stays inside the original limits"), calc("M1.8", "R11", "the yield strength is not lowered"),
                calc("M1.9", "R12", "the temperature range is the same")]},
            {"id": "M2", "title": "Strength and deflection", "criteria": [
                calc("M2.1", "R6", "the safety factor holds at the worst sizes"), calc("M2.2", "R7", "the deflection holds at the worst sizes"),
                {"id": "M2.3", "requirement": "R3", "claim": "both are worked out", "run": f'{py} -c "import json; print(len(json.load(open(\'jonbot/calc.json\'))[\'results\']))"', "expect": "2"},
                {"id": "M2.4", "requirement": "R2", "claim": "every line of the original is accounted for", "run": f"test -f jonbot/calc.json && {py} .jonbot/kit/scripts/gate.py cover", "expect": "contains accounted for"}]}]}


def conversions(good):
    row = lambda r, text, **k: {"requirement": r, **k, "appears": [{"file": "wb7-us.md", "text": text}]}
    return [row("R4", "562 lbf", value="562", unit="lbf"), row("R5", "7.09 in", value="7.09", unit="in"),
            row("R7", ("0.0196" if good else "0.02") + " in max", max="0.0196" if good else "0.02", unit="in"),
            row("R8", "0.4724 ± 0.0078 in" if good else "0.472 ± 0.008 in", unit="in", **({"value": "0.4724", "plus": "0.0078", "minus": "0.0078"} if good else {"value": "0.472", "plus": "0.008", "minus": "0.008"})),
            row("R9", "1.7717 ± 0.0117 in", value="1.7717", plus="0.0117", minus="0.0117", unit="in"), row("R10", "0.5512 to 0.5629 in", min="0.5512", max="0.5629", unit="in"),
            row("R11", "36.3 ksi min" if good else "36 ksi min", min="36.3" if good else "36", unit="ksi"), row("R12", "-4 to 140 °F", min="-4", max="140", unit="degF")]


STRENGTH = {
    "inputs": [
        {"id": "P", "title": "Load", "value": "2.5", "unit": "kN", "requirement": "R4"},
        {"id": "L", "title": "Distance from the wall", "value": "180", "unit": "mm", "requirement": "R5"},
        {"id": "t", "title": "Plate thickness", "value": "12.0", "low": "11.8", "high": "12.2", "unit": "mm", "requirement": "R8"},
        {"id": "h", "title": "Plate depth", "value": "45.0", "low": "44.7", "high": "45.3", "unit": "mm", "requirement": "R9"},
        {"id": "S_y", "title": "Yield strength", "value": "250", "unit": "MPa", "requirement": "R11"}],
    "assumptions": [{"id": "E", "title": "Stiffness of steel (Young's modulus)", "value": "200", "low": "190", "high": "210", "unit": "GPa", "why": "The spec names steel but not a grade, and common steels fall in this range."}],
    "steps": [
        {"id": "M", "title": "Bending moment at the wall", "formula": "P*L", "unit": "N*m", "explain": "The load times its distance from the wall. This is what tries to bend the plate.", "source": "statics of a cantilever with one load at the end"},
        {"id": "Z", "title": "Section modulus", "formula": "t*h^2/6", "unit": "mm^3", "explain": "How well the plate's shape resists bending. Depth counts twice, so it matters most.", "source": "rectangular section, standard beam theory"},
        {"id": "sigma_max", "title": "Highest bending stress", "formula": "M/Z", "unit": "MPa", "explain": "The stress at the top and bottom edge, right at the wall.", "source": "standard beam theory"},
        {"id": "SF", "title": "Safety factor on yield", "formula": "S_y/sigma_max", "unit": "", "explain": "How many times stronger the steel is than it needs to be.", "source": "definition in the spec, on yield", "check": "S_y*t*h^2/(6*P*L)", "check_explain": "Straight from the inputs, without the steps in between."},
        {"id": "I", "title": "Second moment of area", "formula": "t*h^3/12", "unit": "mm^4", "explain": "The plate's stiffness that comes from its shape.", "source": "rectangular section, standard beam theory"},
        {"id": "delta", "title": "Deflection at the load", "formula": "P*L^3/(3*E*I)", "unit": "mm", "explain": "How far the plate moves where the load sits.", "source": "cantilever with an end load, standard beam theory", "check": "2*sigma_max*L^2/(3*E*h)", "check_explain": "From the bending stress instead of the stiffness, which is a different route to the same movement."}],
    "results": [{"requirement": "R6", "step": "SF"}, {"requirement": "R7", "step": "delta"}]}


class Project:
    def __init__(self, folder):
        self.d, self.py = folder, "python3" if shutil.which("python3") else "python"
        self.git("init", "-q"), self.git("config", "user.email", "example@example.com"), self.git("config", "user.name", "Example")
        self.write("wb7-spec.md", SPEC)
        self.git("add", "-A"), self.git("commit", "-qm", "spec")
        subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "gate.py"), "install", "--hosts", "generic"], cwd=folder, check=True, capture_output=True, env=self.env())

    def env(self):
        return dict({k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GROK_", "JONBOT_"))}, PYTHONDONTWRITEBYTECODE="1")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.d, check=True, env=self.env())

    def write(self, name, text):
        path = os.path.join(self.d, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name):
        with open(os.path.join(self.d, name), encoding="utf-8") as f:
            return f.read()

    def gate(self, *args):
        p = subprocess.run([sys.executable, ".jonbot/kit/scripts/gate.py", *args], cwd=self.d, capture_output=True, text=True, encoding="utf-8", env=dict(self.env(), PYTHONIOENCODING="utf-8"))
        return p.stdout + p.stderr

    @property
    def run(self):
        return ".jonbot/runs/" + self.read(".jonbot/active").strip()

    def answer(self, packet, who, note, **more):
        text = self.read(f"{self.run}/packets/{packet}.md")
        v = json.loads(text[text.rindex('{\n  "role"'):])
        v.update(reviewer=who, findings=[], **more)
        for key in ("criteria", "requirements"):
            for c in v.get(key, []):
                c.update(result="PASS", evidence=note)
        for x in v.get("signals", []):
            x.update(ok="true", why="stand-in answer for the example, nobody judged this")
        self.write(".jonbot/tmp/answer.json", json.dumps(v))
        return self.gate("review", ".jonbot/tmp/answer.json")


STAND_IN = "Stand-in for this example, not a real review"


def build(p, stop_before_reviews=False):
    out = [p.gate("start", "wb7-spec.md", "--ask", ASK)]
    p.write(p.run + "/plan.json", json.dumps(plan(p.py)))
    out.append(p.gate("packet", "plan"))
    out.append(p.answer("plan", STAND_IN, "stand-in answer, compared with nothing in this example"))
    out.append(p.gate("lock"))
    calc = {**{k: [] for k in STRENGTH}, "conversions": conversions(False)}
    p.write("jonbot/calc.json", json.dumps(calc, indent=1))
    p.write("wb7-us.md", SHEET.format(load="562", deflection="0.02", thickness="0.472 ± 0.008", yield_="36"))
    out.append(p.gate("check", "--by", "example builder", "--tried", "Converted each figure and rounded it the usual way"))
    calc["conversions"] = conversions(True)
    p.write("jonbot/calc.json", json.dumps(calc, indent=1))
    p.write("wb7-us.md", SHEET.format(load="562", deflection="0.0196", thickness="0.4724 ± 0.0078", yield_="36.3"))
    out.append(p.gate("check", "--by", "example builder", "--tried", "Kept more digits and rounded every limit towards the inside"))
    if stop_before_reviews:
        return out
    tried = ["stand-in line, a real critic lists what it tried here"] * 3

    def reviews():
        p.gate("packet")
        out.append(p.answer("verifier", STAND_IN, "stand-in answer with a number, 0, where a real one is worked out by hand"))
        out.append(p.answer("critic", STAND_IN + ", second", "stand-in answer for the example, nobody judged this", attacks=tried))
    reviews()
    p.write("jonbot/calc.json", json.dumps({**STRENGTH, "conversions": conversions(True)}, indent=1))
    out.append(p.gate("check", "--by", "example builder", "--tried", "Worked out strength and deflection at the smallest and largest sizes"))
    reviews()
    out.append(p.gate("check", "--by", "example builder", "--tried", "Everything again on the finished work"))
    reviews()
    return out


if __name__ == "__main__":
    folder = os.path.realpath(tempfile.mkdtemp())
    try:
        project = Project(folder)
        log = build(project)
        if "-v" in sys.argv:
            print("\n----\n".join(log))
        target = next((a for a in sys.argv[1:] if not a.startswith("-")), os.path.join(HERE, "verifyANDexplain.html"))
        shutil.copyfile(os.path.join(folder, "verifyANDexplain.html"), target)
        print(project.gate("status").strip().splitlines()[-2:], "->", target)
    finally:
        shutil.rmtree(folder, ignore_errors=True)

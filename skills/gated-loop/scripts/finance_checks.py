#!/usr/bin/env python3
"""finance_checks.py - checks for tie-outs and variance commentary.

Both jobs are the same arithmetic: side A minus side B, by key, explained by
transactions. For a tie-out, A and B are two systems. For variance, A is the
current period and B is the comparison (prior period or budget).

  finance_checks.py check CONFIG RESULT --only NAME
  finance_checks.py score CONFIG RESULT ANSWER_KEY
  finance_checks.py diff CONFIG

Checks (each re-derives from the source files, never from the result):
  control    each side loads to its independent row count and total
  coverage   every key over the threshold is explained; nothing invented
  sums       the explanations for a key add up to its real difference
  trace      each explanation is backed by transactions that sum to it
  residual   what is left "unexplained" is inside the limit
  text       every number in the commentary matches a real value for that key

CONFIG is JSON; paths in it are relative to the config file:
  {"key": ["entity", "account"],
   "a": {"file": "gl.csv", "amount": "balance", "sign": 1,
         "control_rows": 120, "control_total": "45210.33"},
   "b": {...same shape...},
   "support": "transactions.csv",        columns: id, side (a or b), key columns, amount
   "threshold_abs": "0.01", "threshold_pct": null, "threshold_rule": "either",
   "residual_abs": "0", "residual_pct": "0",
   "allow_extra": false}
RESULT is CSV: the key columns, cause, amount, evidence (ids joined by ;), text.
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.005")


class Broken(Exception):
    """The check could not run. Not the same as finding a defect."""


def dec(x, where=""):
    s = str(x).strip().replace("$", "").replace(",", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise Broken(f"not a number: {x!r} {where}")
    if not d.is_finite():
        raise Broken(f"not a number: {x!r} {where}")
    return d


def rows(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    except OSError as e:
        raise Broken(str(e))


class Book:
    def __init__(self, config):
        here = os.path.dirname(os.path.abspath(config))
        try:
            with open(config, encoding="utf-8") as f:
                self.c = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            raise Broken(f"config: {e}")
        self.key = self.c["key"]
        self.path = lambda p: os.path.join(here, p)
        self.side, self.loaded = {}, {}
        for s in "ab":
            spec, totals, raw = self.c[s], defaultdict(Decimal), Decimal(0)
            data = rows(self.path(spec["file"]))
            for i, r in enumerate(data, 2):
                amt = dec(r.get(spec["amount"]), f"({spec['file']} line {i})")
                raw += amt
                totals[self.k(r, spec["file"])] += amt * spec.get("sign", 1)
            self.side[s], self.loaded[s] = totals, (len(data), raw)

    def k(self, r, where):
        try:
            return tuple(r[c].strip() for c in self.key)
        except (KeyError, AttributeError):
            raise Broken(f"{where} lacks a key column: {', '.join(self.key)}")

    def diff(self):
        keys = set(self.side["a"]) | set(self.side["b"])
        return {k: self.side["a"].get(k, Decimal(0)) - self.side["b"].get(k, Decimal(0)) for k in keys}

    def over(self, k, d):
        """Is this difference big enough to need an explanation?"""
        tests = []
        if self.c.get("threshold_abs") is not None:
            tests.append(abs(d) > dec(self.c["threshold_abs"]))
        if self.c.get("threshold_pct") is not None:
            b = self.side["b"].get(k, Decimal(0))
            tests.append(d != 0 and (b == 0 or abs(d / b) * 100 > dec(self.c["threshold_pct"])))
        if not tests:
            raise Broken("config sets no threshold")
        return all(tests) if self.c.get("threshold_rule") == "both" else any(tests)

    def needed(self):
        return {k: d for k, d in self.diff().items() if self.over(k, d)}

    def result(self, path):
        out = defaultdict(list)
        data = rows(path)
        for i, r in enumerate(data, 2):
            if not (r.get("cause") or "").strip():
                raise Broken(f"result line {i} has no cause")
            out[self.k(r, "result")].append(
                {"line": i, "cause": r["cause"].strip().lower(), "amount": dec(r.get("amount"), f"(result line {i})"),
                 "evidence": [e.strip() for e in (r.get("evidence") or "").split(";") if e.strip()],
                 "text": r.get("text") or ""})
        return out

    def support(self):
        out = {}
        for i, r in enumerate(rows(self.path(self.c["support"])), 2):
            side = (r.get("side") or "").strip().lower()
            if side not in ("a", "b"):
                raise Broken(f"support line {i}: side must be a or b")
            if r["id"] in out:
                raise Broken(f"support id used twice: {r['id']}")
            amt = dec(r["amount"], f"(support line {i})") * self.c[side].get("sign", 1)
            out[r["id"]] = (self.k(r, "support"), amt if side == "a" else -amt)
        return out


def name(k):
    return "/".join(k)


def check_control(b, res):
    for s in "ab":
        spec, (n, total) = b.c[s], b.loaded[s]
        if spec.get("control_rows") is None or spec.get("control_total") is None:
            yield f"side {s}: no control row count and total, so a short load would go unseen"
            continue
        if n != int(spec["control_rows"]):
            yield f"side {s}: control row count is {spec['control_rows']}, loaded {n}"
        if abs(total - dec(spec["control_total"])) > CENT:
            yield f"side {s}: control total is {spec['control_total']}, loaded {total}"


def check_coverage(b, res):
    need = b.needed()
    for k in sorted(set(need) - set(res)):
        yield f"missing: {name(k)} differs by {need[k]:,.2f} and is not explained"
    every = b.diff()
    for k in sorted(set(res) - set(need)):
        if k not in every:
            yield f"invented: {name(k)} is in neither source"
        elif not b.c.get("allow_extra"):
            yield f"false alarm: {name(k)} differs by only {every[k]:,.2f}"


def check_sums(b, res):
    every = b.diff()
    for k in sorted(res):
        got, real = sum(r["amount"] for r in res[k]), every.get(k, Decimal(0))
        if abs(got - real) > CENT:
            yield f"does not add up: {name(k)} explains {got:,.2f} of a real {real:,.2f}"


def check_trace(b, res):
    sup, used = b.support(), {}
    for k in sorted(res):
        for r in res[k]:
            if r["cause"] == "unexplained":
                continue
            at = f"{name(k)} line {r['line']}"
            if not r["evidence"]:
                yield f"no evidence: {at} ({r['cause']})"
                continue
            total = Decimal(0)
            for e in r["evidence"]:
                if e not in sup:
                    yield f"no evidence: {at} cites {e}, which does not exist"
                    continue
                if e in used:
                    yield f"double counted: {e} backs both line {used[e]} and line {r['line']}"
                used[e] = r["line"]
                if sup[e][0] != k:
                    yield f"wrong key: {at} cites {e}, which belongs to {name(sup[e][0])}"
                total += sup[e][1]
            if abs(total - r["amount"]) > CENT:
                yield f"evidence does not match: {at} claims {r['amount']:,.2f}, transactions give {total:,.2f}"


def check_residual(b, res):
    limit, pct = dec(b.c.get("residual_abs") or 0), dec(b.c.get("residual_pct") or 0)
    every = b.diff()
    for k in sorted(res):
        left = sum(abs(r["amount"]) for r in res[k] if r["cause"] == "unexplained")
        allowed = max(limit, abs(every.get(k, Decimal(0))) * pct / 100)
        if left > allowed + CENT:
            yield f"unexplained: {name(k)} leaves {left:,.2f}, limit {allowed:,.2f}"


NUM = re.compile(r"(?<![\w.])(\$)?\(?-?(\$)?(\d[\d,]*(?:\.\d+)?|\.\d+)\s?(%|k\b|mm\b|m\b|bn\b|b\b|thousand\b|million\b|billion\b)?",
                 re.I)
SCALE = {"k": 3, "thousand": 3, "m": 6, "mm": 6, "million": 6, "b": 9, "bn": 9, "billion": 9}


def check_text(b, res):
    """Only money and percentages are checked. Bare numbers (dates, counts, ids) are not."""
    every = b.diff()
    for k in sorted(res):
        d, a0, b0 = every.get(k, Decimal(0)), b.side["a"].get(k, Decimal(0)), b.side["b"].get(k, Decimal(0))
        money = [d, a0, b0] + [r["amount"] for r in res[k]]
        pcts = [d / b0 * 100] if b0 else []
        pcts += [r["amount"] / d * 100 for r in res[k]] if d else []
        for r in res[k]:
            for m in NUM.finditer(r["text"]):
                unit = (m.group(4) or "").lower()
                if not (m.group(1) or m.group(2) or unit):
                    continue
                digits = m.group(3).replace(",", "")
                places = len(digits.partition(".")[2])
                shown = Decimal(digits)
                power = 0 if unit in ("", "%") else SCALE[unit]
                # Match at the precision the writer chose: $1.2M accepts 1,150,000 to 1,250,000.
                slack = Decimal(1).scaleb(power - places) / 2 + CENT
                pool = pcts if unit == "%" else money
                if not any(abs(abs(v) - shown.scaleb(power)) <= slack for v in pool):
                    yield f"number not in the data: {name(k)} line {r['line']} says '{m.group(0).strip()}'"


CHECKS = {"control": check_control, "coverage": check_coverage, "sums": check_sums,
          "trace": check_trace, "residual": check_residual, "text": check_text}


def cmd_check(a):
    b = Book(a.config)
    res = {} if a.only == "control" else b.result(a.result)
    found = list(CHECKS[a.only](b, res))
    for f in found[:40]:
        print(f)
    if len(found) > 40:
        print(f"... and {len(found) - 40} more")
    if not found:
        need = b.needed()
        print(f"{a.only}: ok ({len(need)} keys over the threshold, net {sum(need.values(), Decimal(0)):,.2f})")
    return 1 if found else 0


def cmd_score(a):
    """Grade against a known answer: the key columns plus cause, one row per cause."""
    b = Book(a.config)
    res = b.result(a.result)
    real = {(b.k(r, "answer key"), r["cause"].strip().lower()) for r in rows(a.answers)}
    got = {(k, r["cause"]) for k in res for r in res[k]}
    rk, gk = {k for k, _ in real}, {k for k, _ in got}
    print(f"breaks found    {len(rk & gk)} of {len(rk)}")
    print(f"false alarms    {len(gk - rk)}")
    print(f"causes right    {len(real & got)} of {len(real)}")
    for k, cause in sorted(real - got):
        said = ", ".join(sorted(x for kk, x in got if kk == k)) or "nothing"
        print(f"  {name(k)}: answer is '{cause}', result says {said}")
    for k in sorted(gk - rk):
        print(f"  {name(k)}: not a real break")
    return 0 if real == got else 1


def cmd_diff(a):
    b = Book(a.config)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(b.key + ["a", "b", "difference"])
    for k, d in sorted(b.needed().items(), key=lambda x: -abs(x[1])):
        w.writerow([*k, b.side["a"].get(k, Decimal(0)), b.side["b"].get(k, Decimal(0)), d])
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("check")
    q.add_argument("config")
    q.add_argument("result")
    q.add_argument("--only", required=True, choices=CHECKS)
    q.set_defaults(fn=cmd_check)
    q = sub.add_parser("score")
    q.add_argument("config")
    q.add_argument("result")
    q.add_argument("answers")
    q.set_defaults(fn=cmd_score)
    q = sub.add_parser("diff")
    q.add_argument("config")
    q.set_defaults(fn=cmd_diff)
    a = p.parse_args()
    try:
        sys.exit(a.fn(a))
    except Broken as e:
        print(f"could not run: {e}")
        sys.exit(3)
    except KeyError as e:
        print(f"could not run: missing field {e}")
        sys.exit(3)


if __name__ == "__main__":
    main()

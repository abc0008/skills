"""calc.py - units, arithmetic and conversions for Gated-Loop-JonBot.

The agent writes formulas, inputs and sources. This file does the sums, checks the
units, works out worst cases and decides whether each limit in the spec is met.
Conversion factors are exact fractions. Python 3.8+, standard library only.
"""
import ast
import itertools
import json
import math
import os
import re
from decimal import Decimal
from fractions import Fraction as F


class Bad(Exception):
    """Something the agent has to fix, said in plain words."""


# -------------------------------------------------------------------- units

NONE = (F(0),) * 7  # metre, kilogram, second, ampere, kelvin, mole, candela


def dims(**k):
    return tuple(F(k.get(n, 0)) for n in ("m", "kg", "s", "A", "K", "mol", "cd"))


FORCE, PRESSURE, ENERGY, POWER = dims(m=1, kg=1, s=-2), dims(m=-1, kg=1, s=-2), dims(m=2, kg=1, s=-2), dims(m=2, kg=1, s=-3)
VOLT, OHM = dims(m=2, kg=1, s=-3, A=-1), dims(m=2, kg=1, s=-3, A=-2)
G0, LB, INCH = F("9.80665"), F("0.45359237"), F("0.0254")
LBF, FOOT, GAL = LB * G0, INCH * 12, INCH ** 3 * 231

UNITS = {}
for name, size, d in (("m", 1, dims(m=1)), ("g", F(1, 1000), dims(kg=1)), ("s", 1, dims(s=1)), ("A", 1, dims(A=1)), ("K", 1, dims(K=1)),
                      ("mol", 1, dims(mol=1)), ("cd", 1, dims(cd=1)), ("N", 1, FORCE), ("Pa", 1, PRESSURE), ("J", 1, ENERGY), ("W", 1, POWER),
                      ("Hz", 1, dims(s=-1)), ("V", 1, VOLT), ("ohm", 1, OHM), ("C", 1, dims(A=1, s=1)), ("F", 1, dims(m=-2, kg=-1, s=4, A=2)),
                      ("H", 1, dims(m=2, kg=1, s=-2, A=-2)), ("T", 1, dims(kg=1, s=-2, A=-1)), ("L", F(1, 1000), dims(m=3))):
    for prefix, power in (("", 0), ("p", -12), ("n", -9), ("u", -6), ("m", -3), ("c", -2), ("d", -1), ("k", 3), ("M", 6), ("G", 9)):
        UNITS[prefix + name] = (F(size) * F(10) ** power, d)
for bad in ("cd", "C", "F", "pH"):  # a bare C or F is nearly always a temperature, and pH is never picohenry
    UNITS.pop(bad)
UNITS.update({
    "cd": (F(1), dims(cd=1)), "coulomb": (F(1), dims(A=1, s=1)), "farad": (F(1), dims(m=-2, kg=-1, s=4, A=2)),
    "": (F(1), NONE), "1": (F(1), NONE), "%": (F(1, 100), NONE), "ppm": (F(1, 10 ** 6), NONE), "rad": (F(1), NONE),
    "deg": (F(math.pi) / 180, NONE), "rev": (F(2 * math.pi), NONE), "each": (F(1), NONE), "cycles": (F(1), NONE),
    "min": (F(60), dims(s=1)), "h": (F(3600), dims(s=1)), "hr": (F(3600), dims(s=1)), "day": (F(86400), dims(s=1)),
    "rpm": (F(2 * math.pi) / 60, dims(s=-1)), "t": (F(1000), dims(kg=1)), "ha": (F(10000), dims(m=2)),
    "in": (INCH, dims(m=1)), "ft": (FOOT, dims(m=1)), "yd": (FOOT * 3, dims(m=1)), "mi": (FOOT * 5280, dims(m=1)), "mil": (INCH / 1000, dims(m=1)),
    "um": (F(1, 10 ** 6), dims(m=1)), "micron": (F(1, 10 ** 6), dims(m=1)), "nmi": (F(1852), dims(m=1)), "acre": (F("4046.8564224"), dims(m=2)),
    "lbm": (LB, dims(kg=1)), "ozm": (LB / 16, dims(kg=1)), "slug": (LBF / FOOT, dims(kg=1)), "grain": (LB / 7000, dims(kg=1)),
    "lbf": (LBF, FORCE), "ozf": (LBF / 16, FORCE), "kip": (LBF * 1000, FORCE), "kgf": (G0, FORCE), "dyn": (F(1, 10 ** 5), FORCE),
    "psi": (LBF / INCH ** 2, PRESSURE), "ksi": (LBF * 1000 / INCH ** 2, PRESSURE), "psf": (LBF / FOOT ** 2, PRESSURE), "ksf": (LBF * 1000 / FOOT ** 2, PRESSURE),
    "bar": (F(10 ** 5), PRESSURE), "mbar": (F(100), PRESSURE), "atm": (F(101325), PRESSURE), "torr": (F(101325, 760), PRESSURE),
    "mmHg": (F("133.322387415"), PRESSURE), "inHg": (F("133.322387415") * F("25.4"), PRESSURE), "inH2O": (F("249.08891"), PRESSURE), "ftH2O": (F("2989.06692"), PRESSURE),
    "BTU": (F("1055.05585262"), ENERGY), "cal": (F("4.184"), ENERGY), "kcal": (F(4184), ENERGY), "Wh": (F(3600), ENERGY), "kWh": (F(3600000), ENERGY),
    "hp": (LBF * FOOT * 550, POWER), "hp_metric": (G0 * 75, POWER), "ton_refrig": (F("1055.05585262") * 12000 / 3600, POWER),
    "degR": (F(5, 9), dims(K=1)), "delta_degC": (F(1), dims(K=1)), "delta_degF": (F(5, 9), dims(K=1)),
    "gal_us": (GAL, dims(m=3)), "gal_imp": (F("0.00454609"), dims(m=3)), "qt_us": (GAL / 4, dims(m=3)), "floz_us": (GAL / 128, dims(m=3)),
    "bbl": (GAL * 42, dims(m=3)), "cfm": (FOOT ** 3 / 60, dims(m=3, s=-1)), "gpm_us": (GAL / 60, dims(m=3, s=-1)), "gpm_imp": (F("0.00454609") / 60, dims(m=3, s=-1)),
    "ton_us": (LB * 2000, dims(kg=1)), "ton_uk": (LB * 2240, dims(kg=1)), "tonf_us": (LBF * 2000, FORCE),
    "mph": (FOOT * 5280 / 3600, dims(m=1, s=-1)), "kph": (F(1000, 3600), dims(m=1, s=-1)), "knot": (F(1852, 3600), dims(m=1, s=-1)),
    "cP": (F(1, 1000), dims(m=-1, kg=1, s=-1)), "cSt": (F(1, 10 ** 6), dims(m=2, s=-1)), "pcf": (LB / FOOT ** 3, dims(kg=1, m=-3)), "kN": (F(1000), FORCE)})
OFFSETS = {"degC": (F(1), F("273.15")), "degF": (F(5, 9), F("459.67"))}
UNCLEAR = {
    "lb": "lbm (mass) or lbf (force)", "lbs": "lbm (mass) or lbf (force)", "pound": "lbm (mass) or lbf (force)", "pounds": "lbm (mass) or lbf (force)",
    "oz": "ozm (mass), ozf (force) or floz_us (volume)", "ton": "ton_us, ton_uk, tonf_us, ton_refrig, or t for a metric tonne", "tons": "ton_us, ton_uk, tonf_us, ton_refrig, or t for a metric tonne",
    "gal": "gal_us or gal_imp", "gpm": "gpm_us or gpm_imp", "C": "degC for a temperature, delta_degC for a difference, or coulomb",
    "F": "degF for a temperature, delta_degF for a difference, or farad",
    "psig": "psi, with atmospheric pressure as an input of its own", "psia": "psi, and say it is absolute in the title",
    "barg": "bar, with atmospheric pressure as an input of its own", "bara": "bar, and say it is absolute in the title"}
SAME = {"°C": "degC", "°F": "degF", "°R": "degR", "℃": "degC", "℉": "degF", "°": "deg", "Ω": "ohm", "µm": "um", "μm": "um", "sec": "s", "inch": "in",
        "inches": "in", "feet": "ft", "foot": "ft", "hour": "h", "hours": "h", "minutes": "min", "seconds": "s", "Btu": "BTU", "btu": "BTU", "l": "L", "kips": "kip",
        "KPa": "kPa", "Mpa": "MPa", "RPM": "rpm", "percent": "%", "lbf/in2": "psi", '"': "in", "'": "ft", "sq": "sq"}
SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def unit(text):
    """'kg/(m*s^2)' to (size in SI, dimensions). Temperatures with an offset are handled in to_si."""
    src = str(text or "").strip()
    src = SAME.get(src, src)
    if src in OFFSETS:
        return OFFSETS[src][0], dims(K=1)
    s = re.sub(r"([⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+)", lambda m: "^" + m.group(1).translate(SUPER), src).replace("**", "^").replace("·", "*").replace("⋅", "*").replace("×", "*")
    s = re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", "*", s)
    tokens, i = re.findall(r"[A-Za-z%°ΩµμI_][A-Za-z%0-9_°ΩµμI]*|\^\(?-?\d+(?:/\d+)?\)?|[*/()]|\d+|\S", s), 0

    def product():
        nonlocal i
        size, d = power()
        while i < len(tokens) and tokens[i] not in (")",):
            op = tokens[i] if tokens[i] in "*/" else "*"
            i += tokens[i] in "*/"
            a, b = power()
            size, d = (size * a, tuple(x + y for x, y in zip(d, b))) if op == "*" else (size / a, tuple(x - y for x, y in zip(d, b)))
        return size, d

    def power():
        nonlocal i
        if i >= len(tokens):
            raise Bad(f"the unit '{text}' is cut off")
        t, i = tokens[i], i + 1
        if t == "(":
            size, d = product()
            i += 1
        else:
            size, d = one(t)
        if i < len(tokens) and tokens[i].startswith("^"):
            n, i = F(tokens[i].strip("^()")), i + 1
            size = size ** int(n) if n.denominator == 1 else F(float(size) ** float(n))
            d = tuple(x * n for x in d)
        return size, d

    def one(t):
        m = None
        name = SAME.get(t, t)
        if name not in UNITS and name not in UNCLEAR:
            m = re.fullmatch(r"([A-Za-z_]+?)(\d)", name)  # mm2, ft3
            name = SAME.get(m.group(1), m.group(1)) if m else name
        if name in OFFSETS:
            raise Bad(f"'{text}': inside a combined unit a temperature is a difference, so write delta_{name}")
        if name in UNCLEAR:
            raise Bad(f"'{name}' can mean different things. Write {UNCLEAR[name]}")
        if name not in UNITS:
            raise Bad(f"unknown unit '{t}' in '{text}'")
        size, d = UNITS[name]
        n = int(m.group(2)) if m else 1
        return size ** n, tuple(x * n for x in d)

    if not tokens:
        return UNITS[""]
    out = product()
    if i < len(tokens):
        raise Bad(f"cannot read the unit '{text}'")
    return out


def num(v):
    """Numbers as written, exactly: 25.40, '1/2', '3 1/2', '1,200'."""
    if isinstance(v, bool) or v is None:
        raise Bad(f"'{v}' is not a number")
    s = str(v).replace(",", "").replace("−", "-").strip()
    m = re.fullmatch(r"(-?)(?:(\d+)[ -])?(\d+)/(\d+)", s)
    try:
        if m:
            return (F(int(m.group(2) or 0)) + F(int(m.group(3)), int(m.group(4)))) * (-1 if m.group(1) else 1)
        return F(Decimal(s))
    except (ArithmeticError, ValueError):
        raise Bad(f"'{v}' is not a number")


def to_si(value, u):
    name = SAME.get(str(u or "").strip(), str(u or "").strip())
    if name in OFFSETS:
        return (value + OFFSETS[name][1]) * OFFSETS[name][0]
    return value * unit(u)[0]


def from_si(value, u):
    name = SAME.get(str(u or "").strip(), str(u or "").strip())
    if name in OFFSETS:
        size, zero = OFFSETS[name]
        return value / (size if isinstance(value, F) else float(size)) - (zero if isinstance(value, F) else float(zero))
    size = unit(u)[0]
    return value / (size if isinstance(value, F) else float(size))


def linear(u):
    """What a page needs to convert SI to this unit: value / size - zero."""
    name = SAME.get(str(u or "").strip(), str(u or "").strip())
    return [float(x) for x in OFFSETS[name]] if name in OFFSETS else [float(unit(u)[0]), 0.0]


def show_dims(d):
    s = " ".join(n + (f"^{p}" if p != 1 else "") for n, p in zip(("m", "kg", "s", "A", "K", "mol", "cd"), d) if p)
    return s or "no unit"


def nice(x, digits=6):
    """A readable number, without losing anything that matters."""
    x = float(x)
    if x == 0 or not math.isfinite(x):
        return "0" if x == 0 else str(x)
    if 1e-4 <= abs(x) < 1e9:
        s = f"{x:.{max(0, digits - 1 - math.floor(math.log10(abs(x))))}f}"
        s = s.rstrip("0").rstrip(".") if "." in s else s
        whole, dot, rest = s.partition(".")
        return (f"{int(whole):,}" if whole not in ("-0", "0") else whole) + dot + rest
    return f"{x:.{digits - 1}e}"


# ----------------------------------------------------------------- formulas

FUNCS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
         "exp": math.exp, "log": math.log, "log10": math.log10, "abs": abs, "min": min, "max": max}
OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "^"}


def parse(text):
    """A formula to a small tree. Only arithmetic is allowed, and no unexplained numbers."""
    def go(n):
        if isinstance(n, ast.Expression):
            return go(n.body)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return [OPS[type(n.op)], go(n.left), go(n.right)]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return ["neg", go(n.operand)] if isinstance(n.op, ast.USub) else go(n.operand)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            if n.value != int(n.value) and n.value not in (0.5, 0.25, 1.5) or abs(n.value) > 100:
                raise Bad(f"the number {n.value} in '{text}' needs a name and a source, so make it an input")
            return ["n", n.value]
        if isinstance(n, ast.Name):
            return ["pi"] if n.id == "pi" else ["v", n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCS and n.args and not n.keywords:
            return ["f", n.func.id] + [go(a) for a in n.args]
        raise Bad(f"'{text}' can only use + - * / ** and {', '.join(FUNCS)}")
    try:
        return go(ast.parse(str(text).replace("^", "**").strip(), mode="eval"))
    except SyntaxError:
        raise Bad(f"cannot read the formula '{text}'")


def names(tree):
    return [tree[1]] if tree[0] == "v" else [x for t in tree[1:] if isinstance(t, list) for x in names(t)]


def value(tree, env):
    """The arithmetic alone, in SI."""
    op = tree[0]
    if op == "n":
        return float(tree[1])
    if op == "pi":
        return math.pi
    if op == "v":
        return env[tree[1]]
    if op == "f":
        return FUNCS[tree[1]](*[value(t, env) for t in tree[2:]])
    a = [value(t, env) for t in tree[1:]]
    return -a[0] if op == "neg" else a[0] + a[1] if op == "+" else a[0] - a[1] if op == "-" else a[0] * a[1] if op == "*" else a[0] / a[1] if op == "/" else a[0] ** a[1]


def shape(tree, env, text):
    """The dimensions of a formula. Adding metres to newtons stops here."""
    op = tree[0]
    if op in ("n", "pi"):
        return NONE
    if op == "v":
        return env[tree[1]]
    if op == "f":
        d = [shape(t, env, text) for t in tree[2:]]
        if tree[1] in ("abs", "min", "max", "atan2"):
            if len(set(d)) > 1:
                raise Bad(f"{tree[1]} in '{text}' mixes {' and '.join(show_dims(x) for x in d)}")
            return NONE if tree[1] == "atan2" else d[0]
        if tree[1] == "sqrt":
            return tuple(x / 2 for x in d[0])
        if d[0] != NONE:
            raise Bad(f"{tree[1]} in '{text}' needs a plain number, not {show_dims(d[0])}")
        return NONE
    d = [shape(t, env, text) for t in tree[1:]]
    if op == "neg":
        return d[0]
    if op in "+-":
        if d[0] != d[1]:
            raise Bad(f"'{text}' adds or subtracts {show_dims(d[0])} and {show_dims(d[1])}")
        return d[0]
    if op == "^":
        if d[1] != NONE:
            raise Bad(f"a power in '{text}' has a unit")
        if d[0] == NONE:
            return NONE
        if names(tree[2]):
            raise Bad(f"in '{text}', something with a unit is raised to a power that can vary")
        n = F(value(tree[2], {})).limit_denominator(100)
        return tuple(x * n for x in d[0])
    return tuple(x + y if op == "*" else x - y for x, y in zip(*d))


# --------------------------------------------------------- limits in the spec

NUMBER = re.compile(r"(?:(?<![\w.])|(?<=\d[xX×]))(?:\d+[ -]\d+/\d+|\d+/\d+|(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?(?!\d)")


def numbers(text):
    """Every number written in a piece of text, exactly, with its sign. '-20' is minus 20, '10-20' is 10 and 20."""
    text, out = str(text).replace("−", "-"), []
    for m in NUMBER.finditer(text):
        i = m.start()
        minus = i > 0 and text[i - 1] == "-" and (i == 1 or text[i - 2] in " \t\n([|,;:/'\"")
        try:
            out.append(-num(m.group(0)) if minus else num(m.group(0)))
            if "/" in m.group(0):  # '12/15 kN' may be two figures rather than a fraction
                out += [num(x) for x in re.findall(r"\d+", m.group(0))]
        except Bad:
            pass
    return out


def bounds(limit):
    """(low, high) in SI, exactly, with None for an open side."""
    u = limit.get("unit", "")
    if "value" in limit:
        v = num(limit["value"])
        if "plus" in limit or "minus" in limit:
            plus, minus = num(limit.get("plus", limit.get("minus", 0))), num(limit.get("minus", limit.get("plus", 0)))
            return to_si(v - abs(minus), u), to_si(v + abs(plus), u)
        return to_si(v, u), to_si(v, u)
    return tuple(to_si(num(limit[k]), u) if k in limit else None for k in ("min", "max"))


def is_plain(limit):
    return "value" in limit and "plus" not in limit and "minus" not in limit


def precision(v):
    """Half of the last digit written: 25.4 is good to 0.05. Fractions count as exact to 1/128."""
    s = str(v)
    if "/" in s:
        return F(1, 128)
    return F(Decimal((0, (5,), Decimal(s.replace(",", "")).as_tuple().exponent - 1)))


def say(limit):
    u = (" " + limit["unit"]) if limit.get("unit") else ""
    if "value" in limit:
        p, m = limit.get("plus"), limit.get("minus")
        band = "" if p is None and m is None else f" ± {p}" if p is not None and (m is None or str(p) == str(m)) else f" +{p or 0} / -{m or 0}"
        return f"{limit['value']}{band}{u}"
    if "min" in limit and "max" in limit:
        return f"{limit['min']} to {limit['max']}{u}"
    return f"at most {limit['max']}{u}" if "max" in limit else f"at least {limit['min']}{u}"


def has_unit(words, u):
    """Does the text give a number in exactly this unit? 'kN' is not 'N', 'mm' is not 'mm2', and 'in the wall' is not inches."""
    words = words.translate(SUPER)
    for name in {u, u.replace("_us", ""), u.replace("_imp", ""), u.replace("delta_deg", "°")} | {k for k, v in SAME.items() if v == u}:
        core = r"[\s^*·⋅×-]*".join(re.escape(ch) for ch in name.translate(SUPER) if ch not in "^*· ")
        if core and re.search(r"[\d.][\s(\[-]*" + core + r"(?![A-Za-z0-9^µ])(?!\s*[/·⋅*])(?!-[A-Za-z])", words):
            return True
    return False


def check_limit(limit, quote, unit_words=None):
    """The limit must be the one in the spec's own words. Returns what is wrong."""
    bad = []
    keys = [k for k in ("min", "max", "value", "plus", "minus") if k in limit]
    if not set(keys) & {"min", "max", "value"}:
        return ["a limit needs 'min', 'max' or 'value'"]
    there = numbers(quote)
    for k in keys:
        try:
            v = num(limit[k])
            if v != 0 and (v not in there if k in ("min", "max", "value") else abs(v) not in [abs(x) for x in there]):
                bad.append(f"{k} {limit[k]} is not a number in the quoted words. Keep the spec's own figures, and convert later")
        except Bad as e:
            bad.append(str(e))
    try:
        low, high = bounds(limit)
        if low is not None and high is not None and low > high:
            bad.append("the low end is above the high end")
    except Bad as e:
        bad.append(str(e))
    u = str(limit.get("unit", ""))
    if u and unit_words is None:
        if not has_unit(quote, u):
            bad.append(f"the unit {u} is not in the quoted words. If the spec writes it another way, or somewhere else, copy those words into 'unit_words'")
    return bad


# ------------------------------------------------------------- the whole sum

def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f, parse_float=Decimal)
    except OSError:
        return {}
    except ValueError as e:
        raise Bad(f"{os.path.basename(path)} is not valid JSON: {e}")


CORNERS = 12


def work(doc, requirements, confirmed=None, read=None):
    """Do all the sums. Returns everything the gate and the page need.

    confirmed: assumptions a person has vouched for, {id: 'value unit'}
    read:      a function giving the text of a project file, to look for numbers in the deliverable
    """
    confirmed, reqs = confirmed or {}, {r["id"]: r for r in requirements}
    out = {"inputs": [], "steps": [], "conversions": [], "results": {}, "problems": {}, "order": []}
    env, shapes, trees, varies = {}, {}, {}, {}

    def wrong(where, why):
        out["problems"].setdefault(where, []).append(str(why))

    for kind in ("inputs", "assumptions"):
        for x in doc.get(kind) or []:
            i = x.get("id", "?")
            try:
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", i) or i in FUNCS or i == "pi":
                    raise Bad("an id is a plain name such as F_max")
                if i in env:
                    raise Bad("this id is used twice")
                exact, u = num(x["value"]), x.get("unit", "")
                env[i], shapes[i] = float(to_si(exact, u)), unit(u)[1]
                row = {"id": i, "kind": kind[:-1], "title": x.get("title", i), "value": str(x["value"]), "unit": u, "si": env[i], "scale": linear(u), "why": x.get("why", ""), "source": x.get("source", "")}
                if kind == "inputs":
                    r = reqs.get(x.get("requirement"))
                    if r:
                        words = " ".join([r["quote"]] + (r.get("also") or []))
                        if exact not in numbers(words) and exact != 0:
                            wrong(i, f"{x['value']} is not a number in {r['id']}. Use the spec's figure, in the spec's unit")
                        if u and u != str((r.get("limit") or {}).get("unit", "")) and not has_unit(words, u):
                            wrong(i, f"{r['id']} does not give this in {u}")
                        lim = r.get("limit") or {}
                        if ("plus" in lim or "minus" in lim) and num(lim["value"]) == exact:
                            a, b = bounds(lim)
                            if not ("low" in x and "high" in x) or to_si(num(x["low"]), u) > a or to_si(num(x["high"]), u) < b:
                                wrong(i, f"the spec allows {say(lim)}, so 'low' and 'high' must cover that whole range")
                        row.update(requirement=r["id"], source=f"{r['id']}, in the spec")
                    elif not str(x.get("source", "")).strip():
                        wrong(i, "say where this comes from: 'requirement' for the spec, 'source' for a standard or datasheet with the page. If nobody gave it, it is an assumption")
                else:
                    if len(str(x.get("why", "")).split()) < 3:
                        wrong(i, "say why this is a fair assumption")
                    vouched = confirmed.get(i) == f"{x['value']} {u}".strip()
                    row["confirmed"] = vouched
                    if not vouched and not ("low" in x and "high" in x):
                        wrong(i, "how wrong could it be? Give 'low' and 'high', or have the person confirm it")
                if "low" in x and "high" in x:
                    lo, hi = float(to_si(num(x["low"]), u)), float(to_si(num(x["high"]), u))
                    if not lo <= env[i] <= hi:
                        wrong(i, "the value is not between low and high")
                    row.update(low=str(x["low"]), high=str(x["high"]), low_si=lo, high_si=hi)
                    if not row.get("confirmed"):
                        varies[i] = (lo, hi)
                out["inputs"].append(row)
            except KeyError as e:
                wrong(i, f"{e} is missing")
            except Bad as e:
                wrong(i, e)

    needs = {}
    for x in doc.get("steps") or []:
        i = x.get("id", "?")
        try:
            if i in env:
                raise Bad("this id is used twice")
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", i) or i in FUNCS or i == "pi":
                raise Bad("an id is a plain name such as sigma_max")
            tree, u = parse(x["formula"]), x.get("unit", "")
            missing = sorted({n for n in names(tree) if n not in env})
            if missing:
                raise Bad(f"uses {', '.join(missing)}, which is not an input or an earlier step")
            d = shape(tree, shapes, x["formula"])
            if d != unit(u)[1]:
                raise Bad(f"the formula gives {show_dims(d)}, but {u or 'no unit'} is {show_dims(unit(u)[1])}")
            env[i], shapes[i], trees[i] = value(tree, env), d, tree
            needs[i] = sorted({n for m in names(tree) for n in ([m] if m not in needs else needs[m])})
            row = {"id": i, "title": x.get("title", i), "formula": x["formula"], "tree": tree, "unit": u, "si": env[i], "scale": linear(u),
                   "result": nice(from_si(env[i], u)), "explain": x.get("explain", ""), "source": x.get("source", ""), "needs": needs[i]}
            out["steps"].append(row)
            out["order"].append(i)
            if not str(x.get("source", "")).strip():
                wrong(i, "say where the formula comes from ('source'), such as a standard, a textbook or first principles")
            if len(str(x.get("explain", "")).split()) < 4:
                wrong(i, "explain in plain words what this works out ('explain')")
            if x.get("check"):
                second = parse(x["check"])
                gone = sorted({n for n in names(second) if n not in env})
                if gone:
                    raise Bad(f"the second method uses {', '.join(gone)}, which is not known yet")
                if i in names(second):
                    raise Bad("the second method uses the answer it is meant to check")
                if json.dumps(second) == json.dumps(tree):
                    raise Bad("the second method is the same formula again")
                if shape(second, shapes, x["check"]) != d:
                    raise Bad("the second method gives a different kind of quantity")
                got, within = value(second, env), float(num(x.get("within", "0.001")))
                gap = abs(got - env[i]) / (abs(env[i]) or 1)
                row["check"] = {"formula": x["check"], "tree": second, "si": got, "result": nice(from_si(got, u)), "gap": gap, "within": within, "ok": gap <= within,
                                "explain": x.get("check_explain", "")}
                if gap > within:
                    wrong(i, f"two methods disagree: {row['result']} and {row['check']['result']} {u}")
                if within > 0.05:
                    wrong(i, "'within' is above 5%, which is too loose to be a check")
        except KeyError as e:
            wrong(i, f"{e} is missing")
        except (Bad, ZeroDivisionError, ValueError, OverflowError) as e:
            wrong(i, e if isinstance(e, Bad) else f"the arithmetic fails: {e}")

    def spread(step):
        """The lowest and highest answer over every combination of low and high."""
        used = [n for n in needs[step] if n in varies]
        if not used:
            return env[step], env[step], [], True
        chain, every = [s for s in out["order"] if s == step or s in reach(step)], len(used) <= CORNERS
        cases = itertools.product((0, 1), repeat=len(used)) if every else \
            [tuple(int(j == k) for j in range(len(used))) for k in range(len(used))] + [tuple(int(j != k) for j in range(len(used))) for k in range(len(used))] + [(0,) * len(used), (1,) * len(used)]
        seen = [(env[step], None)]
        for case in cases:
            e = dict(env, **{n: varies[n][c] for n, c in zip(used, case)})
            try:
                for s in chain:
                    e[s] = value(trees[s], e)
                seen.append((e[step], case))
            except (ArithmeticError, ValueError):
                seen.append((math.nan, case))
        if any(x != x for x, _ in seen):
            return math.nan, math.nan, used, every
        return min(x for x, _ in seen), max(x for x, _ in seen), used, every

    def reach(step):
        direct = [n for n in names(trees[step]) if n in trees]
        return set(direct) | {m for n in direct for m in reach(n)}

    def appears(i, x, wanted, label):
        """The number in the deliverable must be the number that was proven."""
        places = x.get("appears")
        if not places:
            wrong(i, "say where this ends up ('appears': [{'file': ..., 'text': ...}]), so the deliverable can be checked too")
            return []
        for p in places:
            text = read(p.get("file", "")) if read else None
            squash = lambda s: re.sub(r"\s+", " ", s or "").strip()
            if text is None:
                wrong(i, f"cannot read {p.get('file')}")
            elif not p.get("text") or squash(p["text"]) not in squash(text):
                wrong(i, f"'{p.get('text')}' is not in {p.get('file')}")
            else:
                wrong_ones = wanted(numbers(p["text"]))
                if wrong_ones:
                    wrong(i, f"{p['file']} says '{p['text']}', which does not contain {label} {wrong_ones}")
        return places

    for x in doc.get("results") or []:
        rid, step = x.get("requirement"), x.get("step")
        r = reqs.get(rid)
        if not r or not r.get("limit"):
            wrong(str(rid), "a result must point at a requirement that has a limit")
            continue
        if step not in trees:
            why = "; ".join(out["problems"].get(step, []))
            wrong(rid, f"step '{step}' does not work: {why}" if why else f"there is no step '{step}'")
            continue
        row = next(s for s in out["steps"] if s["id"] == step)
        if not row.get("check") and len(str(x.get("no_check", "")).split()) < 4:
            wrong(rid, f"{step} decides this, so give it a second method ('check'), or say why there is none ('no_check')")
        try:
            low, high = bounds(r["limit"])
            if unit(r["limit"].get("unit", ""))[1] != shapes[step]:
                raise Bad(f"{step} is {show_dims(shapes[step])}, but {rid} is about {show_dims(unit(r['limit'].get('unit', ''))[1])}")
            if is_plain(r["limit"]):
                slack = precision(r["limit"]["value"])
                v = num(r["limit"]["value"])
                low, high = to_si(v - slack, r["limit"].get("unit", "")), to_si(v + slack, r["limit"].get("unit", ""))
            low, high = (None if b is None else float(b) for b in (low, high))
            lo, hi, used, every = spread(step)
            fits = lambda a: a == a and (low is None or a >= low - abs(low) * 1e-12) and (high is None or a <= high + abs(high) * 1e-12)
            u = r["limit"].get("unit", "")
            room = [gap / abs(b) for b, gap in ((low, lo - low if low is not None else 0), (high, high - hi if high is not None else 0)) if b]  # at the worst combination
            ok, always = fits(env[step]), fits(lo) and fits(hi)
            res = {"requirement": rid, "step": step, "needed": say(r["limit"]), "unit": u, "scale": linear(u), "low": low, "high": high, "si": env[step],
                   "got": f"{nice(from_si(env[step], u))} {u}".strip(), "ok": ok and always, "nominal": ok, "always": always,
                   "margin": min(room) if room and min(room) == min(room) else None, "no_check": x.get("no_check", ""), "varied": used, "every": every,
                   "worst": [f"{nice(from_si(v, u))}" for v in (lo, hi)] if used else None}
            res["appears"] = appears(rid, x, lambda ns: [] if any(abs(float(to_si(n, u)) - env[step]) <= abs(env[step]) * 0.005 for n in ns) else [res["got"]], "the proven value") if x.get("appears") else []
            if not ok:
                wrong(rid, f"needs {res['needed']}, got {res['got']}")
            elif not always:
                wrong(rid, f"{res['got']} is fine, but it runs from {res['worst'][0]} to {res['worst'][1]} {u} as {', '.join(used)} vary, and that breaks {res['needed']}")
            out["results"][rid] = res
        except Bad as e:
            wrong(rid, e)

    for x in doc.get("conversions") or []:
        rid = x.get("requirement")
        r = reqs.get(rid)
        if not r or not r.get("limit"):
            wrong(str(rid), "a conversion must point at a requirement that has a limit")
            continue
        try:
            a, b = r["limit"], {k: x[k] for k in ("min", "max", "value", "plus", "minus", "unit") if k in x}
            if unit(a.get("unit", ""))[1] != unit(b.get("unit", ""))[1]:
                raise Bad(f"{a.get('unit')} cannot be converted to {b.get('unit')}")
            (al, ah), (bl, bh), u = bounds(a), bounds(b), b.get("unit", "")
            row = {"requirement": rid, "title": x.get("title", ""), "from": say(a), "from_unit": str(a.get("unit", "")), "to": say(b), "unit": u, "why": x.get("why", ""),
                   "exact": [None if v is None else nice(from_si(v, u), 9) for v in (al, ah)], "low": None if al is None else float(al), "high": None if ah is None else float(ah),
                   "new_low": None if bl is None else float(bl), "new_high": None if bh is None else float(bh), "scale": linear(u)}
            if is_plain(a):
                if not is_plain(b):
                    raise Bad("the spec gives no tolerance here, so do not add one. Ask the person if one is needed")
                slack = abs(to_si(num(a["value"]) + precision(a["value"]), a.get("unit", "")) - al)
                row["error"], row["plain"] = nice(float(from_si(bl, u) - from_si(al, u)), 3), True
                if abs(bl - al) > slack:
                    raise Bad(f"{row['to']} is {row['error']} {u} away from {row['from']}, more than the figure in the spec allows. Exactly it is {row['exact'][0]} {u}")
            else:
                if is_plain(b):
                    raise Bad("the tolerance in the spec is missing after conversion")
                for name, old, new, over in (("lower", al, bl, lambda: bl < al), ("upper", ah, bh, lambda: bh > ah)):
                    if (old is None) != (new is None):
                        raise Bad(f"the spec {'has' if old is not None else 'has no'} {name} limit here, and the conversion {'dropped it' if old is not None else 'added one'}")
                    if old is not None and over():
                        raise Bad(f"{row['to']} lets through values the spec forbids: the {name} limit is exactly {row['exact'][0 if name == 'lower' else 1]} {u}. Round towards the inside")
                lost = 1 - float((bh - bl) / (ah - al)) if None not in (al, ah) and ah != al else max(float(abs(n - o) / abs(o)) for o, n in ((al, bl), (ah, bh)) if o)
                row["lost"], many = lost, None not in (al, ah)
                if lost > (0.05 if many else 0.01) and len(str(x.get("why", "")).split()) < 4:
                    raise Bad(f"rounding makes this {lost:.1%} tighter than the spec asks. Keep more digits, or say why ('why')")
            absent = lambda k, ns: num(b[k]) not in ns if k in ("min", "max", "value") else abs(num(b[k])) not in [abs(n) for n in ns]
            row["appears"] = appears(rid, x, lambda ns: [str(b[k]) for k in ("min", "max", "value", "plus", "minus") if k in b and num(b[k]) != 0 and absent(k, ns)], "the converted")
            row["ok"] = True
            out["conversions"].append(row)
        except (Bad, KeyError) as e:
            wrong(rid, e if isinstance(e, Bad) else f"{e} is missing")
    return out


def judge(done, rid):
    """Is this requirement met by the calculation? (ok, what happened, how it was worked out)"""
    res, conv = done["results"].get(rid), [c for c in done["conversions"] if c["requirement"] == rid]
    steps, chain, todo = {s["id"]: s for s in done["steps"]}, set(), [res["step"]] if res else []
    while todo:
        n = todo.pop()
        if n not in chain:
            chain.add(n)
            todo += names(steps[n]["tree"]) if n in steps else []
    bad = [p if w == rid else f"{w}: {p}" for w, ps in done["problems"].items() if w == rid or w in chain for p in ps]
    if bad:
        return False, "; ".join(bad)
    if not res and not conv:
        return False, "not worked out yet"
    return True, "; ".join(([res["got"]] if res else []) + [c["to"] for c in conv])

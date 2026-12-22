"""page.py - writes verifyANDexplain.html from the record of a run.

Nobody edits the page by hand. It is one file with nothing to download, and it
repeats every calculation in the reader's own browser, separately from calc.py.
"""
import html
import json

import calc

GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
         "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Delta": "Δ", "Sigma": "Σ", "Phi": "Φ", "Omega": "Ω", "lam": "λ"}


def e(x):
    return html.escape(str(x), quote=True)


def pretty_unit(u):
    u = {"degC": "°C", "degF": "°F", "deg": "°", "delta_degC": "°C", "delta_degF": "°F", "ohm": "Ω", "um": "µm"}.get(u, u or "")
    out, i = "", 0
    while i < len(u):
        if u[i] == "^":
            j = i + 1
            while j < len(u) and u[j] in "-0123456789":
                j += 1
            out += u[i + 1:j].translate(str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"))
            i = j
        else:
            out += "·" if u[i] == "*" else u[i]
            i += 1
    return out.replace("_us", " (US)").replace("_imp", " (imp)")


def with_unit(v, u):
    return f"{v}{'' if u in ('%', 'deg') else ' '}{pretty_unit(u)}".strip()


def cap(text):
    text = str(text)
    return text[:1].upper() + text[1:]


def amount(text, u):
    """'-4 to 140 degF' with its unit in a readable form."""
    return with_unit(text[:-len(u) - 1], u) if u and text.endswith(" " + u) else text


def symbol(name):
    base, _, sub = name.partition("_")
    m = lambda s: f"<mi>{e(GREEK.get(s, s))}</mi>"
    return f"<msub>{m(base)}<mi mathvariant='normal'>{e(sub.replace('_', ','))}</mi></msub>" if sub else m(base)


def math(tree, leaf):
    """A formula as MathML. leaf draws a name, either as a symbol or as its number."""
    op, atom = tree[0], ("n", "v", "pi", "f")
    wrap = lambda t, when: f"<mrow><mo>(</mo>{math(t, leaf)}<mo>)</mo></mrow>" if when else math(t, leaf)
    if op == "n":
        return f"<mn>{e(calc.nice(tree[1]))}</mn>"
    if op == "pi":
        return "<mi>π</mi>"
    if op == "v":
        return leaf(tree[1])
    if op == "f":
        inside = "<mo>,</mo>".join(math(t, leaf) for t in tree[2:])
        return f"<msqrt>{inside}</msqrt>" if tree[1] == "sqrt" else f"<mrow><mo>|</mo>{inside}<mo>|</mo></mrow>" if tree[1] == "abs" else \
            f"<mrow><mi mathvariant='normal'>{ {'log': 'ln'}.get(tree[1], tree[1])}</mi><mo>(</mo>{inside}<mo>)</mo></mrow>"
    if op == "neg":
        return f"<mrow><mo>−</mo>{wrap(tree[1], tree[1][0] in '+-')}</mrow>"
    a, b = tree[1], tree[2]
    if op == "/":
        return f"<mfrac>{'<mrow>' + math(a, leaf) + '</mrow>'}{'<mrow>' + math(b, leaf) + '</mrow>'}</mfrac>"
    if op == "^":
        return f"<msup>{wrap(a, a[0] not in atom or leaf is not None and a[0] == 'v' and getattr(leaf, 'numbers', False))}<mrow>{math(b, leaf)}</mrow></msup>"
    if op == "*":
        return f"<mrow>{wrap(a, a[0] in ('+', '-', 'neg'))}<mo>·</mo>{wrap(b, b[0] in ('+', '-', 'neg'))}</mrow>"
    return f"<mrow>{math(a, leaf)}<mo>{'−' if op == '-' else '+'}</mo>{wrap(b, b[0] == 'neg' or op == '-' and b[0] in ('+', '-'))}</mrow>"


def formula(name, tree):
    return f"<math display='block'><mrow>{symbol(name)}<mo>=</mo>{math(tree, symbol)}</mrow></math>"


def substituted(tree, known, answer):
    def leaf(n):
        v, u = known[n]
        return f"<mrow><mn>{e(v)}</mn>" + (f"<mspace width='.2em'/><mtext>{e(pretty_unit(u))}</mtext>" if u else "") + "</mrow>"
    leaf.numbers = True
    return f"<math display='block'><mrow><mo>=</mo>{math(tree, leaf)}<mo>=</mo>{answer}</mrow></math>"


def gauge(r):
    """The limit, the answer, and how far the answer can move."""
    size, zero = r["scale"]
    f = lambda x: x / size - zero
    lo, hi, v = (None if x is None else f(x) for x in (r["low"], r["high"], r["si"]))
    a, b = (calc_float(x) for x in (r["worst"] or [None, None])) if r["worst"] else (v, v)
    marks = [x for x in (lo, hi, v, a, b) if x is not None and x == x]
    left, right = min(marks), max(marks)
    if lo is None:
        left = min(left, 0) if left >= 0 else left
    room = (right - left or abs(right) or 1) * 0.12
    left, right = (left - room if lo is not None or left < 0 else left), right + room
    x = lambda q: 4 + 232 * (q - left) / (right - left)
    ok0, ok1 = x(lo) if lo is not None else 4, x(hi) if hi is not None else 236
    out = f"<rect x='4' y='11' width='232' height='6' rx='3' class='g-no'/><rect x='{ok0:.1f}' y='11' width='{max(ok1 - ok0, 1.5):.1f}' height='6' rx='{0 if ok1 - ok0 < 6 else 3}' class='g-ok'/>"
    if r["worst"] and a == a:
        out += f"<rect x='{x(min(a, b)):.1f}' y='8' width='{max(x(max(a, b)) - x(min(a, b)), 1):.1f}' height='12' class='g-range'/>"
    for q in (lo, hi):
        if q is not None:
            out += f"<path d='M{x(q):.1f} 5v18' class='g-limit'/>"
    out += f"<circle cx='{x(v):.1f}' cy='14' r='4.5' class='g-mark'/>"
    return f"<svg class='gauge' viewBox='0 0 240 28' role='img' aria-label='Needs {e(r['needed'])}, got {e(r['got'])}'>{out}</svg>"


def calc_float(x):
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return float("nan")


CSS = """
:root{--paper:#f6f8f9;--card:#fff;--ink:#15222b;--soft:#51626e;--line:#d6dee3;--blue:#0b5a8a;--wash:#e6f0f6;--ok:#1c6b45;--okw:#e2f1e8;--no:#a8322a;--now:#f9e7e4;--warn:#7d5200;--warnw:#fbefd4}
@media (prefers-color-scheme:dark){:root{--paper:#10181d;--card:#172229;--ink:#e4ecf0;--soft:#9db0bb;--line:#2b3b45;--blue:#7cc0e8;--wash:#1b3240;--ok:#7fcfa2;--okw:#173427;--no:#f0988e;--now:#40211e;--warn:#e9bd66;--warnw:#3a2d12}}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:4rem;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 "Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif}
main,header .in{max-width:60rem;margin:0 auto;padding:0 1.1rem}
header{padding:2.2rem 0 1.4rem}h1{font-size:clamp(1.6rem,5vw,2.3rem);line-height:1.15;margin:.2rem 0 .8rem;letter-spacing:-.015em;text-wrap:balance}
h2{font-size:1.35rem;margin:3rem 0 .3rem;letter-spacing:-.01em}h3{font-size:1.05rem;margin:0}p{margin:.4rem 0;max-width:44rem}.soft{color:var(--soft)}small,.small{font-size:.86rem}
.lead{font-size:1.12rem;max-width:42rem}a{color:var(--blue)}code,.num{font-family:ui-monospace,"SF Mono",Consolas,Menlo,monospace;font-size:.9em;overflow-wrap:anywhere}
nav{position:sticky;top:0;z-index:5;background:var(--paper);border-block:1px solid var(--line);overflow-x:auto}nav div{max-width:60rem;margin:0 auto;padding:0 .6rem;display:flex}
nav a{padding:.75rem .55rem;white-space:nowrap;text-decoration:none;color:var(--soft);font-size:.92rem}nav a:hover,nav a:focus-visible{color:var(--blue)}
.tag{display:inline-block;padding:.12rem .55rem;border-radius:3px;font-size:.84rem;font-weight:600;white-space:nowrap}.ok{background:var(--okw);color:var(--ok)}.no{background:var(--now);color:var(--no)}.warn{background:var(--warnw);color:var(--warn)}.info{background:var(--wash);color:var(--blue)}
.id{font-weight:650;color:var(--blue);text-decoration:none;font-variant-numeric:tabular-nums}
.item{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:1rem 1.1rem;margin:.7rem 0}.item>.top{display:flex;gap:.7rem;align-items:baseline;justify-content:space-between;flex-wrap:wrap}
blockquote{margin:.5rem 0;padding:.1rem 0 .1rem .9rem;border-left:3px solid var(--blue);font-family:Georgia,"Times New Roman",serif;font-size:1.05rem;white-space:pre-wrap}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:.3rem 1.4rem;margin-top:.6rem}.pair>*{min-width:0}@media (max-width:40rem){.pair{grid-template-columns:1fr}}
.k{color:var(--soft);font-size:.86rem;display:block}.big{font-size:1.15rem;font-weight:600;font-variant-numeric:tabular-nums}
.gauge{width:100%;max-width:20rem;height:auto;display:block;margin:.4rem 0}.g-no{fill:var(--line)}.g-ok{fill:var(--ok);opacity:.45}.g-range{fill:var(--ink);opacity:.28}.g-limit{stroke:var(--ink);stroke-width:1.5}.g-mark{fill:var(--ink);stroke:var(--card);stroke-width:1.5}
.math{overflow-x:auto;overflow-y:hidden;padding:.35rem 0;margin:.3rem 0}math{font-size:1.12rem;text-align:left}math[display=block]{margin:.45rem 0;width:max-content}
.scroll{overflow-x:auto;margin:.6rem 0;border:1px solid var(--line);border-radius:6px;background:var(--card)}table{border-collapse:collapse;width:100%;font-size:.93rem}th,td{padding:.55rem .75rem;text-align:left;vertical-align:top;border-top:1px solid var(--line)}thead th{border-top:0;color:var(--soft);font-weight:600;font-size:.86rem}td.n{font-variant-numeric:tabular-nums;white-space:nowrap}
.spec{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:1rem 1.1rem;white-space:pre-wrap;font-family:Georgia,"Times New Roman",serif;max-height:36rem;overflow:auto;overflow-wrap:anywhere}
.spec mark{background:var(--wash);color:inherit;border-bottom:2px solid var(--blue)}.spec mark a{font:600 .72rem system-ui,sans-serif;vertical-align:super;margin-left:.15rem;text-decoration:none}.spec i{color:var(--soft)}.spec u{text-decoration-color:var(--no);text-decoration-thickness:2px}
details{margin:.5rem 0}summary{cursor:pointer;color:var(--blue)}pre{background:var(--paper);border:1px solid var(--line);border-radius:4px;padding:.7rem;overflow:auto;font-size:.82rem;white-space:pre-wrap;overflow-wrap:anywhere;max-height:22rem}
input[type=number]{width:8.5rem;font:inherit;font-variant-numeric:tabular-nums;padding:.45rem .5rem;border:1px solid var(--soft);border-radius:4px;background:var(--paper);color:var(--ink)}button{font:inherit;padding:.5rem .9rem;border-radius:4px;border:1px solid var(--blue);background:var(--blue);color:var(--card);cursor:pointer}
:focus-visible{outline:3px solid var(--blue);outline-offset:2px}#whatif{position:sticky;bottom:0;background:var(--warnw);color:var(--warn);padding:.8rem 1.1rem;border-top:2px solid var(--warn);display:flex;gap:1rem;align-items:center;justify-content:space-between;z-index:6}#whatif[hidden]{display:none}
ul{padding-left:1.2rem;margin:.4rem 0}li{margin:.25rem 0;max-width:44rem}
@media screen and (max-width:44rem){thead{display:none}table,tbody,tr,td{display:block}tr{border-top:1px solid var(--line);padding:.6rem .3rem}tr:first-child{border-top:0}td,td.n{border:0;padding:.2rem .75rem;white-space:normal}td:empty{display:none}td[data-h]::before{content:attr(data-h);display:block;color:var(--soft);font-size:.82rem}}
@media print{nav,button,#whatif{display:none}.item,.scroll{break-inside:avoid}.spec,pre{max-height:none}body{background:#fff;font-size:11pt}}
"""

JS = r"""
(()=>{const D=JSON.parse(document.getElementById('data').textContent),F={sqrt:Math.sqrt,sin:Math.sin,cos:Math.cos,tan:Math.tan,asin:Math.asin,acos:Math.acos,atan:Math.atan,atan2:Math.atan2,exp:Math.exp,log:Math.log,log10:Math.log10,abs:Math.abs,min:Math.min,max:Math.max};
const ev=(t,v)=>{switch(t[0]){case'n':return t[1];case'pi':return Math.PI;case'v':return v[t[1]];case'f':return F[t[1]](...t.slice(2).map(x=>ev(x,v)));case'neg':return-ev(t[1],v);case'+':return ev(t[1],v)+ev(t[2],v);case'-':return ev(t[1],v)-ev(t[2],v);case'*':return ev(t[1],v)*ev(t[2],v);case'/':return ev(t[1],v)/ev(t[2],v);case'^':return Math.pow(ev(t[1],v),ev(t[2],v))}};
const run=start=>{const v={...start},c={};for(const s of D.steps){v[s.id]=ev(s.tree,v);if(s.check)c[s.id]=ev(s.check,v)}return[v,c]};
const near=(a,b)=>Math.abs(a-b)<=1e-9*Math.max(Math.abs(a),Math.abs(b),1e-300);
const show=(si,sc)=>{const x=si/sc[0]-sc[1];if(!isFinite(x))return'no answer';const a=Math.abs(x);return a!==0&&(a<1e-4||a>=1e9)?x.toExponential(5):x.toLocaleString('en-US',{maximumSignificantDigits:6})};
const base={};for(const i of D.inputs)base[i.id]=i.si;const[v0,c0]=run(base);
const wrong=D.steps.filter(s=>!near(v0[s.id],s.si)||(s.check&&!near(c0[s.id],s.check_si)));
const box=document.getElementById('browser');if(box&&D.steps.length){box.textContent=wrong.length?'Your browser gets different answers for: '+wrong.map(s=>s.id).join(', ')+'. Do not rely on this page until that is explained.':'Your browser has just repeated '+(D.steps.length===1?'the calculation':'all '+D.steps.length+' calculations')+' and got the same answers.';box.className=wrong.length?'tag no':'';if(wrong.length)box.style.whiteSpace='normal'}
const cells=(a,x)=>document.querySelectorAll('['+a+'="'+x+'"]'),bar=document.getElementById('whatif'),inputs=[...document.querySelectorAll('input[data-in]')];
const paint=()=>{const now={...base};let changed=false;for(const f of inputs){const i=D.inputs.find(x=>x.id===f.dataset.in),n=parseFloat(f.value);if(f.value!==f.defaultValue&&isFinite(n)){now[i.id]=(n+i.scale[1])*i.scale[0];changed=true}}
const[v]=run(now);for(const s of D.steps)for(const el of cells('data-step',s.id)){const t=show(v[s.id],s.scale);el.textContent=t;el.style.color=changed&&!near(v[s.id],s.si)?'var(--warn)':''}
let broken=[];for(const r of D.results){const x=v[r.step],ok=(r.low===null||x>=r.low-Math.abs(r.low)*1e-12)&&(r.high===null||x<=r.high+Math.abs(r.high)*1e-12);if(!ok)broken.push(r.requirement)}
bar.hidden=!changed;if(changed)bar.firstElementChild.textContent='What-if numbers, not the verified result. '+(broken.length?'With these, '+broken.join(', ')+(broken.length===1?' is':' are')+' not met.':'Every calculated limit is still met.')};
inputs.forEach(f=>f.addEventListener('input',paint));const b=document.getElementById('reset');if(b)b.onclick=()=>{inputs.forEach(f=>f.value=f.defaultValue);paint()};
addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>d.open=true))})();
"""

STATUS = {"MET": ("ok", "Met"), "OPEN": ("warn", "Not proven yet"), "FAILED": ("no", "Not met"), "CHANGED": ("warn", "Changed by agreement")}


def table(head, rows):
    named = lambda cell, h: cell.replace("<td", f"<td data-h='{e(h)}'", 1) if h else cell
    return "<div class='scroll'><table><thead><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(named(c, h) for c, h in zip(r, head)) + "</tr>" for r in rows) + "</tbody></table></div>"


def td(x, cls=""):
    return f"<td{' class=' + cls if cls else ''}>{x}</td>"


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def render(d):
    c, out = d["calc"], []
    known = {i["id"]: (i["value"], i["unit"]) for i in c["inputs"]}
    known.update({s["id"]: (s["result"], s["unit"]) for s in c["steps"]})
    reqs, met = d["requirements"], [r for r in d["requirements"] if r["status"] == "MET"]
    changed = [r for r in reqs if r.get("change")]
    assumed = [i for i in c["inputs"] if i["kind"] == "assumption"]
    link = lambda i: f"<a class='id' href='#{e(i)}'>{e(i)}</a>"
    say = out.append

    state = "<span class='tag ok'>Verified</span>" if d["verified"] else "<span class='tag warn'>Draft, not verified</span>"
    say(f"<header><div class='in'>{state}<h1>{e(d['goal'])}</h1><p class='lead'>{len(met)} of {plural(len(reqs), 'requirement')} met. "
        + (f"{len(changed)} changed by agreement, shown next to the original words." if changed else "No requirement was changed, and every one is shown in its original words.")
        + "</p><p id='browser' class='soft'>" + ("Open this page with scripts allowed to have your browser repeat the calculations." if c["steps"] else "") + "</p>"
        f"<p class='soft small'>Written by a program from the recorded checks, {e(d['made'])}. Run <code>{e(d['run'])}</code>, version <code>{e(d['version'])}</code>.</p></div></header>")
    sections = [("look", "Look at these"), ("ask", "The ask"), ("requirements", "Requirements")] + [("conversions", "Conversions")] * bool(c["conversions"]) + \
        [("inputs", "Inputs and assumptions")] * bool(c["inputs"]) + [("math", "The math")] * bool(c["steps"]) + [("reviews", "Checks and reviews"), ("spec", "Full spec")]
    say("<nav aria-label='Sections'><div>" + "".join(f"<a href='#{i}'>{e(t)}</a>" for i, t in sections) + "</div></nav><main>")

    # what deserves a person's attention
    eyes = [f"<b>{link(r['id'])} was changed.</b> {e(r['change']['by'])}: “{e(r['change']['words'])}”" for r in changed]
    eyes += [f"<b>{link(i['id'])} is assumed</b> to be {e(with_unit(i['value'], i['unit']))}: {e(i['why'])}" + (f" Confirmed by {e(i['by'])}." if i.get("by") else " Nobody has confirmed it.") for i in assumed]
    close = sorted((r for r in c["results"].values() if r["ok"] and r["margin"] is not None and r["margin"] < 0.1), key=lambda r: r["margin"])
    eyes += [f"<b>{link(r['requirement'])} is close to its limit.</b> Needs {e(r['needed'])}, got {e(r['got'])}, {r['margin']:.1%} to spare{' at worst' if r['varied'] else ''}." for r in close]
    outside = [i for i in c["inputs"] if i["kind"] == "input" and not i.get("requirement")]
    eyes += [f"<b>{link(i['id'])} comes from outside the spec</b>: {e(with_unit(i['value'], i['unit']))} from {e(i['source'])}. This page cannot check that source." for i in outside]
    eyes += [f"<b>{e(q['question'])}</b> {e(q['choice'])}{'. ' + e(q['why']) if q.get('why') else ''} <span class='soft'>({e(q['by'])})</span>" for q in d["decisions"]]
    eyes += [e(n) for n in d["notes"]]
    say("<h2 id='look'>Look at these</h2>" + ("<p class='soft'>The points where a person's judgment matters most.</p><ul>" + "".join(f"<li>{x}</li>" for x in eyes) + "</ul>" if eyes else "<p>Nothing stands out: no assumptions, no changes, no close calls.</p>"))

    say("<h2 id='ask'>The ask</h2><p class='soft'>Kept as it was given.</p>")
    for s in d["sources"]:
        mark = "" if s["unchanged"] is None else "<span class='tag ok'>Unchanged since the start</span>" if s["unchanged"] else "<span class='tag no'>The file has changed since the start</span>"
        say(f"<div class='item'><div class='top'><h3>{e(s['title'])}</h3>{mark}</div>" + (f"<blockquote>{e(s['text'].strip())}</blockquote>" if s["ask"] else
            f"<p class='small soft'>{e(s['file'])}{', read as text from the original file' if s['extracted'] else ''}. Fingerprint <code>{e(s['sha'][:16])}</code>. The full text is <a href='#spec'>at the end</a>.</p>") + "</div>")

    say("<h2 id='requirements'>Requirements</h2><p class='soft'>The words are the spec's own. Under them is what had to be true and what was found.</p>")
    for r in reqs:
        cls, word = STATUS[r["status"]]
        say(f"<article class='item' id='{e(r['id'])}'><div class='top'><h3><span class='id'>{e(r['id'])}</span> {e(cap(r['means']))}</h3><span class='tag {cls}'>{word}</span></div><blockquote>{e(r['quote'])}</blockquote>")
        if r.get("figure"):
            say(f"<p class='small'>Written down from {e(r['figure'])}, so compare it with the original.</p>")
        if r.get("change"):
            say(f"<p><b>Now:</b> {e(r['change']['to'])}<br><span class='soft'>Agreed by {e(r['change']['by'])}: “{e(r['change']['words'])}”</span></p>")
        res = c["results"].get(r["id"])
        if res:
            step = next(s for s in c["steps"] if s["id"] == res["step"])
            spare = "" if res["margin"] is None else f"{abs(res['margin']):.1%} {'to spare' if res['margin'] >= 0 else 'beyond the limit'}{' at worst' if res['varied'] else ''}"
            say(f"<div class='pair'><div><span class='k'>Needed</span><span class='big'>{e(with_unit(calc_words(res['needed'], res['unit']), res['unit']))}</span></div><div><span class='k'>Worked out, from <a href='#{e(step['id'])}'>{e(step['title'])}</a></span><span class='big'>{e(with_unit(res['got'].rsplit(' ', 1)[0] if res['unit'] else res['got'], res['unit']))}</span> <span class='soft small'>{spare}</span></div></div>{gauge(res)}")
            if res["varied"]:
                say(f"<p class='small'>From {e(res['worst'][0])} to {e(with_unit(res['worst'][1], res['unit']))} as {', '.join(link(n) for n in res['varied'])} move between low and high" + (", in every combination." if res["every"] else ", one at a time and all together.") + "</p>")
        for x in (x for x in c["conversions"] if x["requirement"] == r["id"]):
            say(f"<div class='pair'><div><span class='k'>In the spec</span><span class='big'>{e(amount(x['from'], x['from_unit']))}</span></div><div><span class='k'><a href='#conversions'>Converted</a></span><span class='big'>{e(amount(x['to'], x['unit']))}</span></div></div>")
        for p in r["proofs"]:
            if p["kind"] == "calc":
                if not p["ok"]:
                    say(f"<p class='small'>{e(p['actual'])}</p>")
                continue
            say(f"<p>{e(cap(p['claim']))}.</p>" + (f"<p><span class='k'>Seen</span>{e(p['actual'])}</p>" if p["kind"] == "look" else
                f"<div class='pair'><div><span class='k'>Expected</span><code>{e(p['expected'])}</code></div><div><span class='k'>Actual</span><code>{e(p['actual'])}</code></div></div>"))
            if p.get("run"):
                say(f"<details><summary>How it was checked</summary><p class='small'>Before the work: {e(p['before'] or 'not recorded')}</p><pre>{e(p['log'] or p['run'])}</pre></details>")
        say("</article>")

    if c["conversions"]:
        say("<h2 id='conversions'>Conversions</h2><p class='soft'>A converted limit may never let through something the spec forbids, so rounding goes towards the inside.</p>")
        rows = []
        for x in c["conversions"]:
            exact = " to ".join(v for v in dict.fromkeys(x["exact"]) if v is not None)
            effect = f"off by {x['error']} {pretty_unit(x['unit'])}, within the figure's own precision" if x.get("plain") else "no change" if x["lost"] < 5e-6 else f"{x['lost']:.2%} tighter than the spec"
            rows.append([td(link(x["requirement"])), td(e(amount(x["from"], x["from_unit"])), "n"), td(e(exact) + " " + e(pretty_unit(x["unit"])), "n"), td(f"<b>{e(amount(x['to'], x['unit']))}</b>", "n"), td(e(effect) + (". " + e(x["why"]) if x["why"] else "")),
                         td("<br>".join(f"{e(a['file'])}: <code>{e(a['text'])}</code>" for a in x["appears"]))])
        say(table(["", "In the spec", "Exactly", "Converted", "Effect of rounding", "Where it is used"], rows))

    if c["inputs"]:
        say("<h2 id='inputs'>Inputs and assumptions</h2><p class='soft'>Every number the math starts from. Change one to see what happens. The verified result stays as it is.</p>")
        rows = []
        for i in c["inputs"]:
            origin = (f"Spec, {link(i['requirement'])}" if i.get("requirement") else e(i["source"])) if i["kind"] == "input" else f"<span class='tag warn'>Assumed</span> {e(i['why'])}" + (f" Confirmed by {e(i['by'])}." if i.get("by") else "")
            plain = calc_plain(i["value"])
            rows.append([f"<td id='{e(i['id'])}'><math>{symbol(i['id'])}</math></td>", td(e(i["title"])),
                         td(f"<input type='number' step='any' value='{plain}' data-in='{e(i['id'])}' aria-label='{e(i['title'])}'> {e(pretty_unit(i['unit']))}", "n"),
                         td(e(f"{i['low']} to {i['high']}") if i.get("low") else "", "n"), td(origin)])
        say(table(["", "What it is", "Value", "Could be", "Where it comes from"], rows))

    if c["steps"]:
        say("<h2 id='math'>The math</h2><p class='soft'>In order. Each step shows the formula, the same formula with the numbers in it, and where it can be, a second way to the same answer.</p>")
        for n, s in enumerate(c["steps"], 1):
            answer = f"<mn>{e(s['result'])}</mn>" + (f"<mspace width='.2em'/><mtext>{e(pretty_unit(s['unit']))}</mtext>" if s["unit"] else "")
            say(f"<article class='item' id='{e(s['id'])}'><div class='top'><h3>{n}. {e(s['title'])}</h3><span class='big'><span data-step='{e(s['id'])}'>{e(s['result'])}</span> {e(pretty_unit(s['unit']))}</span></div><p>{e(s['explain'])}</p>"
                f"<div class='math'>{formula(s['id'], s['tree'])}{substituted(s['tree'], known, answer)}</div><p class='small soft'>Formula from: {e(s['source'])}</p>")
            k = s.get("check")
            if k:
                say(f"<details{'' if k['ok'] else ' open'}><summary>A second way: {e(with_unit(k['result'], s['unit']))}, {'the same' if k['gap'] < 1e-9 else f'''{k['gap']:.2%} apart'''}</summary><p>{e(k['explain'])}</p><div class='math'>{formula(s['id'], k['tree'])}</div></details>")
            for p in c["problems"].get(s["id"], []):
                say(f"<p class='tag no' style='white-space:normal'>{e(p)}</p>")
            say("</article>")
    loose = {k: v for k, v in c["problems"].items() if k not in {s["id"] for s in c["steps"]} and k not in {r["id"] for r in reqs}}
    if loose:
        say("<h3>Still to fix in the inputs</h3><ul>" + "".join(f"<li><b>{e(k)}</b>: {e('; '.join(v))}</li>" for k, v in loose.items()) + "</ul>")

    say("<h2 id='reviews'>Checks and reviews</h2>")
    if d["checks"]:
        say(table(["Project check", "Expected", "Actual", ""], [[td(e(x["id"])), td(e(x["expect"])), td(e(x["actual"])), td("<span class='tag ok'>Pass</span>" if x["ok"] else "<span class='tag no'>Fail</span>")] for x in d["checks"]]))
    for r in d["reviews"]:
        cls = {"PASS": "ok", "BLOCK": "no"}.get(r["result"], "warn")
        say(f"<div class='item'><div class='top'><h3>{e(r['role'].capitalize())}, {e(r['milestone'])}</h3><span class='tag {cls}'>{e(r['result'].capitalize())}</span></div><p class='small soft'>{e(r['reviewer'])}. {e(r['how'])}</p>"
            + ("<ul>" + "".join(f"<li>{e(f['severity'].capitalize())}: {e(f['what'])}</li>" for f in r["findings"]) + "</ul>" if r["findings"] else "")
            + (f"<details><summary>What it tried</summary><ul>{''.join(f'<li>{e(a)}</li>' for a in r['attacks'])}</ul></details>" if r["attacks"] else "") + "</div>")
    if not d["reviews"]:
        say("<p>No independent review has been recorded yet.</p>")
    if d["history"]:
        say("<details><summary>Every attempt, including the ones that failed</summary>" + table(["Step", "What was tried", "Result"], [[td(e(h["milestone"])), td(e(h["tried"])), td("Pass" if h["ok"] else "Fail: " + e(h["failed"]))] for h in d["history"]]) + "</details>")
    say(f"<details><summary>Run it all again</summary><p>From the project folder:</p><pre>{e(d['again'])}</pre></details>")

    say("<h2 id='spec'>Full spec</h2><p class='soft'>Every line is accounted for. Highlighted words became the requirement marked beside them. Text in italics was set aside, for the reasons under it.</p>")
    for s in d["sources"]:
        body = ""
        for kind, rid, text in s["spans"]:
            body += "<mark>" + e(text) + " ".join(f"<a href='#{e(i)}'>{e(i)}</a>" for i in rid.split()) + "</mark>" if kind == "requirement" else f"<i>{e(text)}</i>" if kind == "context" else f"<u title='Not accounted for'>{e(text)}</u>" if kind == "missed" else e(text)
        say(f"<h3>{e(s['title'])}</h3><div class='spec' tabindex='0'>{body}</div>")
    if d["context"]:
        say("<details><summary>What was set aside, and why</summary><ul>" + "".join(f"<li>“{e(x['words'])}”: {e(x['why'])}</li>" for x in d["context"]) + "</ul></details>")
    say("</main><div id='whatif' role='status' hidden><span></span><button id='reset' type='button'>Back to the verified numbers</button></div>")

    data = {"inputs": [{k: i[k] for k in ("id", "si", "scale")} for i in c["inputs"]],
            "steps": [{"id": s["id"], "tree": s["tree"], "si": s["si"], "scale": s["scale"], **({"check": s["check"]["tree"], "check_si": s["check"]["si"]} if s.get("check") else {})} for s in c["steps"]],
            "results": [{k: r[k] for k in ("requirement", "step", "low", "high")} for r in c["results"].values()]}
    blob = json.dumps(data).replace("<", "\\u003c")
    return (f"<!DOCTYPE html>\n<html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Verify and explain: {e(d['goal'])}</title><style>{CSS}</style></head><body>"
            + "\n".join(out) + f"<script type='application/json' id='data'>{blob}</script><script>{JS}</script></body></html>\n")


def calc_words(needed, u):
    """'at most 40 kN' without its unit, which is added back in a readable form."""
    return needed[:-len(u) - 1] if u and needed.endswith(" " + u) else needed


def calc_plain(v):
    x = calc.num(v)
    return str(v).replace(",", "") if "/" not in str(v) and "e" not in str(v).lower() else repr(float(x))

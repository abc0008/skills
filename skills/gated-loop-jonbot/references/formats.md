# plan.json and calc.json

## plan.json

```json
{
  "goal": "WB-7 wall bracket in US customary units",
  "requirements": [
    {"id": "R1", "quote": "Plate thickness | 12.0 ± 0.2 mm", "means": "11.8 to 12.2 mm thick",
     "limit": {"value": "12.0", "plus": "0.2", "minus": "0.2", "unit": "mm"}},
    {"id": "R2", "quote": "The safety factor on yield must be at least 2.0, unless the bracket is used outdoors, where it must be at least 2.5.",
     "means": "2.0 indoors, 2.5 outdoors", "limit": {"min": "2.0"},
     "unclear": {"question": "Is this bracket used outdoors?", "answer": "No, it goes in the pump house", "by": "Jon"}},
    {"id": "R3", "quote": "All edges must be free of burrs.", "means": "no burrs on any edge"}
  ],
  "context": [{"quote": "Revision C. Supersedes revision B.", "why": "names the revision, asks for nothing"},
              {"from": "1.1 Background", "to": "since 1998.", "why": "history of the part"}],
  "decisions": [{"question": "Which sheet layout?", "choice": "one page", "by": "assumed"}],
  "protected": ["tests/acceptance/**"],
  "milestones": [{"id": "M1", "title": "Converted data sheet", "criteria": [
    {"id": "M1.1", "requirement": "R1", "kind": "calc", "claim": "the thickness stays inside the original limits"},
    {"id": "M1.2", "requirement": "R3", "claim": "the burr note is carried over", "run": "grep -c 'Free of burrs' sheet.md", "expect": "1"},
    {"id": "M1.3", "requirement": "R3", "kind": "look", "claim": "the note is easy to see on the drawing"}]}],
  "regression": [{"id": "tests", "run": "npm test", "count": "(\\d+) passed"}],
  "calc": "jonbot/calc.json",
  "repairs": 6
}
```

**Requirements**

- `quote`: copied exactly. Layout such as line breaks, `|` and bold does not matter. Capitals, signs, numbers and units do.
- `also`: more exact quotes, when one requirement is spread over several places.
- `limit`: `min`, `max`, or `value` with `plus` and `minus`. A `value` alone is a plain figure with no tolerance. Write numbers as strings, with the digits the spec shows, because `12.0` says more than `12`.
- `unit_words`: the spec's own words for the unit, when they differ from `unit` or stand in a table heading, such as `["Dimensions in millimetres"]`.
- `figure`: for something read off a drawing, say where, such as `"sheet 2, detail B"`. The reviewer then compares it with the original.
- `unclear`: a question only the person can settle, with their `answer` and `by`.

**Criteria**

- `calc`: judged from `calc.json`, against the requirement's own limit.
- `run` with `expect`: a plain value must match exactly. Also `<= 800`, `>= 100`, `!= 0`, `contains text`, or `exit 1` for something that must be refused. `read` is a pattern whose one group is the actual value. Without it, the last line of output is used.
- `look`: for drawings, screens and documents that someone has to see.
- `slow: true`: skipped when re-checking earlier milestones, and run at the end.
- `already_true: true` with `break: {file, find, replace}`: for something that must stay true. It is shown to fail when broken.
- `regression` holds the project's own tests, types, lint and build. If there are none, say so in `no_regression`.

## calc.json

```json
{
  "inputs": [
    {"id": "t", "title": "Plate thickness", "value": "12.0", "low": "11.8", "high": "12.2", "unit": "mm", "requirement": "R1"},
    {"id": "K_t", "title": "Stress raiser at the hole", "value": "2.6", "unit": "", "source": "datasheet 4417 rev B, page 3"}
  ],
  "assumptions": [
    {"id": "E", "title": "Stiffness of steel", "value": "200", "low": "190", "high": "210", "unit": "GPa",
     "why": "The spec names steel but no grade, and common steels fall in this range."}
  ],
  "steps": [
    {"id": "delta", "title": "Deflection at the load", "formula": "P*L^3/(3*E*I)", "unit": "mm",
     "explain": "How far the plate moves where the load sits.", "source": "cantilever with an end load, standard beam theory",
     "check": "2*sigma_max*L^2/(3*E*h)", "check_explain": "From the bending stress instead of the stiffness."}
  ],
  "results": [{"requirement": "R7", "step": "delta"}],
  "conversions": [
    {"requirement": "R1", "value": "0.4724", "plus": "0.0078", "minus": "0.0078", "unit": "in",
     "appears": [{"file": "sheet.md", "text": "0.4724 ± 0.0078 in"}]}
  ]
}
```

- **ids** are plain names. `sigma_max` is shown as σ with a small "max".
- **formulas** use `+ - * / ^`, `pi`, `sqrt sin cos tan asin acos atan atan2 exp log log10 abs min max`. `log` is the natural logarithm. Whole numbers up to 100 are allowed. Any other number needs a name and a source, so make it an input.
- **units** are checked in every step. Adding a length to a force stops the run.
- **check** must agree within 0.1%. For a method that is only approximate, set `within` (up to `0.05`) and explain it in `check_explain`. If there is no second way, say why in the result's `no_check`.
- **a result** compares a step with the requirement's limit, at every combination of low and high up to 12 varying inputs. Above that, it varies them one at a time and all together, and says so.
- **a conversion** is compared with the original limit using exact factors. Giving up more than 5% of a tolerance band, or 1% of a single limit, needs a reason in `why`. A plain figure must stay within half of its last digit.
- **appears** names the file and the exact text that carries the number. Text, Markdown, code, Word and Excel files can be read.

## Units

Metric units take the usual prefixes: `mm`, `kN`, `MPa`, `mL`, `kW`. Combine them as `N*m`, `kg/m^3`, `W/(m*delta_degC)`.

- **US and imperial**: `in ft yd mi mil`, `lbm lbf ozm ozf kip slug`, `psi ksi psf`, `hp BTU`, `gal_us gal_imp gpm_us cfm bbl`, `mph`, `acre`
- **Others**: `bar atm torr mmHg inHg inH2O`, `rpm rev deg rad`, `min h day`, `L t ha`, `cP cSt`, `% ppm`
- **Temperature**: `degC degF K degR` for a temperature, `delta_degC delta_degF` for a difference or inside a combined unit

Units with two meanings are refused, with the choices: `lb`, `oz`, `ton`, `gal`, `gpm`, `C`, `F`, `psig`, `psia`. If the spec does not say which, ask the person.

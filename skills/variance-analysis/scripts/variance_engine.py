#!/usr/bin/env python3
"""Variance math for bank FP&A. Standard library only.

  balances   Loan, deposit and commitment rollforward: production against runoff,
             and the rate, FTP and spread on each.
  headcount  FTE rollforward, and salary variance split into FTE and pay rate.
  nii        Rate / volume / mix / day-count attribution of net interest income,
             on a gross basis or an FTP-adjusted (spread) basis.
  lines      Fee income, expense and provision variances against any number of
             comparison columns, grouped by any mix of GL rollup and entity.

Every income and expense variance is signed by its effect on pre-tax income:
positive is favorable, negative is unfavorable. Input layouts are in assets/.
"""
import argparse
import csv
import sys
from collections import defaultdict

EFFECTS = ("days", "volume", "cust_rate", "ftp_rate", "joint")


def read_rows(path, required):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"{path}: missing column(s): {', '.join(missing)}")
        return list(reader), reader.fieldnames


def number(row, column, line):
    text = (row.get(column) or "").strip().replace(",", "").replace("$", "")
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    try:
        return float(text)
    except ValueError:
        sys.exit(f"row {line}: '{column}' is blank or not a number")


def emit(header, rows, fmt):
    if fmt == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        return
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(str(cell) for cell in row) + " |")


def money(value):
    text = f"{abs(value):,.0f}"
    return f"({text})" if value < 0 and text != "0" else text


# ---------------------------------------------------------------- nii


def attribute(row, line, a_cur, a_cmp, gross, joint_rule):
    """Split one product's NII change into effects that sum to the change."""
    side = row["side"].strip().lower()
    if side not in ("asset", "liability"):
        sys.exit(f"row {line}: side must be 'asset' or 'liability'")
    sign = 1 if side == "asset" else -1
    values = {}
    for tag, frac in (("cur", a_cur), ("cmp", a_cmp)):
        bal = number(row, f"avg_bal_{tag}", line)
        interest = number(row, f"interest_{tag}", line)
        ftp = 0.0 if gross else number(row, f"ftp_{tag}", line)
        if bal == 0 and (interest or ftp):
            sys.exit(f"row {line}: interest or FTP with a zero average balance "
                     f"({tag}); report it outside rate/volume")
        values[tag] = dict(
            bal=bal,
            interest=interest,
            nii=sign * (interest - ftp),
            ftp=sign * ftp,
            cust=sign * interest / (bal * frac) if bal else None,
            xfer=-sign * ftp / (bal * frac) if bal else None,
        )
    cur, cmp_ = values["cur"], values["cmp"]
    # A new or exited product has no rate on one side, so it is all volume.
    for have, need in ((cur, cmp_), (cmp_, cur)):
        if need["cust"] is None:
            need["cust"] = have["cust"] or 0.0
            need["xfer"] = have["xfer"] or 0.0

    margin0 = cmp_["cust"] + cmp_["xfer"]
    d_bal = cur["bal"] - cmp_["bal"]
    d_cust = cur["cust"] - cmp_["cust"]
    d_xfer = cur["xfer"] - cmp_["xfer"]
    out = dict(
        days=cmp_["bal"] * margin0 * (a_cur - a_cmp),
        volume=d_bal * margin0 * a_cur,
        cust_rate=cmp_["bal"] * d_cust * a_cur,
        ftp_rate=cmp_["bal"] * d_xfer * a_cur,
        joint=d_bal * (d_cust + d_xfer) * a_cur,
    )
    if joint_rule == "rate":
        out["cust_rate"] = cur["bal"] * d_cust * a_cur
        out["ftp_rate"] = cur["bal"] * d_xfer * a_cur
        out["joint"] = 0.0
    elif joint_rule == "proportional":
        keys = ("volume", "cust_rate", "ftp_rate")
        weight = sum(abs(out[k]) for k in keys)
        if weight:
            joint = out["joint"]
            shares = {k: joint * abs(out[k]) / weight for k in keys}
            for k in keys:
                out[k] += shares[k]
            out["joint"] = 0.0
    out.update(
        entity=row["entity"].strip(), product=row["product"].strip(), side=side,
        bal_cur=cur["bal"], bal_cmp=cmp_["bal"], margin_cmp=margin0,
        nii_cur=cur["nii"], nii_cmp=cmp_["nii"],
        gross_cur=sign * cur["interest"], gross_cmp=sign * cmp_["interest"],
        ftp_cur=cur["ftp"], ftp_cmp=cmp_["ftp"],
    )
    out["change"] = out["nii_cur"] - out["nii_cmp"]
    gap = out["change"] - sum(out[k] for k in EFFECTS)
    if abs(gap) > max(1.0, abs(out["change"]) * 1e-6):
        sys.exit(f"row {line}: effects do not sum to the change (gap {gap:,.2f})")
    return out


def mix_split(items, a_cur):
    """Split volume into growth at the average margin, and mix, by side."""
    growth = 0.0
    for side in ("asset", "liability"):
        group = [i for i in items if i["side"] == side]
        base = sum(i["bal_cmp"] for i in group)
        d_bal = sum(i["bal_cur"] - i["bal_cmp"] for i in group)
        if base:
            average = sum(i["bal_cmp"] * i["margin_cmp"] for i in group) / base
            growth += d_bal * average * a_cur
        else:
            growth += sum((i["bal_cur"] - i["bal_cmp"]) * i["margin_cmp"]
                          for i in group) * a_cur
    d_total = sum((i["bal_cur"] - i["bal_cmp"]) * i["margin_cmp"] for i in items)
    return growth, d_total * a_cur - growth


def run_nii(args):
    needed = ["entity", "product", "side", "avg_bal_cur", "interest_cur",
              "avg_bal_cmp", "interest_cmp"]
    if not args.gross:
        needed += ["ftp_cur", "ftp_cmp"]
    rows, _ = read_rows(args.file, needed)
    if not rows:
        sys.exit("no data rows")
    a_cur = args.days_cur / args.year_cur
    a_cmp = args.days_cmp / args.year_cmp
    items = [attribute(r, n, a_cur, a_cmp, args.gross, args.joint)
             for n, r in enumerate(rows, start=2)]

    show = [e for e in EFFECTS
            if not (e == "joint" and args.joint != "separate")
            and not (e == "ftp_rate" and args.gross)]
    titles = dict(days="Days", volume="Volume", cust_rate="Customer rate",
                  ftp_rate="FTP rate", joint="Rate x volume")
    cell = money if args.format == "md" else (lambda v: round(v, 2))

    header = ["Entity", "Product", "NII comparison", "NII current", "Change F/(U)"]
    header += [titles[e] for e in show]
    keys = ["nii_cmp", "nii_cur", "change"] + show
    table = []
    entities = list(dict.fromkeys(i["entity"] for i in items))
    for entity in entities:
        group = [i for i in items if i["entity"] == entity]
        for i in group:
            table.append([entity, i["product"]] + [cell(i[k]) for k in keys])
        table.append([entity, "Total"]
                     + [cell(sum(i[k] for i in group)) for k in keys])
    table.append(["All", "Total"] + [cell(sum(i[k] for i in items)) for k in keys])
    emit(header, table, args.format)
    if args.format == "csv":
        return

    if args.joint == "rate":
        print("\nVolume split: growth at the prior average margin, and mix\n")
        split = []
        for entity in entities:
            group = [i for i in items if i["entity"] == entity]
            split.append([entity] + [money(v) for v in mix_split(group, a_cur)])
        emit(["Entity", "Growth", "Mix"], split, "md")

    if not args.gross:
        def total(key):
            return sum(i[key] for i in items)
        print("\nReconciliation to consolidated NII\n")
        emit(["", "Comparison", "Current", "Change F/(U)"], [
            [name, money(total(k0)), money(total(k1)), money(total(k1) - total(k0))]
            for name, k0, k1 in (
                ("Sum of entity FTP-adjusted NII", "nii_cmp", "nii_cur"),
                ("Funding center (net FTP charged less credited)", "ftp_cmp", "ftp_cur"),
                ("Consolidated NII (interest income less expense)", "gross_cmp", "gross_cur"),
            )], "md")

    earning = {t: sum(i[f"bal_{t}"] for i in items if i["side"] == "asset")
               for t in ("cur", "cmp")}
    if earning["cur"] and earning["cmp"]:
        nim1 = sum(i["gross_cur"] for i in items) / a_cur / earning["cur"]
        nim0 = sum(i["gross_cmp"] for i in items) / a_cmp / earning["cmp"]
        print(f"\nNIM on the assets in this file: {nim0:.2%} to {nim1:.2%} "
              f"({(nim1 - nim0) * 1e4:+.0f} bps)")


# -------------------------------------------------------------- lines


def run_lines(args):
    by = [c.strip() for c in args.by.split(",") if c.strip()]
    against = [c.strip() for c in args.vs.split(",") if c.strip()]
    rows, _ = read_rows(args.file, ["type", "actual"] + by + against)
    if not rows or not by or not against:
        sys.exit("need data rows, at least one --by and at least one --vs")
    groups = defaultdict(lambda: defaultdict(float))
    totals = defaultdict(float)
    for n, row in enumerate(rows, start=2):
        kind = row["type"].strip().lower()
        if kind not in ("revenue", "expense", "provision"):
            sys.exit(f"row {n}: type must be revenue, expense or provision")
        sign = 1 if kind == "revenue" else -1
        key = tuple(row[c].strip() for c in by)
        for column in ["actual"] + against:
            value = number(row, column, n)
            groups[key][column] += sign * value
            totals[column] += sign * value

    md = args.format == "md"
    header = by + ["Actual"]
    for column in against:
        header += [column, f"F/(U) vs {column}", "%", "Material"]

    def build(label, data):
        out = list(label) + [money(data["actual"]) if md else round(data["actual"], 2)]
        for column in against:
            base = data[column]
            change = data["actual"] - base
            pct = change / abs(base) * 100 if base else None
            size = abs(change)
            material = size >= args.abs or (
                size >= args.floor and (pct is None or abs(pct) >= args.pct))
            out += [money(base) if md else round(base, 2),
                    money(change) if md else round(change, 2),
                    ("n/m" if pct is None else f"{pct:.1f}%") if md
                    else ("" if pct is None else round(pct, 2)),
                    "yes" if material else ""]
        return out

    # Keep file order, but hold rows that share the first grouping together.
    first_seen = {}
    for key in groups:
        first_seen.setdefault(key[0], len(first_seen))
    ordered = sorted(groups.items(), key=lambda item: first_seen[item[0][0]])
    table = [build(key, data) for key, data in ordered]
    table.append(build(["Total"] + [""] * (len(by) - 1), totals))
    emit(header, table, args.format)
    if md:
        print("\nExpense and provision are shown as negatives, so every column "
              "adds to its pre-tax effect.")


# ----------------------------------------------------------- balances


def with_totals(items, label_keys, sum_keys):
    """Yield (labels, sums) per item, per first label, and for everything."""
    for first in dict.fromkeys(i[label_keys[0]] for i in items):
        group = [i for i in items if i[label_keys[0]] == first]
        for i in group:
            yield [i[k] for k in label_keys], {k: i[k] for k in sum_keys}
        yield [first, "Total"], {k: sum(i[k] for i in group) for k in sum_keys}
    yield ["All", "Total"], {k: sum(i[k] for i in items) for k in sum_keys}


def check_roll(start, moves, end, item, what, exceptions):
    """Record a supplied rollforward that does not foot. Never plug the gap."""
    gap = end - start - moves
    if abs(gap) > max(1.0, abs(end) * 1e-6):
        exceptions.append([item["entity"], item["product"], what, money(gap)])


def run_balances(args):
    flows = ["begin_bal", "production", "existing_net", "runoff", "other", "end_bal"]
    rates = ["prod_rate", "prod_ftp", "runoff_rate", "runoff_ftp"]
    commits = ["commit_begin", "commit_new", "commit_off", "commit_end"]
    rows, _ = read_rows(args.file, ["entity", "product", "side"] + flows + rates + commits)
    if not rows:
        sys.exit("no data rows")
    items, exceptions = [], []
    for n, row in enumerate(rows, start=2):
        side = row["side"].strip().lower()
        if side not in ("asset", "liability"):
            sys.exit(f"row {n}: side must be 'asset' or 'liability'")
        item = dict(entity=row["entity"].strip(), product=row["product"].strip(), side=side)
        item.update({k: number(row, k, n) for k in flows})
        if item["production"] < 0 or item["runoff"] < 0:
            sys.exit(f"row {n}: enter production and runoff as positive amounts")
        check_roll(item["begin_bal"], item["production"] + item["existing_net"]
                   - item["runoff"] + item["other"], item["end_bal"], item, "Balance",
                   exceptions)
        item["net"] = item["end_bal"] - item["begin_bal"]
        sign = 1 if side == "asset" else -1
        for tag, flow in (("prod", "production"), ("runoff", "runoff")):
            if item[flow]:
                rate, ftp = number(row, f"{tag}_rate", n), number(row, f"{tag}_ftp", n)
                item[f"{tag}_rates"] = (rate, ftp, sign * (rate - ftp))
            else:
                item[f"{tag}_rates"] = None
        item["has_commit"] = any((row[k] or "").strip() for k in commits)
        if item["has_commit"]:
            item.update({k: number(row, k, n) for k in commits})
            check_roll(item["commit_begin"], item["commit_new"] - item["commit_off"],
                       item["commit_end"], item, "Commitment", exceptions)
        items.append(item)

    if exceptions:
        print("\nEXCEPTIONS: supplied figures that do not foot. Shown as supplied, "
              "not adjusted.\n")
        emit(["Entity", "Product", "Rollforward", "Ending less components"],
             exceptions, "md")

    for side, name in (("asset", "Loans and other assets"), ("liability", "Deposits and funding")):
        group = [i for i in items if i["side"] == side]
        if not group:
            continue
        print(f"\n{name}: outstandings\n")
        keys = flows[:5] + ["end_bal", "net"]
        table = []
        for label, d in with_totals(group, ("entity", "product"), keys):
            cover = f"{d['production'] / d['runoff']:.1f}x" if d["runoff"] else "n/m"
            table.append(label + [money(d["begin_bal"]), money(d["production"]),
                                  money(d["existing_net"]), money(-d["runoff"]),
                                  money(d["other"]), money(d["end_bal"]),
                                  money(d["net"]), cover])
        emit(["Entity", "Product", "Beginning", "Production", "Existing, net", "Runoff",
              "Other", "Ending", "Net change", "Production / runoff"], table, "md")

        committed = [i for i in group if i["has_commit"]]
        if committed:
            print(f"\n{name}: commitments (funded and unfunded)\n")
            table = []
            for label, d in with_totals(committed, ("entity", "product"),
                                        commits + ["begin_bal", "end_bal"]):
                used = [f"{d[b] / d[c]:.1%}" if d[c] else "n/m" for b, c in
                        (("begin_bal", "commit_begin"), ("end_bal", "commit_end"))]
                table.append(label + [money(d["commit_begin"]), money(d["commit_new"]),
                                      money(-d["commit_off"]), money(d["commit_end"]),
                                      money(d["commit_end"] - d["end_bal"])] + used)
            emit(["Entity", "Product", "Beginning", "New", "Expired or paid off", "Ending",
                  "Unfunded", "Funded, beginning", "Funded, ending"], table, "md")

        print(f"\n{name}: production against runoff, rate and FTP\n")
        table = []
        for i in group:
            new, old = i["prod_rates"], i["runoff_rates"]
            cells = [f"{v:.2f}%" for v in new] if new else ["n/a"] * 3
            cells += [f"{v:.2f}%" for v in old] if old else ["n/a"] * 3
            cells.append(f"{(new[2] - old[2]) * 100:+.0f}" if new and old else "n/a")
            annual = ((i["production"] * new[2] if new else 0)
                      - (i["runoff"] * old[2] if old else 0)) / 100
            table.append([i["entity"], i["product"]] + cells + [money(annual)])
        word = "yield" if side == "asset" else "cost"
        emit(["Entity", "Product", f"New {word}", "New FTP", "New spread",
              f"Runoff {word}", "Runoff FTP", "Runoff spread", "Spread gap, bps",
              "Annual spread NII, production less runoff"], table, "md")


# ---------------------------------------------------------- headcount


def run_headcount(args):
    roll = ["fte_begin", "hires", "departures", "transfers", "fte_end", "open_reqs"]
    pay = [f"{m}_{v}" for m in ("avg_fte", "salary") for v in ("actual", "budget", "prior")]
    rows, _ = read_rows(args.file, ["entity", "role"] + roll + pay)
    if not rows:
        sys.exit("no data rows")
    items = []
    for n, row in enumerate(rows, start=2):
        item = dict(entity=row["entity"].strip(), role=row["role"].strip())
        item.update({k: number(row, k, n) for k in roll + pay})
        gap = (item["fte_begin"] + item["hires"] - item["departures"]
               + item["transfers"] - item["fte_end"])
        if abs(gap) > 0.05:
            sys.exit(f"row {n}: FTE rollforward does not foot (gap {gap:,.2f})")
        for base in ("budget", "prior"):
            f1, f0 = item["avg_fte_actual"], item[f"avg_fte_{base}"]
            s1, s0 = item["salary_actual"], item[f"salary_{base}"]
            if (not f1 and s1) or (not f0 and s0):
                sys.exit(f"row {n}: salary with zero average FTE")
            # With no FTE on one side there is no pay-rate change to measure.
            cost0 = s0 / f0 if f0 else (s1 / f1 if f1 else 0.0)
            item[f"fte_{base}"] = -(f1 - f0) * cost0
            item[f"rate_{base}"] = -(s1 - s0) - item[f"fte_{base}"]
            item[f"var_{base}"] = -(s1 - s0)
        items.append(item)

    print("\nFTE rollforward\n")
    table = [label + [f"{d[k]:,.1f}" for k in roll]
             + [f"{d['avg_fte_actual'] - d['avg_fte_budget']:+,.1f}"]
             for label, d in with_totals(items, ("entity", "role"), roll + pay)]
    emit(["Entity", "Role", "Beginning", "Hires", "Departures", "Transfers", "Ending",
          "Open roles", "Average vs budget"], table, "md")
    print("\nSalary variance, F/(U)\n")
    keys = [f"{e}_{b}" for b in ("budget", "prior") for e in ("var", "fte", "rate")]
    table = [label + [money(d[k]) for k in keys]
             for label, d in with_totals(items, ("entity", "role"), keys)]
    emit(["Entity", "Role", "vs budget", "FTE", "Pay rate", "vs prior", "FTE", "Pay rate"],
         table, "md")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    for name, run, text in (
            ("balances", run_balances, "production vs runoff rollforward"),
            ("headcount", run_headcount, "FTE rollforward and salary variance")):
        command = sub.add_parser(name, help=text)
        command.add_argument("file")
        command.set_defaults(run=run)

    nii = sub.add_parser("nii", help="rate/volume attribution of NII")
    nii.add_argument("file")
    nii.add_argument("--days-cur", type=float, required=True)
    nii.add_argument("--days-cmp", type=float, required=True)
    nii.add_argument("--year-cur", type=float, default=365)
    nii.add_argument("--year-cmp", type=float, default=365)
    nii.add_argument("--gross", action="store_true",
                     help="ignore FTP: interest income less interest expense")
    nii.add_argument("--joint", choices=("rate", "proportional", "separate"),
                     default="rate", help="where the rate x volume term goes")
    nii.add_argument("--format", choices=("md", "csv"), default="md")
    nii.set_defaults(run=run_nii)

    lines = sub.add_parser("lines", help="fee, expense and provision variances")
    lines.add_argument("file")
    lines.add_argument("--by", required=True, help="grouping columns, comma separated")
    lines.add_argument("--vs", required=True, help="comparison columns, comma separated")
    lines.add_argument("--abs", type=float, default=250000, help="dollar threshold")
    lines.add_argument("--pct", type=float, default=5, help="percent threshold")
    lines.add_argument("--floor", type=float, default=None,
                       help="smallest dollar change the percent test can flag "
                            "(default: 20%% of --abs)")
    lines.add_argument("--format", choices=("md", "csv"), default="md")
    lines.set_defaults(run=run_lines)

    args = parser.parse_args()
    if args.command == "lines" and args.floor is None:
        args.floor = args.abs * 0.2
    if args.command == "nii" and min(args.days_cur, args.days_cmp,
                                     args.year_cur, args.year_cmp) <= 0:
        parser.error("day counts must be positive")
    args.run(args)


if __name__ == "__main__":
    main()

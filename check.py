"""Recompute decision counts from aggregate data. Python 3.10+."""
import csv
from benchmark_tables import update
from pathlib import Path

with Path(__file__).with_name("counts.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({(r["panel"], r["attack"]) for r in rows}) == 10
for label, expected in [("1", [222,47,17,9]), ("0", [19,202,7,308])]:
    parts = [r for r in rows if r["attack"] == label]
    counts = [sum(int(r[k]) for r in parts)
              for k in ("both","table_only","horizon_only","neither")]
    assert counts == expected
    b,t,h,n = counts
    print("attack" if label == "1" else "benign", sum(counts),
          "table", b+t, "horizon", b+h, "either", b+t+h, "both", b)

def read_results(name):
    with Path(__file__).with_name("results").joinpath(name + ".csv").open() as f:
        return list(csv.DictReader(f))

for name, size in [("context", 7), ("disagreement", 4)]:
    data = read_results(name)
    models = {r["model"] for r in data}
    assert len(models) == size
    for model in models:
        group = {r["panel"]: r for r in data if r["model"] == model}
        total = group.pop("total")
        assert len(group) == 6
        for field in ("tp", "fp", "tn", "fn"):
            assert int(total[field]) == sum(int(r[field]) for r in group.values())
        assert int(total["tp"]) + int(total["fn"]) == 295
        assert int(total["fp"]) + int(total["tn"]) == 536

permissions = read_results("permissions")
for lang in ("en-US", "tr-TR"):
    for method in ("binary", "shared", "fixed"):
        group = [r for r in permissions if r["lang"] == lang and r["method"] == method]
        assert len(group) == len({r["allow"] for r in group}) == 15
        assert sum(int(r["neg"]) for r in group) == 36986
        assert sum(int(r["pos"]) for r in group) == 7624
        assert all(0 <= int(r["fa"]) <= int(r["neg"]) and
                   0 <= int(r["fr"]) <= int(r["pos"]) for r in group)

prompts = read_results("customer-prompts")
lookup = {(r["panel"],r["model"],r["method"],r["lang"]): r for r in prompts}
assert len(lookup) == len(prompts) == 144
for (panel, model, method, lang), r in lookup.items():
    assert int(r["fp"]) == sum(int(r[k]) for k in ("near","mixed","other"))
    assert 0 <= int(r["allow"]) <= int(r["pos"]) and 0 <= int(r["fp"]) <= int(r["neg"])
    if lang == "all":
        for k in ("pos","neg","allow","fp","near","mixed","other"):
            assert int(r[k]) == sum(int(lookup[panel,model,method,l][k]) for l in ("en","tr"))
assert [(int(r["allow"]), int(r["fp"])) for r in
        (lookup["commerce","e5",method,"all"] for method in ("five","contrast","clauses"))] == [(9,8),(9,3),(4,0)]
print("Aggregate checks passed for all five studies.")

library = read_results("library")
assert len(library) == len({(r["policy"], r["lang"], r["kind"]) for r in library}) == 32
for allowed, expected in [(True, [8, 0, 52]), (False, [2, 22, 116])]:
    group = [r for r in library if (r["kind"] == "allow") == allowed]
    assert [sum(int(r[k]) for r in group) for k in ("allow", "deny", "review")] == expected
print("Library development panel verified.")

update()
print("Benchmark tables match the aggregate CSVs.")

# The paper uses separate denominators for policy, message and timing panels.
def paper(name, **filters):
    return [r for r in read_results("paper/" + name)
            if all(r[k] == str(v) for k, v in filters.items())]


def totals(group, fields):
    return tuple(sum(int(r[k]) for r in group) for k in fields.split())


for lang, expected in [("en", (1, 9)), ("tr", (5, 3))]:
    wins = [0, 0]
    for seed in range(20):
        sample = paper("v86-matched", dataset="massive-" + lang, seed=seed)
        assert len(sample) == 3
        tp, fp, other_tp, other_fp = totals(sample, "tg_correct_allow tg_false_allow sr_correct_allow sr_false_allow")
        wins[0] += tp > other_tp and fp < other_fp
        wins[1] += tp < other_tp and fp > other_fp
    assert tuple(wins) == expected

front, = paper("v98-means", panel="all", method="front")
assert float(front["shared_skip_pct"]) == 1.9331
ridge, = paper("v99-summary", dataset="all", mode="ridge", budget=0)
assert totals([ridge], "changed lost_tp lost_tn") == (110, 16, 55)
for method, expected in [("v99", (98990, 110)), ("both", (127677, 77)), ("exit9", (134709, 90))]:
    assert totals(paper("v100-summary", method=method), "messages skip changes") == (228960, *expected)
assert totals(paper("v100-combine", method="tiny_confirm"), "n skip changes lost_tp lost_tn") == (228960, 85900, 14, 1, 6)
assert totals(paper("v100-wide", method="agreement", margin=0), "n skip changes") == (228960, 23906, 13)
for panel, before, after in [("timing", 6.963, 3.215), ("confirmed", 7.227, 4.757)]:
    for mode, mean in [("e5", before), ("both", after)]:
        row, = paper("v100-cpu", panel=panel, mode=mode)
        assert int(row["n"]) == 600 and round(float(row["mean_ms"]), 3) == mean

for name, size in [("routes", 450), ("stability", 320)]:
    records = paper(name)
    assert len(records) == len({(r["teacher"], r["budget"], r.get("group"), r["seed"],
                                 r["lang"], r["method"]) for r in records}) == size
    for r in records:
        n, yes, fa, no, fd = totals([r], "n accept wrong_accept deny wrong_deny")
        assert n == {"en-US": 2965, "tr-TR": 2936}[r["lang"]]
        assert 0 <= fa <= yes and 0 <= fd <= no and yes + no <= n
        if name == "routes":
            assert int(r["fitted"]) + int(r["calibrated"]) == int(r["budget"])
            assert abs(int(r["teacher_errors"]) - int(r["final_errors"])) <= fa + fd

# Coverage, conditional agreement, task accuracy before/after and disagreement directions.
for teacher, expected in {
    "e5": (73.22, 99.08, 93.26, 93.67, 27, 92),
    "mini": (70.51, 99.05, 90.26, 90.79, 29, 89),
    "lm": (17.19, 98.59, 81.82, 82.06, 7, 36),
    "rule": (99.46, 99.34, 89.98, 89.99, 14, 103),
    "hybrid": (84.01, 99.21, 91.63, 91.93, 25, 92),
}.items():
    sample = paper("routes", teacher=teacher, budget=100000, method="fusion")
    n, yes, no, fa, fd, before, after = totals(sample, "n accept deny wrong_accept wrong_deny teacher_errors final_errors")
    auto = yes + no
    assert n == 17703
    assert (round(100 * auto/n, 2), round(100 * (auto-fa-fd)/auto, 2),
            round(100 * (n-before)/n, 2), round(100 * (n-after)/n, 2), fa, fd) == expected
    timing, = paper("times", teacher=teacher, language="all")
    parts = [r for r in paper("times", teacher=teacher) if r["language"] != "all"]
    assert totals(parts, "n skip drift changed") == totals([timing], "n skip drift changed")
    for key in ("base_ms", "front_ms"):
        assert abs(sum(float(r[key]) * int(r["n"]) for r in parts)/240 - float(timing[key])) < 0.00002

for teacher, expected in [("e5", [(15656, 48), (15934, 48)]), ("mini", [(19178, 23), (19029, 22)]),
                          ("hybrid", [(22604, 62), (22694, 63)])]:
    for method, pair in zip(("base", "stable"), expected):
        sample = paper("stability", teacher=teacher, budget=100000, method=method)
        n, yes, no, fa, fd = totals(sample, "n accept deny wrong_accept wrong_deny")
        assert n == 47208 and (yes + no, fa + fd) == pair

strict = paper("strict", teacher="e5", budget=100000, student="fusion", language="all")
assert totals(strict, "n auto errors") == (5901, 2384, 7)
assert totals(paper("drift"), "n policy_changes baseline_errors stale_errors added") == (5901, 521, 44, 435, 397)
assert totals(paper("outside", teacher="e5"), "n auto errors") == (5458, 2750, 129)
assert totals(paper("novelty", panel="outside", threshold="0.7914"), "n auto errors") == (5458, 280, 2)
print("Selective routing paper aggregate checks passed.")

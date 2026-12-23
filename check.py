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

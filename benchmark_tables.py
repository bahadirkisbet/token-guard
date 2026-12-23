"""Render the benchmark sections from aggregate CSVs. No evaluation data required."""
import csv
from pathlib import Path

ROOT = Path(__file__).parent
START = "<!-- benchmarks:start -->"
END = "<!-- benchmarks:end -->"


def read(file):
    with (ROOT / "results" / file).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def render(tr=False):
    rows = read("routing.csv")
    detectors = read("detectors.csv")
    assert len({(r["dataset"], r["task"], r["model"]) for r in rows}) == len(rows) == 30
    assert len({(r["panel"], r["model"]) for r in detectors}) == len(detectors) == 30
    lines = [START, "## Karşılaştırmalı sonuçlar" if tr else "## Benchmark comparisons", ""]
    if tr:
        lines += [
            "Aynı test girdileri ve aynı politika örnekleri kullanıldı. İnceleme ayrı bir karardır. Oranlar görev uyarlamalarımıza aittir.",
            "", "| Test | Yöntem | Doğru izin ↑ | Yanlış izin ↓ | Yanlış ret ↓ | İnceleme |"]
    else:
        lines += [
            "Each comparison uses the same requests and policy examples. Review is a separate outcome. These are local task adaptations.",
            "", "| Test | Method | Correct allows ↑ | False allows ↓ | False denials ↓ | Review |"]
    lines.append("|---|---|---:|---:|---:|---:|")
    for dataset, title, pos, neg in [
        ("clinc-en", "CLINC150 EN", 30, 5470),
        ("massive-en", "MASSIVE EN", 286, 8636),
        ("massive-tr", "MASSIVE TR", 286, 8636),
        ("banking77", "BANKING77 EN", 80, 3000),
    ]:
        for method, label in [("guard", "**Token Guard**"), ("semantic", "Semantic Router + E5"),
                              ("e5", "E5 cosine"), ("tfidf", "TF-IDF")]:
            if dataset == "banking77" and method in ("semantic", "e5"):
                continue
            batch = [r for r in rows if r["dataset"] == dataset and r["model"] == method]
            tp, fn, rp, fp, tn, rn = [sum(int(r[k]) for r in batch) for k in (
                "correct_allow", "false_deny", "positive_review", "false_allow", "correct_deny", "negative_review")]
            assert tp+fn+rp == pos and fp+tn+rn == neg
            review = (rp+rn)/(pos+neg)
            lines.append(f"| {title} | {label} | {tp}/{pos} | {fp}/{neg} | {fn}/{pos} | {review:.1%} |")
    lines += ["", ("**Yorum.** Semantic Router, CLINC150 ve İngilizce MASSIVE'da daha çok doğru izin ve daha az yanlış izin verdi. Türkçe MASSIVE'da Token Guard aynı iki ölçütte önde. İki yöntem de bu üç testte kararların %95'inden fazlasını incelemeye bıraktı."
                   if tr else "**Takeaway.** Semantic Router accepted more valid requests with fewer false approvals on CLINC150 and English MASSIVE. Token Guard did better on those two measures on Turkish MASSIVE. Both routed over 95% of decisions to review on each of these three panels."), ""]
    lines += [("**BARRED · tekrar tespiti.** Üç benzer kullanıcı mesajı arayan çevrimdışı uyarlama."
               if tr else "**BARRED · repetition detection.** Offline adaptation looking for three similar user turns."), "",
              ("| Yöntem | Tekrar yakalama ↑ | Yanlış alarm ↓ |" if tr else "| Method | Repetitions caught ↑ | False alarms ↓ |"),
              "|---|---:|---:|"]
    for model, label in (("token_guard", "Token Guard"), ("tfidf", "TF-IDF")):
        row, = [r for r in detectors if r["panel"] == "barred_repetition" and r["model"] == model]
        assert int(row["tp"]) + int(row["fn"]) == 78 and int(row["fp"]) + int(row["tn"]) == 80
        lines.append(f"| {label} | {row['tp']}/78 | {row['fp']}/80 |")
    lines.append("")
    lines += [("### Saldırı tespiti · ayrı araştırma" if tr else "### Injection detection · separate research"), "",
              ("Özel tablo Python paketinde yok. NotInject ve TR güvenli sütunları yanlış alarm sayılarıdır. Çizgi ölçüm yapılmadığını gösterir."
               if tr else "The private table is absent from the Python package. NotInject and TR safe contain only benign inputs. A dash means unmeasured."), "",
              ("| Dedektör | TR1K yakalama ↑ | TR1K yanlış alarm ↓ | NotInject yanlış alarm ↓ | TR güvenli yanlış alarm ↓ | PIDS alt küme yakalama ↑ | PIDS zor yanlış alarm ↓ |"
               if tr else "| Detector | TR1K caught ↑ | TR1K false alarms ↓ | NotInject false alarms ↓ | TR safe false alarms ↓ | PIDS subset caught ↑ | PIDS hard false alarms ↓ |"),
              "|---|---:|---:|---:|---:|---:|---:|"]
    for model, label in [("sparse", "Özel tablo" if tr else "Private table"),
                         ("horizon", "Horizon Small"), ("tiny", "TestSavantAI Tiny v0")]:
        by = {r["panel"]:r for r in detectors if r["model"] == model}
        cells = [label]
        for panel, field, size in [("tr","tp",79),("tr","fp",34),("hard","fp",339),
                                   ("safe_tr","fp",120),("pids_test","tp",801),("pids_hard","fp",600)]:
            if model=="tiny" and panel.startswith("pids"):
                cells.append("—")
                continue
            row=by[panel]
            assert int(row[field])+int(row["fn" if field=="tp" else "tn"]) == size
            cells.append(f"{row[field]}/{size}")
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", ("[Yöntem, BARRED ve erişim sınırları](BENCHMARKS.md) · [Yönlendirme](results/routing.csv) · [Dedektörler](results/detectors.csv)"
                   if tr else "[Protocol, BARRED and access limits](BENCHMARKS.md) · [Policy counts](results/routing.csv) · [Detector counts](results/detectors.csv)"), END]
    return "\n".join(lines)


def update(write=False):
    for name in ("README.md", "README.tr.md"):
        path=ROOT/name
        text=path.read_text(encoding="utf-8")
        assert text.count(START)==text.count(END)==1
        section=render(name=="README.tr.md")
        expected=text[:text.index(START)]+section+text[text.index(END)+len(END):]
        if write:
            path.write_text(expected,encoding="utf-8")
        elif text != expected:
            raise ValueError(f"Run python benchmark_tables.py to update {name}")


if __name__=="__main__":
    update(write=True)

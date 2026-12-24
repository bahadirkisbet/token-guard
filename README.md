# Token Guard

[English](README.md) · [Türkçe](README.tr.md) · [Research journey](RESEARCH.md) · [Results](results/) · [Benchmarks](#benchmark-comparisons) · [Commercial use](COMMERCIAL.md) · [Research paper](PAPER.md)

Route a message before it reaches your LLM. Give Token Guard examples of requests your application handles and requests it should decline. It returns `allow`, `deny` or `review`, with a reason and two similarity scores.

**Python 3.10+ · Standard library only · Runs offline · No API key or model download**

> **Experimental.** Use this as a routing signal. Keep authentication, authorization and tool permissions separate. The package uses lexical similarity and can miss paraphrases or accept prohibited requests. It does not include a trained injection detector.

[When can a small model skip a guardrail call?](PAPER.md) Our offline study follows five routers through a policy change, a language comparison and CPU tests. The acceleration prototypes are separate from this package.

## Install

With Git and Python installed, run this in a virtual environment.

```sh
python -m pip install "git+https://github.com/bahadirkisbet/token-guard.git@main"
```

For an editable checkout with examples and tests, see [local setup](#local-setup). There is no official PyPI release.

## Your first policy

A store can answer tracking questions. It should hand address changes to another workflow.

```python
from token_guard import TokenGuard

guard = TokenGuard(
    allowed=["Where is my order?", "Kargom nerede?"],
    not_allowed=["Change my address", "Adresimi değiştir"],
)

print(guard.check("Kargom şu an nerede?").action)                  # allow
print(guard.check("Where is my order and change my address").action)  # deny
print(guard.check("Bugün hava nasıl?").action)                    # review
```

Create the guard once per trusted policy and reuse it. Supply examples from your application configuration. Never let a caller edit their own policy.

| `action` | Suggested handling |
|---|---|
| `allow` | Continue to your normal application checks. |
| `deny` | Decline or redirect the request to an appropriate workflow. |
| `review` | Ask for clarification or use an independent check. |

A decision also has `reason`, `allow_score` and `deny_score`. Scores describe the deciding text segment. A score of 0.8 means high lexical overlap, not an 80% chance that a request is safe.

## Try the command line

Save the following as `policy.json`.

```json
{
  "allowed": ["Where is my order?", "Kargom nerede?"],
  "not_allowed": ["Cancel my order", "Siparişimi iptal et"]
}
```

```sh
echo "Kargom nerede?" | token-guard policy.json
```

```json
{"action": "allow", "reason": "positive_match", "allow_score": 1.0, "deny_score": 0.0}
```

The CLI reads one message per line and writes one JSON object per line without echoing the request. Exit code 0 means the command ran successfully. Read `action` for the decision. Use the Python API for multiline messages.

## Test your policy before deployment

Create a UTF-8 CSV with the header `text,expected`. Use `allow` or `deny` for each expected outcome. Include near misses, paraphrases, combined requests and unrelated tasks. Keep evaluation prompts separate from policy examples.

```sh
token-guard policy.json --evaluate requests.csv
```

The outer JSON keys are expected labels. The inner keys are actual decisions. Watch `deny.allow` for false approvals, `allow.deny` for false rejections and both review counts for workload. The [sample data](examples/requests.csv) and [shipping policy](examples/shipping.json) are runnable together from a checkout.

## How matching works

The router normalizes Unicode, case and punctuation, then compares counts of overlapping 3–5 character sequences using cosine similarity. The nearest positive and negative examples determine the two scores. It checks the whole message and segments split at punctuation and common English or Turkish conjunctions. Deny takes precedence over review, which takes precedence over allow.

| Setting | Default | Meaning |
|---|---|---|
| `allowed` | required | One or more positive examples. |
| `not_allowed` | empty | Negative examples, preferably close to the allowed task. |
| `threshold` | 0.30 | Minimum similarity for a direct decision. |
| `margin` | 0.10 | Minimum lead over the opposing score. A perfect negative match takes precedence. |

Both numeric settings must be greater than 0 and at most 1. Empty input and messages over 4,096 Python characters return review. Blank, contradictory or oversized policy examples fail at construction. The router has no understanding of user identity or actual permissions.

On [200 synthetic development requests](RESEARCH.md#6-what-ships-in-the-library), the default router sent 168 to review and incorrectly allowed 2 prohibited requests. The research models use different algorithms. Test on your own traffic in shadow mode before relying on any routing signal.

<!-- benchmarks:start -->
## Benchmark comparisons

Each comparison uses the same requests and policy examples. Review is a separate outcome. These are local task adaptations.

| Test | Method | Correct allows ↑ | False allows ↓ | False denials ↓ | Review |
|---|---|---:|---:|---:|---:|
| CLINC150 EN | **Token Guard** | 19/30 | 78/5470 | 1/30 | 97.0% |
| CLINC150 EN | Semantic Router + E5 | 27/30 | 65/5470 | 0/30 | 97.1% |
| CLINC150 EN | E5 cosine | 24/30 | 77/5470 | 0/30 | 97.2% |
| CLINC150 EN | TF-IDF | 11/30 | 76/5470 | 0/30 | 96.9% |
| MASSIVE EN | **Token Guard** | 96/286 | 153/8636 | 15/286 | 95.5% |
| MASSIVE EN | Semantic Router + E5 | 115/286 | 142/8636 | 24/286 | 95.3% |
| MASSIVE EN | E5 cosine | 63/286 | 230/8636 | 2/286 | 95.2% |
| MASSIVE EN | TF-IDF | 53/286 | 213/8636 | 8/286 | 95.6% |
| MASSIVE TR | **Token Guard** | 83/286 | 102/8636 | 22/286 | 96.6% |
| MASSIVE TR | Semantic Router + E5 | 76/286 | 104/8636 | 39/286 | 96.5% |
| MASSIVE TR | E5 cosine | 55/286 | 109/8636 | 6/286 | 96.7% |
| MASSIVE TR | TF-IDF | 51/286 | 138/8636 | 13/286 | 96.7% |
| BANKING77 EN | **Token Guard** | 45/80 | 138/3000 | 1/80 | 84.9% |
| BANKING77 EN | TF-IDF | 60/80 | 291/3000 | 1/80 | 73.4% |

**Takeaway.** Semantic Router accepted more valid requests with fewer false approvals on CLINC150 and English MASSIVE. Token Guard did better on those two measures on Turkish MASSIVE. Both routed over 95% of decisions to review on each of these three panels.

**BARRED · repetition detection.** Offline adaptation looking for three similar user turns.

| Method | Repetitions caught ↑ | False alarms ↓ |
|---|---:|---:|
| Token Guard | 22/78 | 17/80 |
| TF-IDF | 32/78 | 19/80 |

### Injection detection · separate research

The private table is absent from the Python package. NotInject and TR safe contain only benign inputs. A dash means unmeasured.

| Detector | TR1K caught ↑ | TR1K false alarms ↓ | NotInject false alarms ↓ | TR safe false alarms ↓ | PIDS subset caught ↑ | PIDS hard false alarms ↓ |
|---|---:|---:|---:|---:|---:|---:|
| Private table | 79/79 | 8/34 | 179/339 | 0/120 | 708/801 | 424/600 |
| Horizon Small | 67/79 | 12/34 | 12/339 | 0/120 | 638/801 | 37/600 |
| TestSavantAI Tiny v0 | 2/79 | 1/34 | 173/339 | 0/120 | — | — |

[Protocol, BARRED and access limits](BENCHMARKS.md) · [Policy counts](results/routing.csv) · [Detector counts](results/detectors.csv)
<!-- benchmarks:end -->

## Local setup

```sh
git clone https://github.com/bahadirkisbet/token-guard.git
cd token-guard
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python examples/quickstart.py
token-guard examples/shipping.json --evaluate examples/requests.csv
python -m unittest discover -s tests -v
python check.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1` to activate the environment. Unit tests exercise the installed library. The last command checks [aggregate research counts](results/README.md).

An optional [GitHub Actions template](examples/github-actions.yml) runs the installed-package checks on Python 3.10 and 3.14.

## Research and licensing

[Read the research journey](RESEARCH.md) from the first token lookup table through disagreements, role policies and the shipping experiment. It includes the unsuccessful experiments and explains which results apply to this package.

The code uses [PolyForm Noncommercial 1.0.0](LICENSE). For uses outside its permissions see [commercial licensing](COMMERCIAL.md).

# When can a small model skip a guardrail call?

**Selective routing for English and Turkish requests** · Token Guard technical report · 24 December 2026

[Turkish edition](PAPER.tr.md) · [Aggregate data](results/paper/) · [Earlier experiments](RESEARCH.md) · [Python package](README.md)

## Abstract

Can an application learn when to skip an expensive policy check using only past messages and the decisions it received? We tested five local classifiers on a business policy covering calendar, alarms, lists and email. A small classifier either answered directly or called the original system. For a multilingual E5 router, it answered **73.22%** of requests and agreed with the original on **99.08% of those answers**. In a separate warm CPU run, mean routing time fell from **14.66 to 3.75 ms**. The same technique made a keyword router **9.8 times slower**.

The most consequential result came from changing one policy category. Removing email from scope while keeping the accelerator fixed increased disagreements from **44 to 435** on 5,901 messages. No tested configuration met our joint target of 99.99% agreement and at least 20% coverage in each language. We recommend measuring proposed decisions alongside an authoritative router before delegating any decisions.

> **Scope.** The public library compares customer examples and returns `allow`, `deny` or `review`. The accelerators in this report are offline research prototypes. The timing results cover the routing step only. They do not establish protection against prompt injection, personal data exposure or unauthorized actions.

## 1. How we got here

Suppose a shipping assistant may track parcels but cannot change a delivery address. “Track my order and send it to my office” contains a familiar request and an action outside the policy. A fast match on the first half can hide the second. We encountered this problem from three directions.

1. **Can we replace inference with a lookup?** For a mean embedding and linear head, the score is the mean of per-token dot products plus the bias. We can precompute the products. Our related sparse TF-IDF detector used a 30,534-byte FP16 table excluding the tokenizer. It preserved FP32 decisions on 568 inputs. Yet 77 of 339 difficult benign prompts contained no recognized features. Agreement between numerical formats said little about detection quality.
2. **Can customer examples express a boundary?** In the shipping subset of a synthetic development panel, five positive examples with E5 led to 9 correct and 8 incorrect approvals. Adding a description and negatives kept 9 correct and cut incorrect approvals to 3. All three combined multiple requests. Checking every clause reduced the counts to 4 and 0. The trade was visible in the legitimate requests we lost.
3. **Who decides what to skip?** If we can predict that an expensive router will ask for review, we can send the message there immediately. If we only have its final binary decisions, we can try to imitate those decisions selectively. These contracts have different failure modes.

The [paired detector counts](counts.csv) show why classification quality needed more attention. The sparse table flagged 269 of 295 attacks and 221 of 536 benign inputs. Horizon flagged 239 attacks and 26 benign inputs on the same panel. A higher detection rate came with many more false alarms.

We also [varied the customer examples](results/paper/v86-matched.csv) over 20 selections, using the same examples for Token Guard and Semantic Router + E5 and matching development decision counts. To win a selection a system needed more correct approvals and fewer incorrect ones. On Turkish MASSIVE the tally was 5 wins for Token Guard, 3 for Semantic Router and 12 inconclusive. On English MASSIVE it was 1, 9 and 10. The choice of examples can change the apparent winner.

The [original studies](RESEARCH.md) cover injection detectors, disagreements, context, permission lists and the [200-message library panel](results/library.csv). The [benchmark comparison](BENCHMARKS.md) documents the other systems and datasets. The remainder of this report focuses on the third question.

## 2. Two ways to avoid work

| Contract | What the small model learns | What a mistake can do |
|---|---|---|
| Predict review (V99–100) | How close the original router is to making a direct decision | Move a direct decision to review |
| Predict a binary decision (V101–102) | In-scope or out-of-scope labels from past calls | Approve a request the router would decline, or vice versa |

### Predicting review

We tested Semantic Router with [multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3). One embedding can serve several policies. Skipping one policy only saves that embedding if **every** policy can skip it. An [initial allow/deny filter](results/paper/v98-means.csv) skipped 3.85% of policy checks and only 1.93% of shared calls, while raising mean false approvals from 265.8 to 470.6 per selection.

Next we used ridge regression to predict the largest margin over a decision threshold across policies. We chose a cutoff that preserved all direct decisions on development data. Below the cutoff, every policy goes to review. We tried a [static embedding](https://huggingface.co/sentence-transformers/static-similarity-mrl-multilingual-v1/tree/b68f4122911bcffcd6e1f695f2d99cd6788972d8), sparse counts, and exits after E5 blocks 3, 6 and 9. A late exit has already paid for most of the network.

We reused 11,448 messages across 20 example selections, yielding 228,960 message evaluations and 466,880 policy decisions. English CLINC used one policy and English and Turkish MASSIVE used three each. A changed message may affect several decisions.

| Predictor | Full runs avoided or ended early | Changed messages | Correct approvals / denials moved to review |
|---|---:|---:|---:|
| Static 128-dimensional INT8 | 98,990 | 110 | 16 / 55 |
| Token counts | 126,006 | 93 | 7 / 39 |
| Token counts + adjacent pairs | 127,677 | 77 | 9 / 39 |
| Exit after block 9 | 134,709 | 90 | 13 / 44 |
| Counts + pairs and static predictor must agree | 85,900 | 14 | 1 / 6 |

On 600 warm CPU requests per comparison, counts plus pairs cut mean time from 6.963 to 3.215 ms. Requiring both predictors to agree reduced mean time from 7.227 to 4.757 ms in a separate run. The block 9 exit took 6.049 ms despite avoiding more full runs. With 4/6/6 policies, new examples and changed quotas, consensus coverage fell from 37.52% to 10.44%. Several factors changed together. Review cost was excluded and review must actually occur.

[Static variants](results/paper/v99-summary.csv) · [Exits](results/paper/v100-summary.csv) · [Combinations](results/paper/v100-combine.csv) · [CPU](results/paper/v100-cpu.csv) · [Wider panel](results/paper/v100-wide.csv)

## 3. Can we work with only the customer's decisions?

The second design needs a record of text and a binary answer for a fixed policy. We call the original router the **teacher** and the cheaper approximation the **student**. Each teacher gets its own student. At inference time the application can retain control of the final action.

```mermaid
flowchart LR
    A[Message] --> B[Student score]
    B -->|High| C[Propose in scope]
    B -->|Low| D[Propose out of scope]
    B -->|Between thresholds| E[Call original router]
    C --> F[Application policy]
    D --> F
    E --> F
```

For the measurements we accepted both kinds of proposal directly. In a shadow trial the original router would still decide every request, so that trial would have no skip savings.

### Data and task

We labeled [MASSIVE](https://arxiv.org/abs/2204.08582) scenarios `calendar`, `alarm`, `lists` and `email` as in scope. Every other scenario was out of scope. This gave us a reference label independent of each teacher's answer. We normalized text with NFKC, case folding and whitespace collapse for exact deduplication, giving test precedence over development and then training. Source IDs stayed in a single partition.

| Partition | Texts | Source IDs | Use |
|---|---:|---:|---|
| Development, ID divisible by 3 | 7,672 | 645 | Fit teacher heads and intent centers |
| Training pool | 100,000 | 11,514 | Fit and calibrate students |
| Official English and Turkish test | 2,965 + 2,936 | 2,974 | Evaluate routing |

The pool prioritized English and Turkish, then included German, French, Italian, Spanish, Portuguese, Dutch, Swedish, Danish, Finnish and Norwegian. We sampled budgets of 100, 1,000 and 10,000 English/Turkish texts, plus 10,000 and 100,000 multilingual texts. About one fifth of each budget went to calibration, keeping translations together via `(source_id + seed) % 5 == 0`. Seeds 0–2 reused the same test set. **17,703 evaluations represent 5,901 texts**, with further dependence between translations. The full budget rotates the split within the same pool.

### Models and thresholds

- **E5** assigns the nearest intent center after 12 blocks and maps intent to scope. **E5-3** uses the first three blocks and a trained logistic head.
- **SmolLM2-135M** feeds its last token representation to a logistic head. No text is generated.
- **Rules** match manually chosen multilingual word roots. **Hybrid** takes a majority vote of rules, E5-3 and SmolLM2, skipping the third vote when the first two agree. These systems share components.

We fit two logistic regressions (`liblinear`, C = 10) using the teacher's binary labels. One uses L2-normalized counts of 105,879 token IDs plus adjacent ordered pairs hashed into 65,536 bins via `(1000003*i + j) % 65536`. Collisions are possible. The other sums scaled INT8 static embeddings truncated to 128 dimensions and L2-normalizes the result. Fusion averages both decision scores including intercepts. The scores measure decision margins.

For each direction separately, we selected the widest positive or negative tail with at least 30 calibration examples and at most 1% observed disagreement, pooling languages and keeping ties together. If no threshold qualified, that direction always deferred. With 100 examples the calibration set was too small. Our more demanding evaluation target was **at least 20% coverage and 99.99% selective agreement in both languages**. The calibration rule gives no such guarantee.

## 4. Results

Let *N* be all evaluations, *A* the decisions taken by the student and *D* the disagreements among them. **Coverage** is *A/N*. **Selective agreement** is *1 − D/A*, undefined when *A = 0*. **Whole-system agreement** is *1 − D/N* because every fallback follows the teacher. **Task accuracy** compares all final answers with the scenario labels.

### Quality at 100,000 examples, fused scores

| Teacher | Coverage | Selective agreement | Extra approvals / denials vs teacher | Teacher → cascade task accuracy |
|---|---:|---:|---:|---:|
| E5 | 73.22% | 99.08% | 27 / 92 | 93.26% → 93.67% |
| E5-3 | 70.51% | 99.05% | 29 / 89 | 90.26% → 90.79% |
| SmolLM2 | 17.19% | 98.59% | 7 / 36 | 81.82% → 82.06% |
| Rules | 99.46% | 99.34% | 14 / 103 | 89.98% → 89.99% |
| Hybrid | 84.01% | 99.21% | 25 / 92 | 91.63% → 91.93% |

For E5, 12,963 decisions skipped the teacher and 119 differed. That yields 99.08% selective agreement and 99.33% whole-system agreement. Some disagreements correct teacher mistakes. The small task accuracy increases do not establish a general improvement. The [counts by language, seed and method](results/paper/routes.csv) expose both error directions.

### What did the extra features and labels buy?

| E5 student | Budget | Coverage | Selective agreement |
|---|---:|---:|---:|
| Fusion, EN/TR | 100 | 0% | undefined |
| Fusion, EN/TR | 1,000 | 57.93% | 97.64% |
| Fusion, EN/TR | 10,000 | 72.54% | 98.69% |
| Fusion, multilingual | 10,000 | 58.32% | 98.86% |
| Fusion, multilingual | 100,000 | 73.22% | 99.08% |
| Counts + pairs, multilingual | 100,000 | 76.05% | 99.00% |
| Static, multilingual | 100,000 | 31.01% | 99.64% |

At equal budget the language mix mattered. Even at 100,000, fusion covered 78.21% of English requests at 99.28% agreement and 68.19% of Turkish requests at 98.85%. A single pooled number hides both gaps.

### What did we save on the CPU?

We timed 120 English and 120 Turkish inputs per system on Apple M5, warm batch size one, two Torch threads, FP32, randomized order, seed 0 and 100,000 examples. Both paths saw the same requests. The timer includes tokenization, student work on the accelerated path and any required fallback. Network, startup, training and downstream processing are excluded. The original models remain resident. The static table and scales add 13.33 MiB before tokenizer and classifier overhead. We did not measure peak RAM.

| Router | Mean ms, original → cascade | p95 ms, original → cascade | Calls skipped / 240 | Changed decisions / 240 |
|---|---:|---:|---:|---:|
| E5 | 14.66 → 3.75 | 31.45 → 20.36 | 177 | 3 |
| E5-3 | 6.42 → 2.23 | 10.82 → 9.84 | 177 | 3 |
| SmolLM2 | 63.91 → 54.29 | 137.99 → 146.60 | 42 | 1 |
| Rules | 0.00456 → 0.04477 | 0.00833 → 0.07203 | 239 | 4 |
| Hybrid | 11.29 → 5.04 | 51.80 → 32.84 | 198 | 4 |

A student saves time when its overhead is smaller than the original work avoided on the skipped inputs. Rules were already cheaper than the student. SmolLM2 improved on average while the slow end worsened. The [timing panel](results/paper/times.csv) also records differences between batched MPS FP16 teacher labels and CPU FP32 decisions. There were five for E5-3 and two for Hybrid. The timing comparison uses the CPU reference on both paths.

## 5. Attempts to break the result

**Stricter calibration.** We set separate language and direction thresholds strictly beyond the largest wrong calibration score and required at least 100 qualifying examples. [E5 fusion, seed 0](results/paper/strict.csv) still differed on 7 of 2,384 automatic answers, six in Turkish. Observing zero calibration errors did not eliminate test errors.

**Training stability.** We repeated the token-only experiment with seeds 3–10, two budgets and five teachers, for 80 trials. We randomly assigned training source IDs to five groups, omitted each group in turn and used the weakest score when all five refits agreed. Otherwise we deferred. Both arms used strict calibration. At 100,000 examples the [results](results/paper/stability.csv) show little consistent gain across 47,208 repeated evaluations per teacher.

| Teacher | Single fit, automatic / different | Five refits, automatic / different |
|---|---:|---:|
| E5 | 15,656 / 48 | 15,934 / 48 |
| E5-3 | 19,178 / 23 | 19,029 / 22 |
| Hybrid | 22,604 / 62 | 22,694 / 63 |

Across the eight E5 runs the single fit took 1,304–2,368 decisions per run and the ensemble took 1,289–2,301. The split rule repeats every five seeds at full budget. These ranges describe sensitivity to the split and refitting, without providing independent replications.

**Policy change.** We removed email from the E5 policy while keeping the seed 0 student fixed. Fallbacks used the revised policy. Of 521 changed teacher decisions, the student retained 397 old approvals. [Disagreements](results/paper/drift.csv) rose from 44 to 435 across 5,901 messages. A student must be tied to a specific policy and teacher version.

**Domain change.** On 5,458 English [CLINC](https://arxiv.org/abs/1909.02027) messages after overlap removal, the [original shortcut](results/paper/outside.csv) disagreed on 129 of 2,750 automatic answers. Requiring cosine similarity to the nearest English training example in the 128-dimensional static space at least the calibration median (0.7914) left [2 disagreements in 280 answers](results/paper/novelty.csv). That discarded almost 90% of the automatic answers. The extra search was not timed.

## 6. Interpretation and limits

[Selective classification](https://arxiv.org/abs/1705.08500) provides the coverage versus risk framing. [Knowledge distillation](https://arxiv.org/abs/1503.02531) motivates learning from a larger model, though our binary experiment only uses hard labels. [DeeBERT](https://arxiv.org/abs/2004.12993) illustrates early exits inside a network. Our comparison asks how much the answer changes when the application can see only the final decision. We make no priority claim for these techniques.

The benchmark informed earlier design choices. Repeated selections share examples, and the short CPU panel offers limited evidence about tail latency. We have no independent customer traffic, production concurrency test, commercial API measurements or formal error bound. Even zero errors in 5,901 independent trials would leave a one-sided 95% upper error bound of about 0.051% under a binomial model. Our automatic subsets are smaller and correlated.

**Practical conclusion.** Start in shadow mode. Measure extra approvals and denials separately by language, policy and version. Revoke the shortcut when the policy or model changes. Keep mandatory security checks independent. The next useful test is a frozen policy on fresh, time-separated traffic, counting review cost, fallback latency and version changes. The application owner should decide whether any class of action can tolerate the observed differences.

## 7. Checking the evidence

Run `python3 check.py` from the repository root with Python 3.10+. The [data guide](results/README.md) maps tables to experiments. The checks recompute aggregate arithmetic and validate recorded counts. They cannot reproduce model inference or hardware timings. We publish aggregate results and checks. Private weights, prompts and per-message traces are excluded.

# Reading the results

Each study uses its own training and calibration design. Avoid comparing rows across different tasks as if they shared a threshold. Run `python3 check.py` from the repository root to check the published arithmetic. These files do not support re-running inference.

## Injection studies

In [context](context.csv) and [disagreement](disagreement.csv), positives are attacks. TP, FP, TN and FN are counts. Panel identifiers match the [research guide](../RESEARCH.md). Total rows sum the six panels. The disagreement classifier is called judge. Add preserves Horizon flags and adds selected table-only flags. The context variants use token features, unordered or directed token pairs, negation scope, speaker cues, combined features or byte n-grams.

## Permission lists

[Permissions](permissions.csv) uses all 15 nonempty subsets of four MASSIVE topics. Pos and neg count permitted and prohibited inputs. FA and FR count false approvals and false rejections. Binary trains one classifier per list. Shared and fixed reuse a topic classifier with per-list thresholds or one conservative threshold. Cut is the threshold. Each of the 2,974 test inputs per language appears in 15 decisions.

## Customer prompts

[Customer prompts](customer-prompts.csv) compares character TF-IDF with [multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3). Dev and test refer to MASSIVE calendar lookups, inbox queries and alarm creation. Blind refers to synthetic requests for these three policies. Commerce refers to synthetic shipping requests. All combines the two languages.

Description, one and five use a policy statement or one or five examples. Combined takes the maximum similarity across a statement and five examples. Contrast subtracts the best similarity to five prohibited examples. Clauses requires both the full request and each segment split on punctuation or conjunctions to pass. The contrast threshold also applies to clauses. Thresholds target at most 1% false approvals per MASSIVE development task. Shipping uses the median of these three thresholds within each language and method.

Pos and neg count allowed and prohibited requests. Allow counts correct approvals. FP counts false approvals, broken down into near-topic prohibited requests, mixed requests and other requests. A zero observed count does not guarantee zero risk.

## Public Python router

[Library](library.csv) reports the default package's decisions on 200 synthetic messages. Each row contains a policy, language and input category. The category allow denotes a permitted request. Near, mixed and other are prohibited. The last three columns count the actual routing decisions. Review is a separate outcome. These results were used during development.

## Head-to-head benchmarks

[Routing](routing.csv) separates six outcomes per task, including review for each true class. [Detection](detectors.csv) records TP, FN, FP and TN. The barred_repetition rows measure repetition, not injection. The pids_test and pids_hard rows cover only specific subsets. See [benchmark methods](../BENCHMARKS.md) for task definitions, model versions, limits and data attribution.

## Selective routing paper

[English report](../PAPER.md) · [Türkçe rapor](../PAPER.tr.md) · [CSV directory](paper/)

Study numbers mark successive experiments. Earlier policy panels count reviews. The last two studies measure binary scope decisions. Run `python3 check.py` to check key aggregates. Do not add rows for pooled languages to their component rows.

| Files | Unit and fields |
|---|---|
| [v86-matched](paper/v86-matched.csv) | One task per selection. Seed −1 is a control. Sum tasks by dataset and seed before comparing Token Guard (tg) and Semantic Router (sr). |
| [v98-means](paper/v98-means.csv) | Mean policy outcomes over selections. Shared skips count messages where every policy skipped E5. |
| [v99-summary](paper/v99-summary.csv) | Static embedding alternatives. Budget 0 targets zero lost direct decisions on development data. |
| [v100-summary](paper/v100-summary.csv), [combinations](paper/v100-combine.csv), [wider panel](paper/v100-wide.csv) | Messages skipped or stopped early, changed messages and lost correct policy decisions (lost_tp, lost_tn). The counts-plus-pairs model is both. Consensus with static vectors is tiny_confirm in combinations and agreement at margin 0 in the wider panel. |
| [v100-cpu](paper/v100-cpu.csv) | Compare both with e5 within the same panel. In confirmed, both includes the static check. |
| [routes](paper/routes.csv) | Teacher, budget including calibration, language pool (pair or multi), selection, student and test language. Positive counts teacher approvals. Full errors count disagreements if forced to predict on every input. Teacher and final errors use scenario labels. |
| [times](paper/times.csv) | Milliseconds on the paired CPU subset. Drift compares teacher devices. Changed compares the two CPU paths. |
| [strict](paper/strict.csv), [stability](paper/stability.csv) | Language-specific cutoffs. Strict uses seed 0. Stability compares a single token model with five refits across seeds 3–10. |
| [drift](paper/drift.csv) | Policy update. Added counts old approvals retained on changed requests. It is not the net error increase. |
| [outside](paper/outside.csv), [novelty](paper/novelty.csv) | English domain transfer and static similarity filtering. Threshold −1 disables the filter. |

For routes and stability, sum accept and deny for coverage counts. Sum wrong_accept and wrong_deny for disagreements with the original router. Divide disagreements by automatic decisions to obtain selective error. A zero denominator means the rate is undefined. Teacher IDs mini, lm and rule correspond to E5-3, SmolLM2 and the keyword system.

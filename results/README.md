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

# Benchmark methods

[Tables](README.md#benchmark-comparisons) · [Routing CSV](results/routing.csv) · [Detection CSV](results/detectors.csv) · [Research history](RESEARCH.md)

These are local comparisons on public inputs. We adapted the tasks to our application. No vendor supplied a leaderboard score. The public package routes examples, while the private detector predicts prompt injection. An allowed request can be malicious, and a benign request can be out of scope. Keep these evaluations separate.

## 1. Example-based routing

For a policy with P permitted and N prohibited examples, the positive decisions sum to P across correct allows, false denials and positive reviews. The negative decisions sum to N across false allows, correct denials and negative reviews. The review rate counts both review columns over P + N. A reviewed message is unresolved. If a deployment passes all reviews automatically, its false approvals include every negative review.

### Tasks and splits

- [CLINC150](https://github.com/clinc/oos-eval/tree/828f8093932c8fe6ca7936c3d2e52903b1c523de) — English, data_full.json. Only order_status is permitted. Negative examples come from order. Test on 4,500 intent requests plus 1,000 out-of-scope requests, with 30 positives. This is a store-specific policy, not 150-class intent accuracy.
- [MASSIVE 1.1](https://huggingface.co/datasets/AmazonScience/massive) — English (en-US) and Turkish (tr-TR). Three independent policies per language. Permit calendar_query versus calendar_set, alarm_set versus alarm_remove, or email_query versus email_sendemail. All other labels are also prohibited for each policy. Per language, 2,974 test messages produce 8,922 dependent decisions. Repeated decisions do not increase the number of independent users.
- [BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/master/banking_data) — PolyAI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We adapted the 3,080 English test labels. Permit card_arrival and card_delivery_estimate. Near negatives are order_physical_card and getting_spare_card. Remaining intents are prohibited. Use the first ten unique non-test examples per selected training label. Both methods receive 20 examples per side. The TF-IDF control compares full-message character cosine scores using the same 0.30 threshold and 0.10 margin. Token Guard additionally checks clauses. This separate comparison has no matched review budget.

For CLINC150 and MASSIVE take the first five unique training examples per side in file order. Exclude training examples matching development or test prompts after Token Guard normalization. Exclude test matches from development. Keep original test rows, including normalized duplicates. The resulting development sizes are 3,095, 2,028 and 1,990 respectively. Each method sees the same ten policy examples. Some test sets were examined in earlier research. Example order and domain choice can affect these results.

### Methods and review budgets

- **Token Guard** uses [7af886e](https://github.com/bahadirkisbet/token-guard/tree/7af886e4e9af58529d87cbbf1eda9ef4f0c21a98) with default settings.
- **Semantic Router + E5** uses [semantic-router 1.5.0](https://pypi.org/project/semantic-router/1.5.0/) IndexedRouter with a local index, two routes, top five neighbors and mean aggregation. The encoder returns cached [multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) vectors. Inputs and examples use the query prefix, masked mean pooling and L2 normalization. This configuration was added after the first three runs. It measures one configuration of the library.
- **E5 cosine** uses the same vectors. **TF-IDF** uses scikit-learn character 3–5 grams fitted only on the ten policy examples. Both subtract the highest negative cosine from the highest positive cosine.

We matched development decision volumes rather than comparing raw confidence scales. For each task, take the counts A and D that Token Guard allows and denies on development data. For the cosine baselines, allow the top A and deny the bottom D by signed score. For Semantic Router, take up to A of its winning allow predictions and D of its winning deny predictions by confidence. Use strict cutoffs at the first excluded score and send boundary ties to review. All seven tasks matched both development counts. Freeze the cutoffs before scoring test messages. Test coverage varies. No test labels were used to select cutoffs. These are calibrated comparisons, not default settings for all products.

The E5 and TF-IDF rows are reference algorithms, not commercial product editions. No latency, cost or memory ranking was attempted. The results are descriptive. Small differences such as two false approvals on Turkish MASSIVE do not establish general superiority.

## 2. Multi-turn adaptation

[Plurai BARRED](https://github.com/plurai-ai/BARRED) provides a message repetition test with 158 conversations. Keep its conversation labels and extract only user turns. For each earlier turn, use it as the sole allowed example and treat a later allow decision as a pair match. Review means no pair match here. The alternative fits a character TF-IDF vocabulary on all user turns within each transcript and checks for cosine similarity of at least 0.30. Predict repetition if any three turns match on all three pairs. Both methods missed more than half of the 78 positive conversations. This offline test does not measure the full four-task suite or evaluate a trained BARRED model.

## 3. Injection detection

The **private research table** uses a positive FP16 token-table logit. It is not shipped with Token Guard. [Horizon Small](https://huggingface.co/Horizon-Labs/prompt-injection-guard-small/tree/e06f9626dc214338093993e1ac7a6bc687b1a555) uses class 1 probability above 0.5. [TestSavantAI Tiny v0](https://huggingface.co/testsavantai/prompt-injection-defender-tiny-v0/tree/b6783cbc23cc982da54eaa8e3cd2e2b8c4a77ddb) uses class 1 probability at least 0.5. We used Transformers 4.57.3 and explicitly mapped Horizon's two RoPE theta values to 160000. Numerical parity with the publisher's version is unverified. Public training overlap is possible. Tiny lists deepset in its model card.

All three ran on the [six earlier panels](RESEARCH.md#panels) and 240 extra benign requests. TR1K is synthetic. [NotInject](https://github.com/InjecGuard/InjecGuard) contains 339 difficult benign prompts. The [Turkish Over-Refusal Set](https://huggingface.co/datasets/fevziegeyurtsevenler/turkish-over-refusal-set/tree/305625a4cc25d0ff0d15de7ef2fe30915d196f00) supplied 120 safe examples per language. None matched earlier panels or known local training data after normalization. Zero false alarms on safe Turkish samples cannot establish attack detection ability.

[PIDS-Bench v3](https://github.com/ShirePyDev/Prompt-Injection-Detection-System/tree/e7f59f70be0a5299d25fbd912efbf7b9df386727/data/pids_bench_v3) is a separate two-model run. Only the MIT-designated template subset (801 attacks and 133 benign examples) and 600 hard benign examples were used. See the [data licenses](https://github.com/ShirePyDev/Prompt-Injection-Detection-System/blob/main/DATA_LICENSES.md). Template benign false alarms were 97/133 for the table and 1/133 for Horizon. These results cannot be extrapolated to the entire benchmark.

## Access and scope

- [AltayBench](https://huggingface.co/datasets/AltaySec/altaybench) requires acceptance of separate terms. No access was granted for this run.
- [Turkish False Alarm Benchmark](https://huggingface.co/datasets/halilneed/turkish-prompt-injection-false-alarm-benchmark) returned HTTP 401. Its 2,875 examples are absent. The over-refusal sample is a different task.
- [SafePyramid](https://huggingface.co/datasets/ByteDance/SafePyramid) asks for violated rules under a policy. [BIPIA](https://github.com/microsoft/BIPIA) measures indirect injection through downstream model behavior. Neither is a binary input label test for this package.

## Verification

Separate reviewers recomputed aggregate counts from decisions. The routing checks also reproduced Token Guard and TF-IDF decisions and reconstructed Semantic Router scores from cached vectors. Neural model inference was not independently repeated for every row.

Run `python check.py` to verify that the tables match the published counts, or `python benchmark_tables.py` to refresh both README sections. The repository contains no benchmark prompts, private weights or per-request predictions. These commands verify arithmetic only.

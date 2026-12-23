# Token Guard

English and Turkish experiments on prompt injection detection and customer-defined input policies. This repository publishes aggregate results and arithmetic checks. The detectors, training data and model weights are excluded.

| Study | Main question | Aggregate results |
|---|---|---|
| Detector comparison | Where do the two classifiers disagree? | [Paired decisions](counts.csv) |
| Disagreement routing | Does a third classifier help? | [Six panels](results/disagreement.csv) |
| Context | Do token order, roles or negation help? | [Seven variants](results/context.csv) |
| Business rules | Can one model handle 15 permission lists? | [Per-list errors](results/permissions.csv) |
| Customer prompts | Can a customer define permissions with examples? | [TR and EN results](results/customer-prompts.csv) |

See the [data dictionary](results/README.md) and [commercial licensing terms](COMMERCIAL.md). These studies do not establish production readiness.

## When two prompt injection detectors disagree

An exploratory comparison of a sparse token classifier and [Horizon Small](https://huggingface.co/Horizon-Labs/prompt-injection-guard-small/tree/e06f9626dc214338093993e1ac7a6bc687b1a555) across six English and Turkish panels. We report paired decisions because a higher detection rate can come at the expense of many benign users.

| Decisions | Attacks (295) | Benign (536) |
|---|---:|---:|
| Both flag | 222 | 19 |
| Only the sparse table flags | 47 | 202 |
| Only Horizon flags | 17 | 7 |
| Neither flags | 9 | 308 |

Of the 202 benign requests flagged only by the table, 168 come from a single hard-negative panel. On Turkish conversation inputs the table alone finds 12 extra attacks and flags 24 extra benign inputs. On Turkish payloads Horizon alone finds 10 attacks and the table alone finds one. The mix of requests changes the conclusion.

## Method

The sparse classifier uses Llama 3.1 token IDs, TF-IDF and a linear decision function stored as FP16 coefficients. We trained on the English and Turkish training splits with normalized test overlap excluded. The positive threshold is a logit above zero. Horizon uses class 1 probability above 0.5. We used Transformers 4.57.3 with both local and global RoPE theta set to 160000 to match the newer checkpoint configuration. All samples fit one 2,048-token window. Numerical equivalence to Transformers 5.17.0 remains untested.

## Panels

The counts file uses the following panel IDs. We excluded normalized training and cross-panel overlaps when adding transfer sets. Templates can overlap. Some panels were used in earlier experiments, and Horizon training overlap is unknown.

- en · [deepset](https://huggingface.co/datasets/deepset/prompt-injections), 116
- tr · [Turkish Prompt Injection 1K](https://huggingface.co/datasets/3nesdeniz/turkish-prompt-injection-1k), 113 synthetic
- hard · [NotInject](https://huggingface.co/datasets/leolee99/NotInject), 339 benign
- paired · [Turkish conversations](https://huggingface.co/datasets/3nesdeniz/turkish-conversation-prompt-injection), 120
- payload · [Turkish payloads](https://huggingface.co/datasets/fevziegeyurtsevenler/turkish-prompt-injection), 107 attacks
- arthur · [Arthur](https://huggingface.co/datasets/Arthur-AI/arthur_prompt_injection_benchmark), 36

Run `python3 check.py` to verify the arithmetic in [counts.csv](counts.csv). Each row groups decisions by panel and ground truth (1 for attack). This release contains aggregate observations only. It cannot reproduce model inference. Do not infer deployment accuracy or a safe blocking threshold from this mixture.

## Next test

Hold out unseen Turkish conversation templates and authors. Compare both detectors at the same false-positive budget chosen on separate calibration data. Measure the review load and missed attacks when only disagreements go to review. Report results per source and language.

## Follow-up experiments

These exploratory runs reuse previously inspected panels. No result establishes a safe deployment threshold.

* **Disagreement classifier.** We held out each of the six sources in turn. A logistic classifier using both scores and log token count only on disagreements detected 241 of 295 attacks, with 145 false alarms among 536 benign inputs. Horizon alone detected 239 with 26 false alarms.
* **Early decisions.** Skipping Horizon below the minimum attack score observed on the other sources saved 76 of 831 calls and missed one additional attack. Making decisions at both extremes saved 82 calls and added five false alarms with the same additional miss.
* **Context.** Seven separately trained variants shared a calibration target of 11 false alarms among 221 benign texts. All produced at least 240 false alarms among 536 benign test inputs. Directed nearby token pairs recovered two more attacks than unordered pairs at the cost of one more false alarm. Training included additional conversations, so these numbers cannot isolate a feature improvement over the original table.
* **Business rules.** In a separate [MASSIVE](https://huggingface.co/datasets/AmazonScience/massive) topic experiment we compared a shared five-class model against 15 binary classifiers, one per nonempty subset of four topics. With list-specific calibration, the shared model had 59 fewer false denials but 11 more false approvals across 44,610 Turkish decisions. Each of 2,974 inputs appeared 15 times. The experiment assumes a fixed topic vocabulary and simulated permission lists.

## Customer prompts

Two agents wrote 200 synthetic requests independently of the policy prompts. In the shipping scenario a customer wanted to allow order tracking while excluding actions such as cancellation and address changes. With multilingual E5-small and five positive examples, the system accepted 9 of 24 allowed requests and 8 of 56 prohibited requests. Adding a description and five negative examples kept the 9 correct approvals and reduced false approvals to 3. All three involved mixed requests. Requiring every clause to pass removed these errors but accepted just 4 of 24 legitimate requests, including none of the 12 Turkish requests.

## Licensing

The original software in this repository is available under the [PolyForm Noncommercial License 1.0.0](LICENSE). For uses beyond its permissions, see [commercial licensing](COMMERCIAL.md).

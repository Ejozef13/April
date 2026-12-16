# Reading the measurements

The [benchmark](../benchmarks/README.md) generates 25 original miniature policies, one denied file and one injection fixture. Each allowed file fits one chunk. Five topics are development-only and 20 are test-only. Queries include exact codes, authored paraphrases, procedural questions, topic pairs and underspecified last words. Relevant IDs come from the originating topic or pair. The test split contains 100 positive and 12 negative requests. Negative templates reuse concepts across splits. Templates, tiny documents and single intended labels for ambiguous queries limit generalization.

FTS5 uses the original tokenizer expression and SQLite rank on identical authorized passages, lifting the original top-three cap. SQLite itself uses BM25 ranking by default. The standalone BM25 implementation tokenizes and scores separately. Each engine gets a development warm-up. Latency excludes warm-up, generation and speech. SQLite size excludes memory used by vectors. The JSON reports setup costs separately and absolute and fractional changes from FTS5. Missing denominators yield null.

Positive metrics average over answerable queries. Recall counts the relevant fraction retrieved. Precision divides by K even for short lists. MRR uses the first hit within 20. Binary NDCG discounts lower ranks. Context metrics use the actual first five returned passages. Abstention means an empty list on a negative case. This differs from an LLM declining to answer. See [measured results](../benchmarks/results.md).

Hybrid improved Recall@5 by 0.04 absolute, about 4.8% relative. Dense had the highest MRR. Neither returned an empty list on any of the 12 negatives. FTS5 and BM25 abstained on eight. No restricted or attack chunk appeared. These results favor keeping the original default while evaluating a better abstention policy on development data.

## Qualitative development review

Reviewing nine development outputs against their source rows showed FNOL, INV42, RET7 and REC3 first for both FTS5 and hybrid. Both retrieved claims and billing for the combined question. Both missed claims in the first three for “report a new accident”. Hybrid returned unrelated policies for executive salaries and orbital mechanics. Both matched incidental words in the injection query. These are inspection notes, with no independent human annotator or judge calibration.

The recorded graph run uses a first-passage fixture with FTS5. It matched the exact citation set on 60% of positive questions and abstained on eight of twelve negatives. It cannot supply both citations for a pair. Invalid-output and token counts from this fixture say nothing about a real model. Optional DeepEval faithfulness and relevancy run only on cited live answers with an explicit local judge. Report judge name, coverage and disagreement with human reviewers. A judge may reward fluent errors or share generator biases. No live judge, reranker or speech scores are reported.

## April 3.0

The newly added evidence check can withhold candidates before model invocation. Read [the current report](../reports/engineering.md) and [measurement definitions](benchmark-methodology.md). The historical generator fixture and raw retrieval results above are retained for comparison.

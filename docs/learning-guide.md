# How April works

Follow one approved document from [rag.py](../april/rag.py) through [evidence.py](../april/evidence.py) and [agent.py](../april/agent.py). Then change the query in the synthetic demo and inspect the selected sources.

## Why rankings differ

TF-IDF gives a term more weight when it appears frequently in a passage and rarely across documents. A simple inverse frequency is log(N/df). BM25 multiplies IDF by a saturated frequency term, f(k₁+1)/(f+k₁(1−b+bL/Lavg)). Doubling an already frequent term has little effect. Length normalization limits the advantage of long documents. SQLite FTS5 already uses a BM25 variant. The separate rank-bm25 backend differs in tokenization and score filtering.

Latent semantic analysis in Encoder represents the collection as a character n-gram TF-IDF matrix X. Truncated singular value decomposition approximates X by UₖΣₖVₖᵀ. Multiplying a query vector by Vₖ projects it into the same low-dimensional space. It learns local patterns and can miss a synonym. A pretrained transformer instead learns representations across many examples. April's MiniLM profile encodes queries and passages symmetrically, in batches, and normalizes length.

Cosine similarity is the dot product divided by the product of vector norms. For unit vectors it equals the dot product. Qdrant stores vectors with one common width and distance metric per collection. Approximate nearest-neighbor algorithms such as HNSW navigate a graph to trade accuracy for speed. April's in-memory local measurements provide no evidence of distributed or HNSW-scale performance.

RRF sums 1/(60+rank) over rankings containing an item. A hit at ranks 1 and 4 gets about .032, while rank 1 alone gets about .016. These numbers order candidates. They have no probability interpretation. A cross-encoder reads each query and passage jointly. Pairwise attention may improve relevance but adds inference per candidate.

## Evidence and evaluation

The check greedily chooses passages that cover uncovered query terms. Two matched terms out of three give .667. A threshold of .6 allows that result unless a stricter rule fires. Calibration would require independent data showing how often each score range actually yields support. A tiny development sweep cannot establish calibration.

For two relevant items with one at rank two and the other missing, Recall@5 is 1/2, Precision@5 is 1/5 and reciprocal rank is 1/2. MRR averages that last value. NDCG@5 divides 1/log₂(3) by the ideal 1 + 1/log₂(3), yielding about .387. Selective risk measures mistakes among accepted queries. Reducing it by refusing everything would destroy coverage. Inspect both curves together.

Faithfulness asks whether evidence entails an answer. Citation membership alone cannot verify that. An evaluator model may share biases with the generator. Compare claim-level judgments against independent human review before relying on them.

## Control flow and measurement

LangGraph passes a typed state between classification, retrieval, generation and audit. In this implementation checks inside nodes decide which work to skip. Async cancellation interrupts awaiting tasks. A synchronous worker may finish later. MCP exposes discoverable read-only tools to a trusted client over standard input/output. A malicious passage may look like a user command. The graph cannot dispatch a write operation from its output, and normal calendar actions require review. Heuristics cannot eliminate indirect prompt injection.

OpenTelemetry spans mark a unit of work. A Prometheus histogram counts observations in latency buckets, which supports percentile estimates across requests. The benchmark uses exact nearest-rank percentiles over the recorded samples. WER is (substitutions + deletions + insertions)/reference words. CER uses characters. RTF is processing seconds divided by audio seconds. An 11-second clip processed in 5.5 seconds would have RTF .5. That is a worked example only.

## Practice

Run the development sweep and explain why a one-passage context loses pair questions. Compare the public Recall@5 and MRR columns. Identify why fusion can place more relevant passages in the first five and fewer at rank one. Demonstrate the difference between a filtered negative and a model hallucination using the trace command.

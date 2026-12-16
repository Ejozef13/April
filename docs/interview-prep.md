# Interview guide

**Why keep multiple retrieval modes?** A rare policy code benefits from exact matching. BM25 weights term frequency with saturation, document length and term rarity. FTS5 already uses a BM25 variant. Separate scoring makes tokenizer and ranking differences measurable.

**What does an embedding represent?** It maps a passage into a vector. A pretrained sentence encoder can align paraphrases. Our offline LSA baseline compresses corpus n-gram patterns and can miss synonyms. Cosine similarity is the dot product divided by both vector lengths. Qdrant stores vectors and retrieves nearby points. The embedded version here rebuilds from approved passages.

**Why fusion and reranking?** RRF sums reciprocal ranks with an offset of 60, so the two backend scores need no common scale. A cross-encoder reads query and passage together and can capture interactions that independently encoded vectors miss. Scoring pairs costs more, so only 30 candidates reach it. Its measured effect remains unknown.

**Where is agency bounded?** LangGraph manages typed state across routing, retrieval, structured generation and audit. MCP standardizes how a client lists and calls tools. Tool exposure is a permission decision. A citation check validates membership while entailment requires separate review.

**How would you decide whether to ship?** Recall@K is the fraction of relevant items among the first K relative to all relevant items. MRR averages the reciprocal rank of the first correct result, scoring a miss as zero. Here the recall improvement came alongside poor abstention. Evaluate on longer documents and review false positives before switching defaults.

**How do you evaluate speech?** WER divides substitutions, deletions and insertions by reference word count. CER uses characters. RTF divides transcription seconds by audio seconds. Below one means faster than real time. Also measure voice turnaround, interruptions, recovery and hardware placement.

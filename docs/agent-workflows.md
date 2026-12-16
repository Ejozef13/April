# Read-only agent

Enable live mode and a nonlegacy backend after [indexing](rag-pipeline.md). Start the normal server. A direct request can be made with

```bash
curl -fsS http://127.0.0.1:8765/api/ask -H 'Content-Type: application/json' -H 'X-April-Client: local' -d '{"query":"What is the invoice reconciliation procedure?"}'
```

LangGraph carries the question, selected route, passages, attempts, token count when available, validated result and outcome through one invocation. An exact time request selects the clock. Other questions select approved documents. A maximum of three excerpts goes to local Ollama as JSON with an untrusted-data instruction. Pydantic checks the response shape and a separate check requires every citation to match an actual returned ID. Failed validation or transport gets one retry, then Unknown. Empty results abstain immediately. Citation membership cannot prove entailment.

The graph keeps no cross-request history. It cannot write calendar entries or execute generated commands. Use the existing interactive confirmation path for sensitive actions. The shared deadline cancels async generation. An already-running synchronous retrieval thread may finish after cancellation. One local request runs at a time with a limit of twenty per rolling minute.

For a trusted local MCP client, run `.venv/bin/python -m april.mcp_tools` over stdio from the checkout. The tools are local_time and search_documents. Granting access to a client lets that client see returned passages. Keep remote clients disconnected. The graph and MCP share functions without an additional agent or server hop.

## Evidence and refusal

The retrieval node now evaluates evidence before generation. Insufficient support, ambiguity, explicit conflict, disallowed requests and restricted-topic signals produce machine-readable reasons in search results and CLI traces. A weak or conflicting request yields Unknown. For tied ambiguous topics the graph asks which document was intended. An authorized passage is still untrusted. The generator cannot call calendar or email tools. The personal voice path retains its own approval workflow. See [agent fixtures](../reports/agents-cfc29ae93e96.json).

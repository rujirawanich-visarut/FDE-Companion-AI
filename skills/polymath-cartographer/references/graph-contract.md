# Graph contract 1.0.0

Standard-library helper; Python 3.11 compatible. Input limit: 1 MiB UTF-8, 200 nodes, 1000 edges. Reject duplicate JSON keys, non-finite constants, unknown fields, duplicate IDs, dangling edges and malformed types. No labels or diagram text are executed.

Copilot edition 1.1.0 portability patch: stdout/stderr JSON uses ASCII escapes for Unicode text so it can be emitted even under an ASCII-only host output encoding. JSON parsing restores the original labels/source text. This changes serialization only, not graph schema or algorithm semantics.

## JSON input

```json
{
  "schema_version": "1.0.0",
  "nodes": [{"id": "A", "label": "Request"}, {"id": "B", "label": "Review"}, {"id": "C", "label": "Delivery"}],
  "edges": [
    {"id": "e1", "source": "A", "target": "B", "kind": "dependency"},
    {"id": "e2", "source": "B", "target": "C", "kind": "dependency"}
  ],
  "entry_nodes": ["A"],
  "target_nodes": ["C"]
}
```

Root required: schema_version, nodes, edges. Optional: entry_nodes, target_nodes. At least one node. IDs: `[A-Za-z_][A-Za-z0-9_-]{0,63}`.

Node required: id. Optional: label, source_ref, cluster (nonempty strings <=2000 characters), parent (existing node ID). Parent links must be acyclic. Clusters are declared labels, not inferred containment.

Edge required: id, source, target. Optional: kind, sign, label, source_ref. Kind defaults to unspecified; allowed: sequence, dependency, information_flow, causal, unspecified. Sign: + or -, allowed only for causal edges. Missing causal signs stay unknown. Supplied kinds/signs do not authenticate causation. Preserve parallel edges by ID.

Entry/target lists contain unique existing IDs, not inferred goals. Intermediate-node removal checks each reachable declared pair separately, excludes endpoints, and reports initially unreachable pairs separately. It ignores operational fallback, capacities, timing and conditions. Without both lists, cut analysis is unavailable.

Outputs: normalized graph; declared hierarchy/clusters; weak and strongly connected components; cyclic components; orphans; sinks; degree centrality; condensation DAG layers; intermediate-node cuts. In/out degree centrality counts unique neighbors excluding self divided by n−1 (singleton 0). Layers use all edge kinds and represent topology, not duration. Cyclic components do not enumerate every simple cycle.

Only components whose nodes each have exactly one internal incoming and outgoing edge are classified for cycle polarity, and only when all internal edges are causal and signed. Even negative-sign parity: reinforcing candidate; odd: balancing candidate. These are classifications of supplied signs, not stability or causal proof. Parallel internal edges and branched/unsigned components remain unclassified.

## Mermaid subset

```text
flowchart LR
A[Request]
B[Review]
C[Delivery]
A --> B
B -->|approved| C
```

Header: flowchart or graph with TD/TB/BT/LR/RL. One statement per line, or semicolon-separated statements. Nodes: ASCII IDs above, optionally plain square-bracket labels. Directed edges: `A --> B` or `A -->|plain label| B`; inline node declarations allowed. Bare references use their ID as label. All edges remain unspecified; text labels never silently establish causation. Source refs retain line numbers. Blank lines and whole-line %% comments are ignored.

Reject subgraphs, style/directives, HTML/XML, quoted labels, other shapes/arrows, edge chains and unsupported statements. Conflicting explicit labels reject. Labels cannot contain brackets, semicolons, pipes, quotes, backticks, < or >. This is not a complete Mermaid parser or renderer. Convert richer diagrams to explicit JSON, retaining uncertainty.

## Scope

Image/text reconstruction is a proposed skill-level interpretation, not implemented OCR. CLI output is structural; the skill generates semantic reports, alternatives and Oracle questions. Oracle/PaperBanana integration is an artifact contract, not a live API connection. The helper performs no network access, external writes, approval or automatic graph revision.

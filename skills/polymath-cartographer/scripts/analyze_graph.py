"""Bounded graph structure analysis. Python 3.11+, standard library only."""
import argparse
from collections import deque
import json
from pathlib import Path
import re
import sys

MAX_BYTES = 1024 * 1024
ID = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,63}\Z")
KINDS = {"sequence", "dependency", "information_flow", "causal", "unspecified"}


class InputError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InputError(message)


def fields(obj, required, optional, location):
    require(isinstance(obj, dict), f"{location}: expected object")
    require(required <= obj.keys(), f"{location}: missing fields")
    require(obj.keys() <= required | optional, f"{location}: unknown fields")


def identifier(value):
    require(isinstance(value, str) and ID.fullmatch(value), "invalid identifier")
    return value


def text(value):
    require(isinstance(value, str) and 0 < len(value) <= 2000, "invalid text field")
    return value


def validate_graph(raw):
    fields(raw, {"schema_version", "nodes", "edges"}, {"entry_nodes", "target_nodes"}, "graph")
    require(raw["schema_version"] == "1.0.0", "unsupported schema_version")
    require(isinstance(raw["nodes"], list) and 1 <= len(raw["nodes"]) <= 200, "nodes: expected 1..200 items")
    require(isinstance(raw["edges"], list) and len(raw["edges"]) <= 1000, "edges: expected <=1000 items")
    nodes, edges, ids, edge_ids = [], [], set(), set()
    for node in raw["nodes"]:
        fields(node, {"id"}, {"label", "source_ref", "cluster", "parent"}, "node")
        key = identifier(node["id"])
        require(key not in ids, "duplicate node id")
        ids.add(key)
        clean = {"id": key}
        for field in ("label", "source_ref", "cluster"):
            if field in node:
                clean[field] = text(node[field])
        if "parent" in node:
            clean["parent"] = identifier(node["parent"])
        nodes.append(clean)
    parents = {n["id"]: n["parent"] for n in nodes if "parent" in n}
    for key in parents:
        seen, current = set(), key
        while current in parents:
            require(current not in seen, "cyclic parent hierarchy")
            seen.add(current)
            current = parents[current]
            require(current in ids, "unknown parent")
    for edge in raw["edges"]:
        fields(edge, {"id", "source", "target"}, {"kind", "sign", "label", "source_ref"}, "edge")
        key = identifier(edge["id"])
        require(key not in edge_ids, "duplicate edge id")
        edge_ids.add(key)
        source, target = identifier(edge["source"]), identifier(edge["target"])
        require(source in ids and target in ids, "dangling edge")
        kind = edge.get("kind", "unspecified")
        require(isinstance(kind, str) and kind in KINDS, "unknown edge kind")
        clean = {"id": key, "source": source, "target": target, "kind": kind}
        if "sign" in edge:
            require(kind == "causal" and edge["sign"] in ("+", "-"), "sign requires causal edge and +/-")
            clean["sign"] = edge["sign"]
        for field in ("label", "source_ref"):
            if field in edge:
                clean[field] = text(edge[field])
        edges.append(clean)
    result = {"schema_version": "1.0.0", "nodes": nodes, "edges": edges}
    for field in ("entry_nodes", "target_nodes"):
        values = raw.get(field, [])
        require(isinstance(values, list) and len(values) <= 200, f"invalid {field}")
        checked = [identifier(v) for v in values]
        require(len(set(checked)) == len(checked) and set(checked) <= ids, f"invalid {field}")
        result[field] = checked
    return result


ATOM = r"([A-Za-z_][A-Za-z0-9_-]{0,63})(?:\[([^\[\];|\"'`<>]+)\])?"
NODE = re.compile(ATOM + r"\Z")
EDGE = re.compile(ATOM + r"\s*-->\s*(?:\|([^|\[\];\"'`<>]+)\|\s*)?" + ATOM + r"\Z")


def parse_mermaid(source):
    nodes, edges, explicit = {}, [], {}
    header = False

    def add(key, label, line):
        if label is not None:
            label = label.strip()
            require(bool(label), f"line {line}: empty label")
            require(key not in explicit or explicit[key] == label, f"line {line}: conflicting node label")
            explicit[key] = label
            nodes[key] = {"id": key, "label": label, "source_ref": f"line:{line}"}
        elif key not in nodes:
            nodes[key] = {"id": key, "label": key, "source_ref": f"line:{line}"}
        require(len(nodes) <= 200, "too many nodes")

    for line_no, line in enumerate(source.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("%%"):
            continue
        for statement in line.split(";"):
            statement = statement.strip()
            if not statement:
                continue
            if not header:
                require(re.fullmatch(r"(?:flowchart|graph)\s+(?:TD|TB|BT|LR|RL)", statement), "expected Mermaid flowchart header")
                header = True
                continue
            match = EDGE.fullmatch(statement)
            if match:
                left, ll, label, right, rl = match.groups()
                add(left, ll, line_no)
                add(right, rl, line_no)
                edge = {"id": f"e{len(edges)+1}", "source": left, "target": right, "kind": "unspecified", "source_ref": f"line:{line_no}"}
                if label is not None:
                    edge["label"] = label.strip()
                edges.append(edge)
                require(len(edges) <= 1000, "too many edges")
            else:
                match = NODE.fullmatch(statement)
                require(match is not None and match.group(1) not in {"end", "subgraph"}, f"line {line_no}: unsupported Mermaid statement")
                add(*match.groups(), line_no)
    require(header, "missing Mermaid header")
    return validate_graph({"schema_version": "1.0.0", "nodes": list(nodes.values()), "edges": edges})


def reachable(start, adj, removed=None):
    if start == removed:
        return set()
    seen, pending = {start}, deque([start])
    while pending:
        for neighbor in sorted(adj[pending.popleft()]):
            if neighbor != removed and neighbor not in seen:
                seen.add(neighbor)
                pending.append(neighbor)
    return seen


def components(adj):
    indices, low, stack, active, result = {}, {}, [], set(), []

    def visit(node):
        indices[node] = low[node] = len(indices)
        stack.append(node)
        active.add(node)
        for neighbor in sorted(adj[node]):
            if neighbor not in indices:
                visit(neighbor)
                low[node] = min(low[node], low[neighbor])
            elif neighbor in active:
                low[node] = min(low[node], indices[neighbor])
        if low[node] == indices[node]:
            group = []
            while True:
                member = stack.pop()
                active.remove(member)
                group.append(member)
                if member == node:
                    break
            result.append(sorted(group))

    for node in sorted(adj):
        if node not in indices:
            visit(node)
    return sorted(result)


def analyze(graph):
    graph = validate_graph(graph)
    ids = sorted(n["id"] for n in graph["nodes"])
    adj, reverse = {n: set() for n in ids}, {n: set() for n in ids}
    for edge in graph["edges"]:
        adj[edge["source"]].add(edge["target"])
        reverse[edge["target"]].add(edge["source"])
    scc = components(adj)
    cyclic = [c for c in scc if len(c) > 1 or c[0] in adj[c[0]]]
    cycles = []
    for group in cyclic:
        members = set(group)
        internal = [e for e in graph["edges"] if e["source"] in members and e["target"] in members]
        simple = all(sum(e["source"] == n for e in internal) == 1 and sum(e["target"] == n for e in internal) == 1 for n in group)
        signed = all(e["kind"] == "causal" and "sign" in e for e in internal)
        polarity = "unclassified"
        if simple and signed:
            polarity = "reinforcing_candidate" if sum(e["sign"] == "-" for e in internal) % 2 == 0 else "balancing_candidate"
        cycles.append({"nodes": group, "edge_ids": [e["id"] for e in internal], "classification": polarity, "basis": "declared signs on simple causal cycle" if polarity != "unclassified" else "not a simple fully signed causal cycle"})
    weak, remaining = [], set(ids)
    undirected = {n: adj[n] | reverse[n] for n in ids}
    while remaining:
        group = reachable(min(remaining), undirected)
        weak.append(sorted(group))
        remaining -= group
    comp_id = {n: i for i, group in enumerate(scc) for n in group}
    incoming = {i: set() for i in range(len(scc))}
    for node in ids:
        for neighbor in adj[node]:
            a, b = comp_id[node], comp_id[neighbor]
            if a != b:
                incoming[b].add(a)
    layers, todo = [], set(incoming)
    while todo:
        layer = sorted(i for i in todo if not (incoming[i] & todo))
        layers.append([scc[i] for i in layer])
        todo -= set(layer)
    cuts, unreachable = [], []
    for start in graph["entry_nodes"]:
        targets = [t for t in graph["target_nodes"] if t != start]
        baseline = reachable(start, adj)
        for target in targets:
            if target not in baseline:
                unreachable.append({"entry": start, "target": target})
        for removed in ids:
            if removed == start:
                continue
            after = reachable(start, adj, removed)
            affected = [t for t in targets if t != removed and t in baseline and t not in after]
            if affected:
                cuts.append({"node": removed, "entry": start, "disconnected_targets": affected, "status": "observed", "scope": "supplied graph; intermediate node removal only"})
    denominator = max(1, len(ids) - 1)
    return {
        "schema_version": "1.0.0", "graph": graph,
        "scope": "structural observations on supplied graph; no real-world causal or safety verification",
        "structural_observations": {
            "strongly_connected_components": scc, "cyclic_components": cycles,
            "weak_components": weak, "orphans": [n for n in ids if not adj[n] and not reverse[n]],
            "sinks": [n for n in ids if reverse[n] and not adj[n]],
            "degree_centrality": {n: {"in": len(reverse[n] - {n}) / denominator, "out": len(adj[n] - {n}) / denominator} for n in ids},
            "dependency_layers": layers,
            "hierarchy": [{"child": n["id"], "parent": n["parent"]} for n in graph["nodes"] if "parent" in n],
            "clusters": {c: sorted(n["id"] for n in graph["nodes"] if n.get("cluster") == c) for c in sorted({n["cluster"] for n in graph["nodes"] if "cluster" in n})},
            "intermediate_node_cuts": cuts, "unreachable_declared_pairs": unreachable,
            "cut_analysis_available": bool(graph["entry_nodes"] and graph["target_nodes"]),
        },
        "limitations": [
            "Absence from the graph is not absence from reality.",
            "Centrality and cuts do not establish operational bottlenecks or real-world single points of failure.",
            "Cycle polarity uses supplied causal labels/signs only; complex cyclic components remain unclassified.",
            "No capacity, duration, delay, stability or evidence authenticity is evaluated.",
            "Alternative topologies, tensions and Oracle questions require skill-level interpretation.",
        ],
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise InputError(f"non-finite JSON constant: {value}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--format", choices=("json", "mermaid"), default="json", help="input format")
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        require(len(data) <= MAX_BYTES, "input exceeds 1 MiB")
        source = data.decode("utf-8-sig")
        raw = parse_mermaid(source) if args.format == "mermaid" else json.loads(source, object_pairs_hook=unique_object, parse_constant=reject_constant)
        print(json.dumps(analyze(raw), ensure_ascii=True, indent=2, allow_nan=False))
        return 0
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(json.dumps({"error": str(exc), "status": "invalid_or_unsupported_input"}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

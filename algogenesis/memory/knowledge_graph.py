"""Knowledge graph helpers — layout and structural statistics."""

from __future__ import annotations

from typing import Any

import networkx as nx

#: Visual grouping for concept kinds. Restrained, cool-leaning palette.
KIND_COLOURS: dict[str, str] = {
    "field": "#6366F1",
    "problem": "#3B82F6",
    "algorithm": "#8B5CF6",
    "technique": "#0EA5E9",
    "structure": "#14B8A6",
    "property": "#F59E0B",
    "theory": "#EC4899",
    "proof-obligation": "#EF4444",
    "concept": "#64748B",
}


def load_graph(payload: dict[str, list[dict[str, Any]]]) -> nx.Graph:
    graph = nx.Graph()
    for node in payload.get("nodes", []):
        graph.add_node(
            node["name"],
            kind=node.get("kind", "concept"),
            note=node.get("note", ""),
            weight=node.get("weight", 1),
        )
    for edge in payload.get("edges", []):
        if edge["source"] in graph and edge["target"] in graph:
            graph.add_edge(
                edge["source"],
                edge["target"],
                relation=edge.get("relation", "related"),
                weight=edge.get("weight", 1),
            )
    return graph


def layout(graph: nx.Graph, seed: int = 11) -> dict[str, tuple[float, float]]:
    """A stable spring layout — same graph, same picture, every render."""
    if graph.number_of_nodes() == 0:
        return {}
    if graph.number_of_nodes() == 1:
        return {next(iter(graph.nodes)): (0.0, 0.0)}
    k = 1.8 / max(1.0, graph.number_of_nodes() ** 0.5)
    return nx.spring_layout(graph, k=k, iterations=90, seed=seed)


def graph_stats(graph: nx.Graph) -> dict[str, Any]:
    if graph.number_of_nodes() == 0:
        return {
            "nodes": 0,
            "edges": 0,
            "density": 0.0,
            "components": 0,
            "hubs": [],
            "avg_degree": 0.0,
        }

    degrees = dict(graph.degree())
    hubs = sorted(degrees.items(), key=lambda item: item[1], reverse=True)[:6]
    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "density": round(nx.density(graph), 4),
        "components": nx.number_connected_components(graph),
        "avg_degree": round(sum(degrees.values()) / len(degrees), 2),
        "hubs": [{"name": name, "degree": degree} for name, degree in hubs],
    }


def bridges_between_domains(graph: nx.Graph) -> list[tuple[str, str]]:
    """Edges whose removal would disconnect the graph — the load-bearing links."""
    if graph.number_of_nodes() < 2:
        return []
    try:
        return list(nx.bridges(graph))[:12]
    except nx.NetworkXError:
        return []

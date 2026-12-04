"""Build and measure a linear chain of nine-node clusters."""

from itertools import pairwise
from math import isqrt

from helpers import NODE, shortest_path_metrics, ADJACENCY

CLUSTER_COUNTS = (10, 50, 111)
HUB = 1
RIM_NODES = tuple(range(2, 10))
CLUSTER_NODES = (HUB, *RIM_NODES)
CLUSTER_EDGES = tuple((HUB, node) for node in RIM_NODES) + tuple(
    pairwise((*RIM_NODES, RIM_NODES[0]))
)


def is_prime(number: int) -> bool:
    return number >= 2 and all(
        number % divisor != 0 for divisor in range(2, isqrt(number) + 1)
    )


def build_topology(cluster_count: int) -> ADJACENCY:
    """Return the undirected graph with clusters numbered from one."""
    if cluster_count < 1:
        raise ValueError("At least one cluster is required")

    clusters = range(1, cluster_count + 1)
    graph: ADJACENCY = {
        (cluster, node): [] for cluster in clusters for node in CLUSTER_NODES
    }

    def add_edge(first: NODE, second: NODE) -> None:
        graph[first].append(second)
        graph[second].append(first)

    for cluster in clusters:
        for first, second in CLUSTER_EDGES:
            add_edge((cluster, first), (cluster, second))

    for cluster in range(1, cluster_count):
        next_cluster = cluster + 1
        add_edge((cluster, 5), (next_cluster, 2))
        if is_prime(cluster):
            add_edge((cluster, HUB), (next_cluster, HUB))

    return graph


def main() -> None:
    print(
        f"{'Clusters':>8} {'Nodes':>6} {'Edges':>6} {'Irregular edges':>15}"
        f" {'Mean degree':>11} {'Max degree':>10} {'Diameter':>8}"
        f" {'Mean distance':>13}"
    )
    for cluster_count in CLUSTER_COUNTS:
        graph = build_topology(cluster_count)
        node_count = len(graph)
        degrees = [len(neighbors) for neighbors in graph.values()]
        edge_count = sum(degrees) // 2
        internal_edges = cluster_count * len(CLUSTER_EDGES)
        regular_edges = cluster_count - 1
        irregular_edges = edge_count - internal_edges - regular_edges
        mean_degree = 2 * edge_count / node_count
        diameter, mean_distance = shortest_path_metrics(graph)

        print(
            f"{cluster_count:8d} {node_count:6d} {edge_count:6d} {irregular_edges:15d}"
            f" {mean_degree:11.3f} {max(degrees):10d} {diameter:8d}"
            f" {mean_distance:13.2f}"
        )


if __name__ == "__main__":
    main()

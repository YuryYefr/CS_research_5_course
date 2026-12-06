"""Measure a tree of clusters based on the variant 11 diagram."""

from math import isqrt
from helpers import shortest_path_metrics, NODE, ADJACENCY

CLUSTER_COUNTS = (10, 50, 125)
# Number nodes by column, from left to right and from top to bottom.
CLUSTER_NODES = range(1, 9)
CLUSTER_EDGES = (
    (1, 4),
    (1, 5),
    (2, 3),
    (2, 5),
    (3, 4),
    (4, 7),
    (4, 8),
    (5, 6),
    (5, 8),
    (6, 7),
)


def is_prime(number: int) -> bool:
    return number >= 2 and all(
        number % divisor != 0 for divisor in range(2, isqrt(number) + 1)
    )


def build_topology(cluster_count: int) -> tuple[ADJACENCY, int]:
    """Return the undirected topology and its number of irregular links."""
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

    irregular_links = 0
    for child_node in range(2, cluster_count + 1):
        # Each child_node links once to a lower-numbered cluster, forming a tree.
        if child_node >= 5 and is_prime(child_node):
            add_edge((child_node // 4, 5), (child_node, 8))
            irregular_links += 1
        else:
            add_edge((child_node // 2, 4), (child_node, 1))

    return graph, irregular_links


def main() -> None:
    print(
        f"{'Кластери':>8} {'Вузли':>6} {'Ребра':>6} {'Регулярні':>10}"
        f" {'Нерегулярні':>11} {'Сер. степінь':>13} {'Макс. степінь':>13}"
        f" {'Діаметр':>8} {'Сер. відстань':>13}"
    )
    for cluster_count in CLUSTER_COUNTS:
        graph, irregular_links = build_topology(cluster_count)
        node_count = len(graph)
        degrees = [len(neighbors) for neighbors in graph.values()]
        edge_count = sum(degrees) // 2
        regular_links = cluster_count - 1 - irregular_links
        mean_degree = 2 * edge_count / node_count
        diameter, mean_distance = shortest_path_metrics(graph)

        print(
            f"{cluster_count:8d} {node_count:6d} {edge_count:6d} {regular_links:10d}"
            f" {irregular_links:11d} {mean_degree:13.3f} {max(degrees):13d}"
            f" {diameter:8d} {mean_distance:13.3f}"
        )


if __name__ == "__main__":
    main()

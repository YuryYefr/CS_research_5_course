"""Виміряти характеристики двовимірної решітки з кластерів № 21."""

from argparse import ArgumentParser
from collections import deque
from math import isqrt


GRID_SIZES = ((3, 3), (7, 7), (10, 11))
MAX_NODES = 1000

# Вузли пронумеровано за стовпцями зліва направо та згори вниз.
#     2       6
# 1   3   5   7   9
#     4       8
CLUSTER_NODES = range(1, 10)
CLUSTER_EDGES = (
    (1, 2), (1, 3), (1, 4), (1, 9),
    (2, 3), (2, 5), (3, 4), (3, 5), (4, 5),
    (5, 6), (5, 7), (5, 8), (6, 7), (6, 9),
    (7, 8), (7, 9), (8, 9),
)
LEFT_PORT, RIGHT_PORT = 1, 9
TOP_PORT, BOTTOM_PORT = 2, 4
CENTER = 5

Node = tuple[int, int, int]  # Рядок, стовпець, номер вузла в кластері.
Adjacency = dict[Node, list[Node]]


def is_prime(number: int) -> bool:
    return number >= 2 and all(
        number % divisor != 0 for divisor in range(2, isqrt(number) + 1)
    )


def build_topology(rows: int, columns: int, *, shortcuts: bool = True) -> Adjacency:
    """Побудувати неорієнтований граф решітки з відкритими межами."""
    if rows < 1 or columns < 1:
        raise ValueError("Кількість рядків і стовпців має бути додатною")

    graph: Adjacency = {
        (row, column, node): []
        for row in range(1, rows + 1)
        for column in range(1, columns + 1)
        for node in CLUSTER_NODES
    }

    def add_edge(first: Node, second: Node) -> None:
        graph[first].append(second)
        graph[second].append(first)

    for row in range(1, rows + 1):
        for column in range(1, columns + 1):
            for first, second in CLUSTER_EDGES:
                add_edge((row, column, first), (row, column, second))

            if column < columns:
                add_edge((row, column, RIGHT_PORT), (row, column + 1, LEFT_PORT))
            if row < rows:
                add_edge((row, column, BOTTOM_PORT), (row + 1, column, TOP_PORT))

    if shortcuts:
        # У блоці 3×3 із простим r + c з'єднуємо центри кутових кластерів.
        # r і c задають верхній лівий кут блоку, парність r визначає діагональ.
        for row in range(1, rows - 1):
            for column in range(1, columns - 1):
                if is_prime(row + column):
                    upper, lower = column, column + 2
                    if row % 2 == 0:
                        upper, lower = lower, upper
                    add_edge((row, upper, CENTER), (row + 2, lower, CENTER))

    return graph


def shortest_path_metrics(graph: Adjacency) -> tuple[int, float]:
    """Повернути діаметр і середню відстань між різними вузлами в ребрах."""
    diameter = 0
    distance_sum = 0

    for source in graph:
        distances = {source: 0}
        queue = deque([source])
        while queue:
            node = queue.popleft()
            for neighbor in graph[node]:
                if neighbor not in distances:
                    distances[neighbor] = distances[node] + 1
                    queue.append(neighbor)

        diameter = max(diameter, max(distances.values()))
        distance_sum += sum(distances.values())

    # Пошук у ширину з кожного вузла враховує кожну пару у двох напрямках.
    node_count = len(graph)
    return diameter, distance_sum / (node_count * (node_count - 1))


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--size",
        nargs=2,
        type=int,
        action="append",
        metavar=("РЯДКИ", "СТОВПЦІ"),
        help="розмір решітки, параметр можна повторити",
    )
    sizes = parser.parse_args().size or GRID_SIZES
    for rows, columns in sizes:
        if rows < 1 or columns < 1:
            parser.error("кількість рядків і стовпців має бути додатною")
        if rows * columns * len(CLUSTER_NODES) > MAX_NODES:
            parser.error(f"решітка {rows}×{columns} перевищує ліміт у {MAX_NODES} вузлів")

    print(
        f"{'Решітка':>7} {'Кластери':>8} {'Вузли':>6} {'Ребра':>6}"
        f" {'Регулярні':>10} {'Нерегулярні':>11} {'Сер. степінь':>12}"
        f" {'Макс. степінь':>13} {'Діаметр':>8} {'Сер. відстань':>13}"
    )
    for rows, columns in sizes:
        cluster_count = rows * columns
        internal_edges = cluster_count * len(CLUSTER_EDGES)
        regular_edges = rows * (columns - 1) + (rows - 1) * columns
        for shortcuts in (False, True):
            graph = build_topology(rows, columns, shortcuts=shortcuts)
            node_count = len(graph)
            degrees = [len(neighbors) for neighbors in graph.values()]
            edge_count = sum(degrees) // 2
            irregular_edges = edge_count - internal_edges - regular_edges
            mean_degree = 2 * edge_count / node_count
            diameter, mean_distance = shortest_path_metrics(graph)

            print(
                f"{f'{rows}×{columns}':>7} {cluster_count:8d} {node_count:6d}"
                f" {edge_count:6d} {regular_edges:10d} {irregular_edges:11d}"
                f" {mean_degree:12.3f} {max(degrees):13d} {diameter:8d}"
                f" {mean_distance:13.3f}"
            )


if __name__ == "__main__":
    main()

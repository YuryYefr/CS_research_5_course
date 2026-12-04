"""Порівняти топології лабораторних робіт 1–3 та побудувати графіки."""

import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import pairwise
from math import floor
from pathlib import Path
from statistics import mean
from typing import NamedTuple

from matplotlib.figure import Figure

LAB_DIR = Path(__file__).resolve().parent
FIGURES_DIR = LAB_DIR / "figures"
LINEAR, TREE, LATTICE = "Лінійка", "Дерево", "Решітка"
STYLES = {
    LINEAR: ("#a64a15", "s"),
    TREE: ("#245ba0", "^"),
    LATTICE: ("#167760", "o"),
}


class Metric(NamedTuple):
    field: str
    title: str
    axis_label: str
    column: str


METRICS = (
    Metric("diameter", "Діаметр", "Діаметр D, ребер", "D"),
    Metric("mean_distance", "Середній діаметр", "Середній діаметр D̄, ребер", "D̄"),
    Metric("degree", "Ступінь системи", "Максимальний ступінь S", "S"),
    Metric("cost", "Вартість системи", "Вартість C, зв’язків", "C"),
    Metric("traffic", "Топологічний трафік", "Топологічний трафік T", "T"),
)
ADDITIONAL_METRICS = (
    Metric("mean_degree", "Середній ступінь", "Середній ступінь", "Сер. ступінь"),
    Metric(
        "regular_links",
        "Регулярні міжкластерні зв’язки",
        "Кількість зв’язків",
        "Регулярні",
    ),
    Metric(
        "irregular_links",
        "Нерегулярні міжкластерні зв’язки",
        "Кількість зв’язків",
        "Нерегулярні",
    ),
)
ALL_METRICS = (*METRICS, *ADDITIONAL_METRICS)


@dataclass(frozen=True)
class Measurement:
    clusters: int
    nodes: int
    diameter: int
    mean_distance: float
    degree: int
    cost: int
    traffic: float
    mean_degree: float
    regular_links: int
    irregular_links: int
    grid: str = ""


def measure[Node](
        graph: Mapping[Node, list[Node]],
        distances: tuple[int, float],
        clusters: int,
        cluster_edges: int,
        regular_links: int,
        grid: str = "",
) -> Measurement:
    diameter, mean_distance = distances
    degrees = [len(neighbors) for neighbors in graph.values()]
    degree = max(degrees)
    cost = sum(degrees) // 2
    return Measurement(
        clusters=clusters,
        nodes=len(graph),
        diameter=diameter,
        mean_distance=mean_distance,
        degree=degree,
        cost=cost,
        traffic=2 * mean_distance / degree,
        mean_degree=mean(degrees),
        regular_links=regular_links,
        irregular_links=cost - clusters * cluster_edges - regular_links,
        grid=grid,
    )


def load_measurements() -> tuple[dict[str, list[Measurement]], list[Measurement]]:
    from lab_1 import linear_topology as linear
    from lab_2 import tree_topology as tree
    from lab_3 import lattice_topology as lattice

    series: dict[str, list[Measurement]] = {name: [] for name in STYLES}
    for clusters in linear.CLUSTER_COUNTS:
        graph = linear.build_topology(clusters)
        series[LINEAR].append(
            measure(
                graph,
                linear.shortest_path_metrics(graph),
                clusters,
                len(linear.CLUSTER_EDGES),
                clusters - 1,
            )
        )

    for clusters in tree.CLUSTER_COUNTS:
        graph, irregular = tree.build_topology(clusters)
        series[TREE].append(
            measure(
                graph,
                tree.shortest_path_metrics(graph),
                clusters,
                len(tree.CLUSTER_EDGES),
                clusters - 1 - irregular,
            )
        )

    lattice_control = []
    for rows, columns in lattice.GRID_SIZES:
        regular = rows * (columns - 1) + (rows - 1) * columns
        for shortcuts, measurements in (
                (False, lattice_control),
                (True, series[LATTICE]),
        ):
            graph = lattice.build_topology(rows, columns, shortcuts=shortcuts)
            measurements.append(
                measure(
                    graph,
                    lattice.shortest_path_metrics(graph),
                    rows * columns,
                    len(lattice.CLUSTER_EDGES),
                    regular,
                    f"{rows}×{columns}",
                )
            )

    for measurements in (*series.values(), lattice_control):
        measurements.sort(key=lambda sample: sample.nodes)
    return series, lattice_control


def interpolate(samples: list[Measurement], field: str, nodes: float) -> float:
    for left, right in pairwise(samples):
        if left.nodes <= nodes <= right.nodes:
            fraction = (nodes - left.nodes) / (right.nodes - left.nodes)
            low = getattr(left, field)
            high = getattr(right, field)
            return low + fraction * (high - low)
    raise ValueError(f"{nodes:g} вузлів поза виміряним діапазоном")


def find_crossing(
        first: list[Measurement], second: list[Measurement], field: str
) -> float:
    """Знайти перетин ламаних у спільному діапазоні вимірювань."""
    start = max(first[0].nodes, second[0].nodes)
    end = min(first[-1].nodes, second[-1].nodes)
    knots = sorted(
        {sample.nodes for sample in (*first, *second) if start <= sample.nodes <= end}
    )
    differences = [
        interpolate(first, field, x) - interpolate(second, field, x) for x in knots
    ]
    crossings: set[float] = {
        x for x, difference in zip(knots, differences) if difference == 0
    }
    for (x0, y0), (x1, y1) in pairwise(zip(knots, differences)):
        if y0 * y1 < 0:
            crossings.add(x0 - y0 * (x1 - x0) / (y1 - y0))
    if len(crossings) != 1:
        raise ValueError(
            f"Очікувався один перетин для {field}, знайдено {len(crossings)}"
        )
    return crossings.pop()


def zone_means(samples: list[Measurement], lower: int, upper: int) -> dict[str, float]:
    if not samples:
        raise ValueError(
            f"У зоні {lower}–{upper} бракує експерименту для однієї з топологій"
        )
    return {
        field: mean(getattr(sample, field) for sample in samples)
        for field, *_ in ALL_METRICS
    }


def normalize(averages: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    adjusted = {name: values.copy() for name, values in averages.items()}
    for values in adjusted.values():
        if values["traffic"] < 1:
            values["traffic"] = 2 - values["traffic"]

    minima = {
        field: min(values[field] for values in adjusted.values())
        for field, *_ in METRICS
    }
    return {
        name: {field: values[field] / minimum for field, minimum in minima.items()}
        for name, values in adjusted.items()
    }


def plot_metrics(
        series: dict[str, list[Measurement]], boundaries: dict[str, float]
) -> None:
    for field, title, axis_label, _ in ALL_METRICS:
        figure = Figure(figsize=(7.2, 4), layout="constrained")
        axis = figure.subplots()
        for name, samples in series.items():
            color, marker = STYLES[name]
            axis.plot(
                [sample.nodes for sample in samples],
                [getattr(sample, field) for sample in samples],
                label=name,
                color=color,
                marker=marker,
                linewidth=2,
            )
        for boundary in boundaries.values():
            axis.axvline(boundary, color="#737c8a", linestyle="--", linewidth=1)
        if field in boundaries:
            x = boundaries[field]
            y = interpolate(series[TREE], field, x)
            axis.scatter(x, y, zorder=4, facecolor="white", edgecolor="#303849", s=27)
        axis.set(title=title, xlabel="Кількість вузлів N", ylabel=axis_label)
        axis.grid(axis="y", alpha=0.25)
        axis.set_axisbelow(True)
        axis.legend(frameon=False)
        figure.savefig(FIGURES_DIR / f"{field}.png", dpi=160)


def plot_scores(zones: list[str], scores: dict[str, list[float]]) -> None:
    figure = Figure(figsize=(8.2, 4.4), layout="constrained")
    axis = figure.subplots()
    positions = range(len(zones))
    width = 0.24
    for index, (name, values) in enumerate(scores.items()):
        bars = axis.bar(
            [x + (index - 1) * width for x in positions],
            values,
            width=width,
            color=STYLES[name][0],
            label=name,
        )
        axis.bar_label(bars, labels=[decimal(value) for value in values], padding=3)
    axis.axhline(
        len(METRICS), color="#444c60", linewidth=1, linestyle="--", label="Мінімум 5"
    )
    axis.set_xticks(list(positions), zones)
    axis.set(
        title="Інтегральні оцінки топологій",
        xlabel="Зона за кількістю вузлів",
        ylabel="Сума нормалізованих оцінок",
        ylim=(0, 1.18 * max(map(max, scores.values()))),
    )
    axis.grid(axis="y", alpha=0.25)
    axis.set_axisbelow(True)
    axis.legend(frameon=False, ncols=2, loc="upper left")
    figure.savefig(FIGURES_DIR / "integral_scores.png", dpi=160)


def decimal(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> None:
    headers = list(headers)
    for row in (headers, ["---"] * len(headers), *rows):
        print("| " + " | ".join(str(item) for item in row) + " |")
    print()


def measurement_row(sample: Measurement) -> list[object]:
    values = [getattr(sample, field) for field, *_ in ALL_METRICS]
    return [
        sample.clusters,
        sample.nodes,
        *(decimal(v) if isinstance(v, float) else v for v in values),
    ]


def print_measurements(
        series: dict[str, list[Measurement]], control: list[Measurement]
) -> None:
    headers = ["Кластери", "N", *(metric.column for metric in ALL_METRICS)]
    for name, samples in series.items():
        print(f"### {name}\n")
        if name == LATTICE:
            rows = [
                [sample.grid, label, *measurement_row(sample)]
                for baseline, modified in zip(control, samples, strict=True)
                for label, sample in (("Ні", baseline), ("Так", modified))
            ]
            table(["Розмір", "Нерегулярні зв’язки", *headers], rows)
        else:
            table(headers, (measurement_row(sample) for sample in samples))


def main() -> None:
    series, control = load_measurements()
    boundaries = {
        "traffic": find_crossing(series[LINEAR], series[TREE], "traffic"),
        "diameter": find_crossing(series[TREE], series[LATTICE], "diameter"),
    }
    first, second = (floor(x) for x in boundaries.values())
    start = min(samples[0].nodes for samples in series.values())
    end = max(samples[-1].nodes for samples in series.values())
    limits = [(start, first), (first + 1, second), (second + 1, end)]
    zones = [f"{lower}–{upper}" for lower, upper in limits]
    scores: dict[str, list[float]] = {name: [] for name in series}

    print_measurements(series, control)
    print(
        f"Перетини кривих T та D за N ≈ {decimal(boundaries['traffic'], 2)} "
        f"та {decimal(boundaries['diameter'], 2)} відповідно.\n"
    )
    for zone, (lower, upper) in zip(zones, limits, strict=True):
        print(f"### Зона {zone} вузлів\n")
        selected = {
            name: [sample for sample in samples if lower <= sample.nodes <= upper]
            for name, samples in series.items()
        }
        averages = {
            name: zone_means(samples, lower, upper)
            for name, samples in selected.items()
        }
        print("Середні значення\n")
        table(
            ["Топологія", "N у зоні", *(metric.column for metric in ALL_METRICS)],
            (
                [
                    name,
                    ", ".join(str(sample.nodes) for sample in selected[name]),
                    *(decimal(values[metric.field]) for metric in ALL_METRICS),
                ]
                for name, values in averages.items()
            ),
        )
        normalized = normalize(averages)
        print("Нормалізовані значення\n")
        table(
            ["Топологія", *(metric.column for metric in METRICS)],
            (
                [name, *(decimal(value) for value in values.values())]
                for name, values in normalized.items()
            ),
        )
        for name, values in normalized.items():
            scores[name].append(sum(values.values()))

    print("### Інтегральні оцінки\n")
    table(
        ["Топологія", *zones],
        (
            [name, *(decimal(value) for value in values)]
            for name, values in scores.items()
        ),
    )
    FIGURES_DIR.mkdir(exist_ok=True)
    plot_metrics(series, boundaries)
    plot_scores(zones, scores)


if __name__ == "__main__":
    sys.path.insert(0, str(LAB_DIR.parent))
    main()

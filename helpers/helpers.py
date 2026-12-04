from collections import deque

NODE = tuple[int, int]  # (cluster number, node number within the cluster)
ADJACENCY = dict[NODE, list[NODE]]

def shortest_path_metrics(graph: ADJACENCY) -> tuple[int, float]:
    """Return the diameter and mean shortest-path length of the topology."""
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

    # BFS from every source counts each pair in both directions.
    node_count = len(graph)
    return diameter, distance_sum / (node_count * (node_count - 1))
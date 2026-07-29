import heapq

from fly_in.graph import Graph


def shortest_path_cost(graph: Graph) -> tuple[int, list[str]] | None:
    start = graph.start.name
    end = graph.end.name
    cost: dict[str, int] = {start: 0}
    previous: dict[str, str] = {}
    visited: set[str] = set()
    heap: list[tuple[int, str]] = [(0, start)]

    while heap:
        current_cost, name = heapq.heappop(heap)
        if name in visited:
            continue
        visited.add(name)
        if name == end:
            return current_cost, build_path(previous, start, end)
        neighbours = graph.neighbours(name)
        for neighbour, _ in neighbours:
            if graph.zones[neighbour].is_blocked:
                continue
            new_cost = current_cost + graph.zones[neighbour].entry_cost
        if new_cost < cost.get(neighbour, float('inf')):
            cost[neighbour] = new_cost
            previous[neighbour] = name
            heapq.heappush(heap, (new_cost, neighbour))
    return None


def build_path(previous: dict[str, str], start: str, end: str) -> list[str]:
    path: list[str] = []
    current = end
    while current != start:
        path.append(current)
        current = previous[current]
    path.append(current)
    return path[::-1]

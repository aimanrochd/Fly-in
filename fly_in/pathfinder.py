import heapq

from fly_in.graph import Graph
from fly_in.zone import ZoneType


def shortest_path_cost(graph: Graph) -> tuple[int, list[str]] | None:
    start = graph.start.name
    end = graph.end.name
    cost: dict[str, int] = {start: 0}
    priorities: dict[str, int] = {start: 0}
    previous: dict[str, str] = {}
    visited: set[str] = set()
    heap: list[tuple[int, int, str]] = [(0, 0, start)]

    while heap:
        current_cost, neg_priority, name = heapq.heappop(heap)
        if name in visited:
            continue
        visited.add(name)
        if name == end:
            return current_cost, build_path(previous, start, end)
        neighbours = graph.neighbours(name)
        for neighbour, _ in neighbours:
            if graph.zones[neighbour].is_blocked:
                continue
            zone = graph.zones[neighbour]
            new_cost = current_cost + graph.zones[neighbour].entry_cost
            new_priority = -neg_priority + (
                    1 if zone.zone_type == ZoneType.PRIORITY else 0)
        if (new_cost, -new_priority) < (cost.get(neighbour, float('inf')),
                                        -priorities.get(neighbour, 0)):
            cost[neighbour] = new_cost
            priorities[neighbour] = new_priority
            previous[neighbour] = name
            heapq.heappush(heap, (new_cost, -new_priority, neighbour))
    return None


def build_path(previous: dict[str, str], start: str, end: str) -> list[str]:
    path: list[str] = []
    current = end
    while current != start:
        path.append(current)
        current = previous[current]
    path.append(current)
    return path[::-1]

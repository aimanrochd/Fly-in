import heapq
from fly_in.graph import Graph
from fly_in.zone import ZoneType


class PathFinder:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def shortest_path(
        self, excluded: set[str] | None = None
    ) -> tuple[int, list[str]] | None:
        excluded = excluded or set()
        start = self.graph.start.name
        end = self.graph.end.name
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
                return current_cost, self._build_path(previous, start, end)
            neighbours = self.graph.neighbours(name)
            for neighbour, _ in neighbours:
                if self.graph.zones[neighbour].is_blocked \
                        or neighbour in excluded:
                    continue
                zone = self.graph.zones[neighbour]
                new_cost = current_cost + \
                    self.graph.zones[neighbour].entry_cost
                new_priority = -neg_priority + (
                    1 if zone.zone_type == ZoneType.PRIORITY else 0)
                current = (cost.get(neighbour, float('inf')),
                           -priorities.get(neighbour, 0))
                if (new_cost, -new_priority) < current:
                    cost[neighbour] = new_cost
                    priorities[neighbour] = new_priority
                    previous[neighbour] = name
                    heapq.heappush(heap, (new_cost, -new_priority, neighbour))
        return None

    def _build_path(self, previous: dict[str, str],
                    start: str, end: str) -> list[str]:
        path: list[str] = []
        current = end
        while current != start:
            path.append(current)
            current = previous[current]
        path.append(current)
        return path[::-1]

    def disjoint_paths(self) -> list[tuple[int, list[str]]]:
        result: list[tuple[int, list[str]]] = []
        excluded: set[str] = set()
        while True:
            result_pair = self.shortest_path(excluded)
            if result_pair is None:
                break
            cost, path = result_pair
            result.append((cost, path))
            excluded.update(path[1:-1])
            if not path[1:-1]:
                break
        return result

"""PathFinder: shortest and fleet-capacity-aware paths through a Graph."""

import heapq
from fly_in.graph import Graph
from fly_in.zone import ZoneType


class PathFinder:
    """Finds paths through the zone network.

    Answers two questions: the cheapest path for a single drone, and a
    set of paths usable in parallel by a whole fleet. The second exists
    because zones and connections hold a limited number of drones, so a
    fleet queuing along one path finishes far later than that path's
    length suggests.

    Attributes:
        graph: The zone network to search.
    """
    def __init__(self, graph: Graph) -> None:
        """Create a path finder over the given graph.

        Args:
            graph: The zone network to search.
        """
        self.graph = graph

    def shortest_path(
        self,
        zones_remaining: dict[str, float] | None = None,
        links_remaining: dict[tuple[str, str], int] | None = None,
    ) -> tuple[int, list[str]] | None:
        """Find the cheapest path from the start hub to the end hub.

        Args:
            zones_remaining: Remaining capacity per zone name. A zone at
                0 is treated as unusable. Omit for an unconstrained
                search.
            links_remaining: Remaining capacity per connection key. A
                connection at 0 is treated as unusable. Omit for an
                unconstrained search.

        Returns:
            The total cost and the path, or None if unreachable.
        """
        start = self.graph.start().name
        end = self.graph.end().name
        cost: dict[str, int] = {start: 0}
        previous: dict[str, str] = {}
        visited: set[str] = set()
        priority_key: dict[str, int] = {start: 0}
        heap: list[tuple[int, int, str]] = [(0, 0, start)]

        while heap:
            current_cost, current_priority, name = heapq.heappop(heap)
            if name in visited:
                continue
            visited.add(name)
            if name == end:
                return current_cost, self._build_path(previous, start, end)
            for neighbour, connection in self.graph.neighbours(name):
                zone = self.graph.zones[neighbour]
                if zone.is_blocked():
                    continue
                if zones_remaining is not None \
                        and zones_remaining.get(neighbour, 0) <= 0:
                    continue
                if links_remaining is not None \
                        and links_remaining.get(connection.key(), 0) <= 0:
                    continue
                new_cost = current_cost + zone.entry_cost()
                new_key = current_priority - (
                    1 if zone.zone_type == ZoneType.PRIORITY else 0)
                current = (cost.get(neighbour, float('inf')),
                           priority_key.get(neighbour, 0))
                if (new_cost, new_key) < current:
                    cost[neighbour] = new_cost
                    priority_key[neighbour] = new_key
                    previous[neighbour] = name
                    heapq.heappush(heap, (new_cost, new_key, neighbour))
        return None

    def _build_path(self, previous: dict[str, str],
                    start: str, end: str) -> list[str]:
        """Rebuild a path by walking the predecessor map backwards.

        Args:
            previous: Map from each visited zone to the zone it was
                reached from.
            start: Name of the start hub.
            end: Name of the end hub.

        Returns:
            The zone names from start to end, in travel order.
        """
        path: list[str] = []
        current = end
        while current != start:
            path.append(current)
            current = previous[current]
        path.append(current)
        return path[::-1]

    def find_paths(
        self, max_paths: int
    ) -> list[tuple[int, list[str]]]:
        """Enumerate paths from start to end, respecting capacity.

        Repeatedly takes the cheapest remaining path, then consumes
        one unit of capacity from every zone and connection it used.
        A zone or connection only stops being usable once its capacity
        is exhausted, so two paths are free to share a zone (e.g. a
        junction with max_drones=2) as long as it has room for both —
        this surfaces overlapping paths, not just fully disjoint ones.

        Args:
            max_paths: Stop once this many paths are found (e.g. the
                drone count — there's no use for more paths than
                drones).

        Returns:
            Pairs of (cost, path), cheapest first.
        """
        zones_remaining: dict[str, float] = {
            name: zone.capacity() for name, zone in self.graph.zones.items()
        }
        links_remaining: dict[tuple[str, str], int] = {
            connection.key(): connection.max_link_capacity
            for connection in self.graph.connections
        }

        paths: list[tuple[int, list[str]]] = []
        while len(paths) < max_paths:
            found = self.shortest_path(zones_remaining, links_remaining)
            if found is None:
                break
            cost, path = found
            paths.append((cost, path))
            for name in path[1:-1]:
                zones_remaining[name] -= 1
            for i in range(len(path) - 1):
                zone_a = path[i]
                zone_b = path[i + 1]
                key = self.graph.connection_between(zone_a, zone_b).key()
                links_remaining[key] -= 1
        return paths

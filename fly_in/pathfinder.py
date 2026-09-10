"""PathFinder: shortest routes and capacity-aware multi-route extraction."""

import heapq
from fly_in.graph import Graph
from fly_in.zone import ZoneType


class PathFinder:
    """Finds routes through the zone network.

    Answers two questions: the cheapest route for a single drone, and a
    set of routes usable in parallel by a whole fleet. The second exists
    because zones and connections hold a limited number of drones, so a
    fleet queuing along one path finishes far later than that path's
    length suggests.
    """
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def shortest_path(
        self,
        zone_capacity: dict[str, float] | None = None,
        link_capacity: dict[tuple[str, str], int] | None = None,
    ) -> tuple[int, list[str]] | None:
        """Find the cheapest route from the start hub to the end hub.

        Args:
            zone_capacity: Remaining capacity per zone name. A zone at
                0 is treated as unusable. Omit for an unconstrained
                search.
            link_capacity: Remaining capacity per connection key. A
                connection at 0 is treated as unusable. Omit for an
                unconstrained search.

        Returns:
            The total cost and the route, or None if unreachable.
        """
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
            for neighbour, connection in self.graph.neighbours(name):
                zone = self.graph.zones[neighbour]
                if zone.is_blocked:
                    continue
                if zone_capacity is not None \
                        and zone_capacity.get(neighbour, 0) <= 0:
                    continue
                if link_capacity is not None \
                        and link_capacity.get(connection.key, 0) <= 0:
                    continue
                new_cost = current_cost + zone.entry_cost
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
        """Rebuild a route by walking the predecessor map backwards."""
        path: list[str] = []
        current = end
        while current != start:
            path.append(current)
            current = previous[current]
        path.append(current)
        return path[::-1]

    def find_routes(
        self, max_routes: int | None = None
    ) -> list[tuple[int, list[str]]]:
        """Enumerate routes from start to end, respecting capacity.

        Repeatedly takes the cheapest remaining route, then consumes
        one unit of capacity from every zone and connection it used.
        A zone or connection only stops being usable once its capacity
        is exhausted, so two routes are free to share a zone (e.g. a
        junction with max_drones=2) as long as it has room for both —
        this surfaces overlapping routes, not just fully disjoint ones.

        Args:
            max_routes: Stop once this many routes are found (e.g. the
                drone count — there's no use for more routes than
                drones). Omit to search until capacity runs out.

        Returns:
            Pairs of (cost, route), cheapest first.
        """
        zone_capacity: dict[str, float] = {
            name: zone.capacity for name, zone in self.graph.zones.items()
        }
        link_capacity: dict[tuple[str, str], int] = {
            connection.key: connection.max_link_capacity
            for connection in self.graph.connections
        }

        routes: list[tuple[int, list[str]]] = []
        while max_routes is None or len(routes) < max_routes:
            found = self.shortest_path(zone_capacity, link_capacity)
            if found is None:
                break
            cost, path = found
            routes.append((cost, path))
            for name in path[1:-1]:
                zone_capacity[name] -= 1
            for zone_a, zone_b in zip(path, path[1:]):
                key = self.graph.connection_between(zone_a, zone_b).key
                link_capacity[key] -= 1
        return routes

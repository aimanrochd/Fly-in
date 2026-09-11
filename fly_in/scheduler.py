from fly_in.connection import Connection
from fly_in.drone import Drone
from fly_in.graph import Graph


class Scheduler:
    """Decides how many drones travel on each route."""

    def __init__(self, routes: list[tuple[int, list[str]]],
                 nb_drones: int, graph: Graph) -> None:
        self.routes = routes
        self.nb_drones = nb_drones
        self.graph = graph
        self.spacings = [self._spacing(path) for _, path in routes]

    def _spacing(self, path: list[str]) -> int:
        """Turns between consecutive drones on this route.

        Limited by the most expensive zone on the path.
        """
        return max(self.graph.zones[name].entry_cost() for name in path[1:])

    def distribute(self) -> list[int]:
        """Assign each drone to the route where it delays least."""
        counts = [0] * len(self.routes)
        for _ in range(self.nb_drones):
            best = 0
            for i in range(len(counts)):
                if (self.routes[i][0] + counts[i] * self.spacings[i]
                        < self.routes[best][0]
                        + counts[best] * self.spacings[best]):
                    best = i
            counts[best] += 1
        return counts

    def assignments(self) -> list[int]:
        """Route index for each drone, in drone order."""
        counts = self.distribute()
        result: list[int] = []
        for i in range(len(counts)):
            for _ in range(counts[i]):
                result.append(i)
        return result


class Simulation:
    """Runs the turn-by-turn movement of the fleet."""

    def __init__(self, nb_drones: int,
                 routes: list[tuple[int, list[str]]],
                 graph: Graph) -> None:
        self.nb_drones = nb_drones
        self.paths = [p for _, p in routes]
        self.graph = graph

        self.active_drones: list[Drone] = []
        self.finished_drones: list[Drone] = []

        self.drones_in_zone: dict[str, int] = {}
        self.drones_on_link: dict[tuple[str, str], int] = {}
        self._drone_link: dict[int, tuple[str, str]] = {}

        assignments = Scheduler(routes, nb_drones, graph).assignments()
        self.waiting = [(i + 1, r) for i, r in enumerate(assignments)]

    def _can_enter_zone(self, zone_name: str) -> bool:
        """True if the zone has room for another drone."""
        zone_node = self.graph.zones[zone_name]
        current = self.drones_in_zone.get(zone_name, 0)
        return current < zone_node.capacity()

    def _link_has_room(self, connection: Connection) -> bool:
        """True if the connection has room for another drone."""
        current = self.drones_on_link.get(connection.key(), 0)
        return current < connection.max_link_capacity

    def _reserve_link(self, connection: Connection, drone_id: int) -> None:
        """Occupy one unit of the connection's capacity."""
        key = connection.key()
        self.drones_on_link[key] = self.drones_on_link.get(key, 0) + 1
        self._drone_link[drone_id] = key

    def _release_link(self, drone_id: int) -> None:
        """Free the connection a drone was holding."""
        key = self._drone_link.pop(drone_id)
        self.drones_on_link[key] = self.drones_on_link.get(key, 0) - 1

    def play_turn(self) -> list[str]:
        """Advance every drone by one turn and return this turn's moves."""
        return self._move_active_drones() + self._start_waiting_drones()

    def _move_active_drones(self) -> list[str]:
        """Move every drone already in flight, furthest along first."""
        self.active_drones.sort(key=lambda d: d.path_index, reverse=True)
        moves: list[str] = []

        for drone in self.active_drones[:]:
            if not drone.on_link():
                next_name = drone.path[drone.path_index + 1]
                if not self._can_enter_zone(next_name):
                    continue
                conn = self.graph.connection_between(
                    drone.location, next_name)
                if not self._link_has_room(conn):
                    continue
                self.drones_in_zone[drone.location] = \
                    self.drones_in_zone.get(drone.location, 0) - 1
                self.drones_in_zone[next_name] = \
                    self.drones_in_zone.get(next_name, 0) + 1
                self._reserve_link(conn, drone.drone_id)
                drone.start_moving(
                    self.graph.zones[next_name].entry_cost(),
                    f"{conn.zone_a}-{conn.zone_b}",
                )

            landed = drone.start_crossing()
            if landed:
                self._release_link(drone.drone_id)
                moves.append(f"{drone.drone_name()}-{drone.location}")
                if drone.is_finished():
                    self.active_drones.remove(drone)
                    self.finished_drones.append(drone)
            else:
                moves.append(
                    f"{drone.drone_name()}-{drone.transit_link}")

        return moves

    def _start_waiting_drones(self) -> list[str]:
        """Try to launch new drones, at most one per route per turn."""
        moves: list[str] = []
        remaining: list[tuple[int, int]] = []

        for drone_id, route_index in self.waiting:
            path = self.paths[route_index]
            first_zone = path[1]
            conn = self.graph.connection_between(path[0], first_zone)

            if (not self._can_enter_zone(first_zone)
                    or not self._link_has_room(conn)):
                remaining.append((drone_id, route_index))
                continue

            drone = Drone(drone_id, path)
            self._reserve_link(conn, drone_id)
            self.drones_in_zone[first_zone] = \
                self.drones_in_zone.get(first_zone, 0) + 1
            drone.start_moving(
                self.graph.zones[first_zone].entry_cost(),
                f"{conn.zone_a}-{conn.zone_b}",
            )

            landed = drone.start_crossing()
            if landed:
                self._release_link(drone_id)
                moves.append(f"{drone.drone_name()}-{drone.location}")
                if drone.is_finished():
                    self.finished_drones.append(drone)
                else:
                    self.active_drones.append(drone)
            else:
                moves.append(f"{drone.drone_name()}-{drone.transit_link}")
                self.active_drones.append(drone)

        self.waiting = remaining
        return moves

    def is_complete(self) -> bool:
        """True once every drone has reached the end hub."""
        return len(self.finished_drones) == self.nb_drones

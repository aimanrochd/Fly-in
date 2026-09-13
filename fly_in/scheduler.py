"""Scheduler and Simulation: assign drones to paths and run the fleet."""

from fly_in.connection import Connection
from fly_in.drone import Drone
from fly_in.graph import Graph


class Scheduler:
    """Decides how many drones travel on each path.

    Attributes:
        paths: Candidate (cost, path) pairs, cheapest first.
        nb_drones: Total number of drones to distribute across paths.
        graph: The zone network, used to look up entry costs.
        spacings: Turns between consecutive drones on each path, in
            the same order as paths.
    """

    def __init__(self, paths: list[tuple[int, list[str]]],
                 nb_drones: int, graph: Graph) -> None:
        """Precompute per-path spacing for a fleet of drones.

        Args:
            paths: Candidate (cost, path) pairs, cheapest first.
            nb_drones: Total number of drones to distribute.
            graph: The zone network, used to look up entry costs.
        """
        self.paths = paths
        self.nb_drones = nb_drones
        self.graph = graph
        self.spacings = [self._spacing(path) for _, path in paths]

    def _spacing(self, path: list[str]) -> int:
        """Turns between consecutive drones on this path.

        Limited by the most expensive zone on the path.

        Args:
            path: The zone names making up this path.

        Returns:
            The minimum safe number of turns between two drones
            launched on this path.
        """
        return max(self.graph.zones[name].entry_cost() for name in path[1:])

    def distribute(self) -> list[int]:
        """Assign each drone to the path where it delays least.

        Returns:
            Drone count per path, in path order.
        """
        drones_per_path = [0] * len(self.paths)
        for _ in range(self.nb_drones):
            best = 0
            for path_choice in range(len(drones_per_path)):
                if (self.paths[path_choice][0] +
                    drones_per_path[path_choice] * self.spacings[path_choice]
                        < self.paths[best][0]
                        + drones_per_path[best] * self.spacings[best]):
                    best = path_choice
            drones_per_path[best] += 1
        return drones_per_path

    def assignments(self) -> list[int]:
        """Path choice for each drone, in drone order.

        Returns:
            The path index assigned to each drone, ordered by drone.
        """
        drones_per_path = self.distribute()
        path_choices: list[int] = []
        for path_choice in range(len(drones_per_path)):
            for _ in range(drones_per_path[path_choice]):
                path_choices.append(path_choice)
        return path_choices


class Simulation:
    """Runs the turn-by-turn movement of the fleet.

    Attributes:
        nb_drones: Total number of drones in the fleet.
        paths: Each candidate path, in path-choice order.
        graph: The zone network the fleet moves through.
        active_drones: Drones currently in flight, not yet at the end.
        finished_drones: Drones that have reached the end hub.
        drones_in_zone: Current drone count per zone name.
        drones_on_link: Current drone count per connection key.
    """

    def __init__(self, nb_drones: int,
                 paths: list[tuple[int, list[str]]],
                 graph: Graph) -> None:
        """Set up the fleet, scheduled onto paths, ready to run turns.

        Args:
            nb_drones: Total number of drones in the fleet.
            paths: Candidate (cost, path) pairs, cheapest first.
            graph: The zone network the fleet moves through.
        """
        self.nb_drones = nb_drones
        self.paths = [p for _, p in paths]
        self.graph = graph

        self.active_drones: list[Drone] = []
        self.finished_drones: list[Drone] = []

        self.drones_in_zone: dict[str, int] = {}
        self.drones_on_link: dict[tuple[str, str], int] = {}
        self._drone_link: dict[int, tuple[str, str]] = {}

        assignments = Scheduler(paths, nb_drones, graph).assignments()
        self.waiting = [(i + 1, p) for i, p in enumerate(assignments)]

    def _can_enter_zone(self, zone_name: str) -> bool:
        """True if the zone has room for another drone.

        Args:
            zone_name: Name of the zone to check.

        Returns:
            True if the zone's current occupancy is below its
            capacity.
        """
        zone_node = self.graph.zones[zone_name]
        current = self.drones_in_zone.get(zone_name, 0)
        return current < zone_node.capacity()

    def _link_has_room(self, connection: Connection) -> bool:
        """True if the connection has room for another drone.

        Args:
            connection: The connection to check.

        Returns:
            True if the connection's current occupancy is below its
            max_link_capacity.
        """
        current = self.drones_on_link.get(connection.key(), 0)
        return current < connection.max_link_capacity

    def _reserve_link(self, connection: Connection, drone_id: int) -> None:
        """Occupy one unit of the connection's capacity.

        Args:
            connection: The connection being entered.
            drone_id: The drone reserving the capacity, so it can be
                released later.
        """
        key = connection.key()
        self.drones_on_link[key] = self.drones_on_link.get(key, 0) + 1
        self._drone_link[drone_id] = key

    def _release_link(self, drone_id: int) -> None:
        """Free the connection a drone was holding.

        Args:
            drone_id: The drone releasing its reserved connection.
        """
        key = self._drone_link.pop(drone_id)
        self.drones_on_link[key] = self.drones_on_link.get(key, 0) - 1

    def play_turn(self) -> list[str]:
        """Advance every drone by one turn and return this turn's moves.

        Returns:
            Move tokens for every drone that moved this turn.
        """
        return self._move_active_drones() + self._start_waiting_drones()

    def _move_active_drones(self) -> list[str]:
        """Move every drone already in flight, furthest along first.

        Returns:
            Move tokens for every active drone that moved this turn.
        """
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
        """Try to launch new drones, at most one per path per turn.

        Returns:
            Move tokens for every drone launched this turn.
        """
        moves: list[str] = []
        remaining: list[tuple[int, int]] = []

        for drone_id, path_choice in self.waiting:
            path = self.paths[path_choice]
            first_zone = path[1]
            conn = self.graph.connection_between(path[0], first_zone)

            if (not self._can_enter_zone(first_zone)
                    or not self._link_has_room(conn)):
                remaining.append((drone_id, path_choice))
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
        """True once every drone has reached the end hub.

        Returns:
            True if every drone has finished its path.
        """
        return len(self.finished_drones) == self.nb_drones

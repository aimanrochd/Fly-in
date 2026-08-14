from fly_in.drone import Drone
from fly_in.graph import Graph


class Scheduler:
    def __init__(self, routes: list[tuple[int, list[str]]],
                 nb_drones: int, graph: Graph) -> None:
        self.routes = routes
        self.nb_drones = nb_drones
        self.graph = graph
        self.spacings = [self._spacing(path) for _, path in self.routes]

    def _spacing(self, path: list[str]) -> int:
        """Turns between consecutive drones on this route.

        A drone reserves its destination for the whole transit, so the
        route's throughput is limited by its most expensive zone.
        """
        worst = 1
        for name in path[1:]:
            cost = self.graph.zones[name].entry_cost
            if cost > worst:
                worst = cost
        return worst

    def distribute(self) -> list[int]:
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

    def total_turns(self) -> int:
        counts = self.distribute()
        maximum = 0
        for i in range(len(counts)):
            if counts[i] == 0:
                continue
            value = (self.routes[i][0]
                     + (counts[i] - 1) * self.spacings[i])
            if value > maximum:
                maximum = value
        return maximum

    def assignments(self) -> list[int]:
        counts = self.distribute()
        result: list[int] = []
        for i in range(len(counts)):
            for _ in range(counts[i]):
                result.append(i)
        return result

class Simulation:
    def __init__(self, nb_drones: int,
             routes: list[tuple[int, list[str]]],
             graph: Graph) -> None:

        self.nb_drones = nb_drones
        self.routes = routes
        self.paths = [p for _, p in routes]
        self.graph = graph

        self.active_drones: list[Drone] = []
        self.finished_drones: list[Drone] = []


        self.occupied_counts: dict[str, int] = {}

        scheduler = Scheduler(self.routes, nb_drones, self.graph)

        assignments = scheduler.assignments()
        self.pending = [(i + 1, r) for i, r in enumerate(assignments)]

    def _can_enter_zone(self, zone_name: str) -> bool:
        zone_node = self.graph.zones[zone_name]
        current_occupants = self.occupied_counts.get(zone_name, 0)
        return current_occupants < zone_node.capacity

    def play_turn(self) -> list[str]:

        turn_moves = []
        link_usage: dict[tuple[str, str], int] = {}

        self.active_drones.sort(key=lambda d: d.path_index, reverse=True)

        for drone in self.active_drones[:]:
            if not drone.in_transit:
                next_name = drone.path[drone.path_index + 1]
                if not self._can_enter_zone(next_name):
                    continue
                conn = self.graph.connection_between(drone.location, next_name)
                if link_usage.get(conn.key, 0) >= conn.max_link_capacity:
                    continue
                self.occupied_counts[drone.location] = \
                    self.occupied_counts.get(drone.location, 0) - 1
                self.occupied_counts[next_name] = \
                    self.occupied_counts.get(next_name, 0) + 1
                link_usage[conn.key] = link_usage.get(conn.key, 0) + 1
                link = f"{conn.zone_a}-{conn.zone_b}"
                drone.depart(self.graph.zones[next_name].entry_cost, link)

            landed = drone.tick()
            if landed:
                turn_moves.append(f"{drone.drone_name()}-{drone.location}")
                if drone.is_finished():
                    self.active_drones.remove(drone)
                    self.finished_drones.append(drone)
            else:
                turn_moves.append(f"{drone.drone_name()}-{drone.transit_link}")
            
        
        blocked_routes: set[int] = set()
        remaining: list[tuple[int, int]] = []
        for drone_id, route_index in self.pending:
            if route_index in blocked_routes:
                remaining.append((drone_id, route_index))
                continue
            path_to_use = self.paths[route_index]
            first_zone = path_to_use[1]
            conn = self.graph.connection_between(path_to_use[0], first_zone)
            if (not self._can_enter_zone(first_zone)
                    or link_usage.get(conn.key, 0)
                    >= conn.max_link_capacity):
                blocked_routes.add(route_index)
                remaining.append((drone_id, route_index))
                continue
            new_drone = Drone(drone_id, path_to_use)
            link_usage[conn.key] = link_usage.get(conn.key, 0) + 1
            self.occupied_counts[first_zone] = \
                self.occupied_counts.get(first_zone, 0) + 1
            link = f"{conn.zone_a}-{conn.zone_b}"
            new_drone.depart(self.graph.zones[first_zone].entry_cost, link)
            landed = new_drone.tick()
            self.active_drones.append(new_drone)
            if landed:
                turn_moves.append(
                    f"{new_drone.drone_name()}-{new_drone.location}")
            else:
                turn_moves.append(
                    f"{new_drone.drone_name()}-{new_drone.transit_link}")
            blocked_routes.add(route_index)
        self.pending = remaining
        
        return turn_moves
    
    def is_complete(self) -> bool:
        return len(self.finished_drones) == self.nb_drones

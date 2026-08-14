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

        self.drones_to_spawn = nb_drones
        self.next_drone_id = 1

        self.occupied_counts: dict[str, int] = {}

        scheduler = Scheduler(self.routes, nb_drones, self.graph)

        self.assignments = scheduler.assignments()

    def _can_enter_zone(self, zone_name: str) -> bool:
        zone_node = self.graph.zones[zone_name]
        current_occupants = self.occupied_counts.get(zone_name, 0)
        return current_occupants < zone_node.capacity

    def play_turn(self) -> list[str]:
        turn_moves = []

        self.active_drones.sort(key=lambda d: d.path_index, reverse=True)

        for drone in self.active_drones[:]:
            if not drone.in_transit:
                next_name = drone.path[drone.path_index + 1]
                if not self._can_enter_zone(next_name):
                    continue
                self.occupied_counts[drone.location] = \
                    self.occupied_counts.get(drone.location, 0) - 1
                self.occupied_counts[next_name] = \
                    self.occupied_counts.get(next_name, 0) + 1
                conn = self.graph.connection_between(drone.location, next_name)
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
            
        drones_launched_this_turn = 0
        
        for _ in range(self.drones_to_spawn):
            assigned_path_index = self.assignments[self.next_drone_id - 1]
            path_to_use = self.paths[assigned_path_index]
            
            first_zone_after_hub = path_to_use[1]
            
            if self._can_enter_zone(first_zone_after_hub):
                new_drone = Drone(self.next_drone_id, path_to_use)
                self.occupied_counts[first_zone_after_hub] = \
                    self.occupied_counts.get(first_zone_after_hub, 0) + 1
                conn = self.graph.connection_between(
                    new_drone.location, first_zone_after_hub)
                link = f"{conn.zone_a}-{conn.zone_b}"
                new_drone.depart(
                    self.graph.zones[first_zone_after_hub].entry_cost, link)
                landed = new_drone.tick()
                self.active_drones.append(new_drone)
                if landed:
                    turn_moves.append(
                        f"{new_drone.drone_name()}-{new_drone.location}")
                else:
                    turn_moves.append(
                        f"{new_drone.drone_name()}-{new_drone.transit_link}")
                self.drones_to_spawn -= 1
                self.next_drone_id += 1
            else:
                break
        
        return turn_moves
    
    def is_complete(self) -> bool:
        return len(self.finished_drones) == self.nb_drones

from fly_in.drone import Drone



class Scheduler:
    def __init__(self, routes: list[tuple[int, list[str]]],
                    nb_drones: int) -> None:
        self.routes = routes
        self.nb_drones = nb_drones

    def distribute(self) -> list[int]:
        counts = [0] * len(self.routes)
        for _ in range(self.nb_drones):          # ← outer: one per drone
            best = 0
            for i in range(len(counts)):         # ← inner: find cheapest route
                if (self.routes[i][0] + counts[i]
                        < self.routes[best][0] + counts[best]):
                    best = i
            counts[best] += 1                    # ← after inner loop
        return counts

    def total_turns(self) -> int:
        counts = self.distribute()
        maximum = 0
        for i in range(len(counts)):
            if counts[i] == 0:
                continue
            if self.routes[i][0] + counts[i] - 1 > maximum:
                maximum = self.routes[i][0] + counts[i] - 1
        return maximum

    def assignments(self) -> list[int]:
        counts = self.distribute()
        result: list[int] = []
        for i in range(len(counts)):
            for _ in range(counts[i]):
                result.append(i)
        return result

class Simulation:
    # We add graph to the parameters so we can check max_drones
    def __init__(self, nb_drones: int, paths: list[list[str]], graph) -> None:
        self.nb_drones = nb_drones
        self.paths = paths
        self.graph = graph
        
        self.active_drones: list[Drone] = []
        self.finished_drones: list[Drone] = []
        
        self.drones_to_spawn = nb_drones
        self.next_drone_id = 1
        
        # Traffic tracker
        self.occupied_counts: dict[str, int] = {}
        
        # --- SCHEDULER INTEGRATION ---
        # Convert paths into the format Scheduler expects: (length, path)
        # Length is len(path) - 1 because we don't count the start_hub
        routes_data = [(len(p) - 1, p) for p in paths]
        scheduler = Scheduler(routes_data, nb_drones)
        
        # This gives us a list like [0, 0, 1, 0] meaning:
        # Drone 1 takes path 0, Drone 2 takes path 0, Drone 3 takes path 1...
        self.assignments = scheduler.assignments()

    def _can_enter_zone(self, zone_name: str) -> bool:
        """Checks if a zone has room for another drone."""
        zone_node = self.graph.zones[zone_name]
        
        if zone_node.is_end:
            return True
            
        current_occupants = self.occupied_counts.get(zone_name, 0)
        return current_occupants < zone_node.max_drones

    def play_turn(self) -> list[str]:
        turn_moves = []

        # 1. MOVE ACTIVE DRONES (Front-to-back to prevent crashing)
        self.active_drones.sort(key=lambda d: d.path_index, reverse=True)

        for drone in self.active_drones[:]:
            current_zone = drone.location
            next_zone = drone.path[drone.path_index + 1]

            if self._can_enter_zone(next_zone):
                if current_zone in self.occupied_counts:
                    self.occupied_counts[current_zone] -= 1
                
                drone.move()
                
                self.occupied_counts[drone.location] = self.occupied_counts.get(drone.location, 0) + 1
                turn_moves.append(f"{drone.drone_name()}-{drone.location}")

                if drone.is_finished():
                    self.active_drones.remove(drone)
                    self.finished_drones.append(drone)
            
        # 2. SPAWN NEW DRONES
        # We try to launch as many drones as possible this turn, IF their path is clear
        drones_launched_this_turn = 0
        
        for _ in range(self.drones_to_spawn):
            # Look up which path this specific drone is supposed to take
            assigned_path_index = self.assignments[self.next_drone_id - 1]
            path_to_use = self.paths[assigned_path_index]
            
            first_zone_after_hub = path_to_use[1]
            
            if self._can_enter_zone(first_zone_after_hub):
                new_drone = Drone(self.next_drone_id, path_to_use)
                new_drone.move()
                
                self.occupied_counts[new_drone.location] = self.occupied_counts.get(new_drone.location, 0) + 1
                self.active_drones.append(new_drone)
                turn_moves.append(f"{new_drone.drone_name()}-{new_drone.location}")
                
                self.drones_to_spawn -= 1
                self.next_drone_id += 1
                drones_launched_this_turn += 1
            else:
                # If the drone at the front of the line can't spawn because of traffic, 
                # we stop spawning for this turn to maintain the correct order.
                break
        
        return turn_moves
    
    def is_complete(self) -> bool:
        return len(self.finished_drones) == self.nb_drones

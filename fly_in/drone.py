"""Drone: an agent travelling from the start hub to the end hub."""


class Drone:
    def __init__(self, drone_id: int, path: list[str]) -> None:
        self.drone_id = drone_id
        self.path = path
        self.path_index = 0
        self.location = path[0]
        self.arriving_in = 0
        self.transit_link: str | None = None

    def drone_name(self) -> str:
        return f"D{self.drone_id}"

    @property
    def in_transit(self) -> bool:
        return self.arriving_in > 0

    def depart(self, turns: int, link_name: str) -> None:
        """Begin moving toward the next zone on the path."""
        self.arriving_in = turns
        self.transit_link = link_name

    def tick(self) -> bool:
        """Advance one turn of travel. True if the drone landed."""
        self.arriving_in -= 1
        if self.arriving_in > 0:
            return False
        self.path_index += 1
        self.location = self.path[self.path_index]
        self.transit_link = None
        return True

    def is_finished(self) -> bool:
        return self.path_index == len(self.path) - 1

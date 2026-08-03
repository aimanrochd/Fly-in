"""Drone: an agent travelling from the start hub to the end hub."""


class Drone:


    def __init__(self, drone_id: int, path: list[str]) -> None:
        self.drone_id = drone_id
        self.path = path
        self.path_index = 0
        self.location = path[0]
    
    def drone_name(self) -> str:
        return f"D{self.drone_id}"
    
    def move(self) -> None:
        if self.path_index < len(self.path) - 1:
            self.path_index += 1
            self.location = self.path[self.path_index]

    def is_finished(self) -> bool:
        return self.path_index == len(self.path) - 1    
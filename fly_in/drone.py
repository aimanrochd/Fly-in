"""Drone: an agent travelling from the start hub to the end hub."""


class Drone:
    """A single drone in the fleet."""

    def __init__(self, drone_id: int, location: str) -> None:
        self.drone_id = drone_id
        self.location = location

    @property
    def label(self) -> str:
        """The output token for this drone, e.g. ''D1''."""
        return f"D{self.drone_id}"

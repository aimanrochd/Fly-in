"""Drone: an agent travelling from the start hub to the end hub."""


class Drone:
    """A single drone travelling along an assigned route.

    Movement is split into two events because entering a restricted
    zone takes two turns: start_moving() starts the crossing and
    start_crossing() counts it down, so a drone can sit on a
    connection between zones.

    Attributes:
        drone_id: Unique identifier, used to build the output label.
        path: The assigned route, fixed once the drone is created.
        path_index: How far along the path the drone has landed.
        location: The zone the drone is currently in.
        arriving_in: Turns left before landing; 0 means not moving.
        transit_link: Name of the connection being crossed, or None.
    """
    def __init__(self, drone_id: int, path: list[str]) -> None:
        """Create a drone positioned at the start of its assigned path.

        Args:
            drone_id: Unique identifier, used to build the output label.
            path: The zone names the drone will travel, start to end.
        """
        self.drone_id = drone_id
        self.path = path
        self.path_index = 0
        self.location = path[0]
        self.arriving_in = 0
        self.transit_link: str | None = None

    def drone_name(self) -> str:
        """Return the output label for this drone, e.g. 'D1'.

        Returns:
            The drone's label, its id prefixed with 'D'.
        """
        return f"D{self.drone_id}"

    def on_link(self) -> bool:
        """Whether the drone is currently on a connection between zones.

        Returns:
            True if the drone is mid-crossing, False if it is idle in
            a zone.
        """
        return self.arriving_in > 0

    def start_moving(self, turns: int, link_name: str) -> None:
        """Begin crossing toward the next zone on the path.

        Args:
            turns: Entry cost of the destination zone — 1 for normal
                and priority zones, 2 for restricted ones.
            link_name: Name of the connection being crossed, shown in
                the output while the drone is still in transit.
        """
        self.arriving_in = turns
        self.transit_link = link_name

    def start_crossing(self) -> bool:
        """Advance one turn of the current crossing.

        A one-turn crossing lands immediately. A two-turn crossing
        leaves the drone on the connection for one turn first.

        Returns:
            True if the drone landed in its destination zone this turn,
            False if it is still crossing.
        """
        self.arriving_in -= 1
        if self.arriving_in > 0:
            return False
        self.path_index += 1
        self.location = self.path[self.path_index]
        self.transit_link = None
        return True

    def is_finished(self) -> bool:
        """True once the drone has landed on the last zone of its path.

        Returns:
            True if the drone's current position is the last zone of
            its path.
        """
        return self.path_index == len(self.path) - 1

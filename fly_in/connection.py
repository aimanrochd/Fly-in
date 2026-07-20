"""Connection: a bidirectional edge between two zones."""


class Connection:
    """A link drones can traverse between two zones."""

    def __init__(self, zone_a: str, zone_b: str,
                 max_link_capacity: int = 1) -> None:
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

    def connects(self, name: str) -> bool:
        """Return True if this connection touches the given zone name."""
        return name in (self.zone_a, self.zone_b)

    def other_end(self, name: str) -> str:
        """Given one endpoint, return the zone name at the other end."""
        if name == self.zone_a:
            return self.zone_b
        if name == self.zone_b:
            return self.zone_a
        raise ValueError(f"{name!r} is not an endpoint of this connection")

    @property
    def key(self) -> frozenset[str]:
        """Order-independent identity, so a-b and b-a compare equal."""
        return frozenset((self.zone_a, self.zone_b))

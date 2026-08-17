"""Connection: a bidirectional link between two zones."""


class Connection:
    """A bidirectional link that drones can traverse between two zones.

    Endpoints are stored as zone names rather than Zone objects, so a
    Connection can be built and validated before the graph is complete.
    Graph.add_connection is what checks the names against real zones.

    Attributes:
        zone_a: Name of the first endpoint.
        zone_b: Name of the second endpoint.
        max_link_capacity: Drones that may traverse this link in one turn.
    """
    def __init__(self, zone_a: str, zone_b: str,
                 max_link_capacity: int) -> None:
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

    def other_end(self, name: str) -> str:
        """Return the zone at the far side of this connection.

        Connections are undirected in the map file, so a drone standing
        on one endpoint uses this to find where the link leads.

        Args:
            name: Name of the endpoint the drone is currently on.

        Returns:
            The name of the zone at the other end.

        Raises:
            ValueError: If name is not an endpoint of this connection.
                That means a caller is confused about the graph, so it
                fails loudly rather than returning something wrong.
        """
        if name == self.zone_a:
            return self.zone_b
        if name == self.zone_b:
            return self.zone_a
        raise ValueError(
            f"{name!r} is not an endpoint of connection "
            f"{self.zone_a}-{self.zone_b}"
        )

    @property
    def key(self) -> tuple[str, str]:
        """Order-independent identity for duplicate detection.

        The subject treats 'a-b' and 'b-a' as the same connection, but
        ('a', 'b') != ('b', 'a') in Python. Sorting normalises both
        orderings to one canonical form, and the tuple is hashable, so
        Graph can detect duplicates with an O(1) set lookup.

        Returns:
            The two endpoint names in alphabetical order.
        """
        names = sorted((self.zone_a, self.zone_b))
        return names[0], names[1]

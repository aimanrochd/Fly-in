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
        """Create a connection between two named zones.

        Args:
            zone_a: Name of the first endpoint.
            zone_b: Name of the second endpoint.
            max_link_capacity: Drones that may traverse this link in
                one turn.
        """
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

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

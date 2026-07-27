

class Connection:
    def __init__(self, zone_a: str, zone_b: str,
                 max_link_capacity: int) -> None:
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

    def other_end(self, name: str) -> str:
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
        names = sorted((self.zone_a, self.zone_b))
        return names[0], names[1]

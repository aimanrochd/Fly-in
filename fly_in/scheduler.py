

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

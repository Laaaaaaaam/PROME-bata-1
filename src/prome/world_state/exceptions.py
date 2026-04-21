class WorldStateError(Exception):
    pass


class StateNotFoundError(WorldStateError):
    def __init__(self, state_id: str):
        self.state_id = state_id
        super().__init__(f"State not found: {state_id}")


class EdgeNotFoundError(WorldStateError):
    def __init__(self, edge_id: str):
        self.edge_id = edge_id
        super().__init__(f"Edge not found: {edge_id}")


class InvalidStateIDError(WorldStateError):
    def __init__(self, state_id: str, reason: str = ""):
        self.state_id = state_id
        self.reason = reason
        msg = f"Invalid state_id: {state_id}"
        if reason:
            msg += f" - {reason}"
        super().__init__(msg)


class DatabaseError(WorldStateError):
    pass


class ConcurrentWriteError(DatabaseError):
    pass

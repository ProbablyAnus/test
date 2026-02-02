from dataclasses import dataclass

from db import Database
from handlers.state import MessageState


@dataclass
class Runtime:
    db: Database
    state: MessageState


runtime: Runtime | None = None


def init_runtime(db: Database, state: MessageState) -> Runtime:
    global runtime
    runtime = Runtime(db=db, state=state)
    return runtime


def ensure_runtime() -> Runtime:
    global runtime
    if runtime is None:
        db = Database()
        db.init()
        state = MessageState()
        runtime = Runtime(db=db, state=state)
    return runtime

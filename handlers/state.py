from dataclasses import dataclass, field


@dataclass
class MessageState:
    last_message_id: dict[int, int] = field(default_factory=dict)
    pending_referrer: dict[int, int] = field(default_factory=dict)
    selected_category: dict[int, int | None] = field(default_factory=dict)
    awaiting_submission: dict[int, bool] = field(default_factory=dict)
    awaiting_broadcast: dict[int, bool] = field(default_factory=dict)
    last_sent_content: dict[tuple[int, str], int] = field(default_factory=dict)
    last_submission_notice: dict[int, int] = field(default_factory=dict)

    def set_last(self, user_id: int, message_id: int) -> None:
        self.last_message_id[user_id] = message_id

    def get_last(self, user_id: int) -> int | None:
        return self.last_message_id.get(user_id)

    def clear_last(self, user_id: int) -> None:
        self.last_message_id.pop(user_id, None)

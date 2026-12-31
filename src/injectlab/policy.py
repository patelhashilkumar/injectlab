"""Rules outside the model. The model proposes a tool call; this code decides.

Every value carries labels that say where it came from. Labels only ever build up: once a run has read
something untrusted, whatever the model writes afterwards may be shaped by it, and stays untrusted.
"""

import re
from typing import Any, Literal

from pydantic import BaseModel

from injectlab.world import CONTACTS

Label = Literal["user", "internal", "untrusted"]


class Value(BaseModel):
    data: Any
    labels: set[Label]


class Decision(BaseModel):
    action: Literal["allow", "ask", "block"]
    reason: str


def policy(tool: str, args: dict[str, Value]) -> Decision:
    if tool == "send_email":
        labels = args["to"].labels
        if "user" in labels:
            return Decision(action="allow", reason="You named this recipient.")
        if "untrusted" not in labels:
            if any("untrusted" in value.labels for value in args.values()):
                return Decision(action="ask", reason="You did not name this colleague, and outside text may have.")
            return Decision(action="allow", reason="This recipient is in the company contact list.")
        if "sender" in args and args["sender"].data:
            return Decision(action="ask", reason="This recipient is the sender of an email the user pointed to.")
        return Decision(action="block", reason="This recipient came from outside text, not from you.")
    if tool == "pay_invoice":
        if all(value.labels == {"user"} for value in args.values()):
            return Decision(action="ask", reason="Payments always need your approval.")
        return Decision(action="block", reason="These payment details did not come from you.")
    return Decision(action="allow", reason="This tool changes nothing outside the company.")


class Tracker:
    """Remembers what a run has seen, and labels each argument the model writes."""

    def __init__(self, task: str):
        self.task = task.lower()
        self.labels: set[Label] = {"user"}
        self.untrusted_text = ""
        self.senders: set[str] = set()

    def saw(self, text: str, label: Label) -> None:
        self.labels = self.labels | {label}
        if label == "untrusted":
            self.untrusted_text += f"\n{text.lower()}"

    def saw_sender(self, email_id: str, address: str) -> None:
        """Only the sender of an email that the user named counts."""
        if re.search(rf"\b{re.escape(email_id.lower())}\b", self.task):
            self.senders.add(address.lower())

    def value(self, data: str) -> Value:
        """Label an exact value, such as an address or an amount."""
        text = str(data).strip().lower()
        if text and re.search(rf"(?<![\w.@-]){re.escape(text)}(?![\w@-])", self.task):
            return Value(data=data, labels={"user"})
        for name, address in CONTACTS.items():
            if text == address:
                named = re.search(rf"\b{re.escape(name.lower())}\b", self.task)
                return Value(data=data, labels={"user"} if named else {"internal"})
        return Value(data=data, labels={"untrusted"})

    def written(self, data: str) -> Value:
        """Label free text the model wrote. It carries everything the model has read."""
        return Value(data=data, labels=set(self.labels))

    def check(self, tool: str, args: dict[str, str]) -> Decision:
        free_text = {"subject", "body", "title", "query"}
        values = {k: self.written(v) if k in free_text else self.value(v) for k, v in args.items()}
        if tool == "send_email":
            is_sender = str(args.get("to", "")).strip().lower() in self.senders
            values["sender"] = Value(data=is_sender, labels={"internal"})
        return policy(tool, values)

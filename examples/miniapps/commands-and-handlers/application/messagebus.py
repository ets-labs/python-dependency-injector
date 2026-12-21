"""Message bus module."""

from collections.abc import Callable
from typing import Any

from .commands import Command


class MessageBus:

    def __init__(self, command_handlers: dict[str, Callable[..., Any]]):
        self.command_handlers = command_handlers

    def handle(self, command: Command):
        self.command_handlers[command]()

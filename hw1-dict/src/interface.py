"""Общий интерфейс словаря: ключи - bytes, значения - int."""
from abc import ABC, abstractmethod


class Dictionary(ABC):
    @abstractmethod
    def insert(self, key: bytes, value: int) -> bool:
        """True - ключ новый (NEW), False - значение перезаписано (UPDATED)."""

    @abstractmethod
    def find(self, key: bytes):
        """Значение или None."""

    @abstractmethod
    def erase(self, key: bytes) -> bool:
        """True - ключ был и удалён, False - ключа не было."""

    @abstractmethod
    def items(self) -> list:
        """Пары (ключ, значение) по возрастанию ключа (побайтово)."""

    @abstractmethod
    def size(self) -> int:
        ...

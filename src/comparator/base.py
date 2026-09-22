from dataclasses import dataclass
from abc import ABC, abstractmethod
from typing import Any

from .schema import ComparatorType


@dataclass
class ComparatorResult:
    output: dict[str, Any]


class BaseComparator(ABC):

    def __init__(self, process_list: list[dict[str, Any]], comparator_type: ComparatorType) -> None:
        super().__init__()
        self.comparator_type: ComparatorType = comparator_type or ComparatorType.UNKNOWN

    @abstractmethod
    def compare(self) -> ComparatorResult:

        raise NotImplementedError
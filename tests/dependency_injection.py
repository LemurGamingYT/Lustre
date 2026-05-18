from pathlib import Path
from json import loads
from typing import Any
from abc import ABC


class Loader(ABC):
    def load(self) -> Any: ...

class StaticLoader(Loader):
    def load(self):
        return {
            'name': 'John',
            'age': 30,
            'hobby': None,
            'interest': 'programming'
        }

class JSONLoader(Loader):
    def __init__(self, path: Path):
        self.path = path

    def load(self) -> Any:
        return loads(self.path.read_text())

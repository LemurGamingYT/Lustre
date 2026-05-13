from json import dumps, loads
from pathlib import Path
from typing import Any
from sys import argv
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

class Transformer(ABC):
    def transform(self, data: Any) -> Any: ...

class CleanInvalidTransformer(Transformer):
    def transform(self, data: Any) -> Any:
        return {
            k: v
            for k, v in data.items()
            if v is not None
        }

class Exporter(ABC):
    def export(self, data: Any) -> None: ...

class JSONExporter(Exporter):
    def __init__(self, path: Path):
        self.path = path

    def export(self, data: Any) -> None:
        self.path.write_text(dumps(data, indent=4))

class Pipeline:
    def __init__(self, loader: Loader, transformer: Transformer, exporter: Exporter):
        self.loader = loader
        self.transformer = transformer
        self.exporter = exporter

    def run(self):
        data = self.loader.load()
        data = self.transformer.transform(data)
        self.exporter.export(data)


def main():
    loader = StaticLoader()
    transformer = CleanInvalidTransformer()

    path = Path(__file__).parent / f'{argv[0]}.json'
    exporter = JSONExporter(path)
    pipeline = Pipeline(loader, transformer, exporter)
    try:
        pipeline.run()
    except ValueError:
        pass


if __name__ == '__main__':
    main()

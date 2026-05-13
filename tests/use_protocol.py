import abc


class Exporter(abc.ABC):
    def export(self) -> None: ...

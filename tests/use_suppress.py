from pathlib import Path


def use_suppress() -> None:
    try:
        Path('test.txt').unlink()
    except FileNotFoundError:
        pass

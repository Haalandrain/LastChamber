"""Original synthesized effects played asynchronously on Windows."""

from pathlib import Path

try:
    import winsound
except ImportError:
    winsound = None


class Audio:
    def __init__(self, assets: Path):
        self.assets = assets

    def play(self, cue: str, enabled: bool) -> None:
        if not enabled or winsound is None:
            return
        path = self.assets / "audio" / f"{cue}.wav"
        if not path.is_file():
            return
        try:
            flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
            winsound.PlaySound(str(path), flags)
        except RuntimeError:
            pass

    @staticmethod
    def stop() -> None:
        if winsound is not None:
            try:
                winsound.PlaySound(None, 0)
            except RuntimeError:
                pass

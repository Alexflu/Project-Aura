"""Try a saved Aura look in a disposable profile; no window or connection opens."""
import argparse
from pathlib import Path
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo_root.resolve()))
    from aura.core import Store
    with tempfile.TemporaryDirectory(prefix="aura-preferences-example-") as temporary:
        path = Path(temporary) / "example.db"
        store = Store(path)
        look = dict(store.read()["look"], palette="violet", outfit="stealth", hair="pixie")
        store.apply(look)
        restored = Store(path).read()
        assert restored["look"] == look
        assert not restored["bridge"]
        print("PASS: violet / stealth / pixie restored from a disposable profile; connection remained off.")
    print("The disposable profile was removed. Your normal Aura preferences were not opened.")


if __name__ == "__main__":
    main()

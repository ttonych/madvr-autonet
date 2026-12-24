"""Read the local player. Never sends SetSettings."""

import argparse
import multiprocessing as mp

from madvr_autonet import MadVRError, connect


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="hdrNits", help="Case-insensitive path/name substring")
    parser.add_argument("--folder", help="Directory of your madVR installation")
    parser.add_argument("--display", help="Inspect just this display by name or ID, even if inactive")
    args = parser.parse_args()

    with connect(folder=args.folder) as client:
        info = client.renderer
        snap = client.read()
        print(f"{info.player} (PID {info.pid}), madVR {info.version}, {info.monitor}")
        print(
            f"revision={snap.revision}, fields={len(snap.settings)}, editable={sum(s.editable for s in snap.settings)}"
        )
        if snap.target:
            print("active display:", snap.target.id)
        else:
            print("Writes blocked:", snap.target_issue)
            for screen in snap.displays:
                print(
                    screen.name, screen.id, "active:", screen.active, "render_target:", screen.render_target
                )
        for item in snap.find(args.query, display=args.display):
            value = item.value
            label = f"<{len(value)} bytes>" if isinstance(value, bytes) else repr(value)
            print(item.path, "=", label, item.read_only_reason or item.domain)


if __name__ == "__main__":
    mp.freeze_support()
    try:
        main()
    except MadVRError as exc:
        raise SystemExit(str(exc)) from exc

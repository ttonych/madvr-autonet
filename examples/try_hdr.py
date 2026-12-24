"""Preview a change to the active display's hdrNits. No write without --test-display."""

import argparse
import multiprocessing as mp
import time

from madvr_autonet import MadVRError, connect


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("nits", type=int)
    parser.add_argument("--folder", help="Directory of your madVR installation")
    parser.add_argument(
        "--test-display", metavar="ID", help="Send a real 10-second test to this exact display ID"
    )
    args = parser.parse_args()
    live_test = args.test_display is not None
    with connect(folder=args.folder, write=live_test) as client:
        original = client.read()
        display = original.target
        if display is None:
            parser.error(original.target_issue or "No unique active display")
        print(client.renderer.player, client.renderer.pid, display.name, display.id)
        changes = {"hdrNits": args.nits}
        delta = original.preview(changes)
        if not delta:
            print("Already set. No write.")
            return
        print("hdrNits:", original["hdrNits"], "->", args.nits)
        if not live_test:
            print("Preview only. To test for 10 seconds, add --test-display with the ID above.")
            return
        if args.test_display != display.id:
            parser.error("Display ID does not match. No write.")
        with client.temporary(changes, snapshot=original) as trial:
            print("Testing:", trial["hdrNits"], "Backup:", client.last_backup, flush=True)
            time.sleep(10)
        print("After restore:", client.read()["hdrNits"])


if __name__ == "__main__":
    mp.freeze_support()
    try:
        main()
    except MadVRError as exc:
        raise SystemExit(str(exc)) from exc

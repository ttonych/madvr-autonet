"""Apply, undo and temporarily change a preset. No madVR installation needed."""

from madvr_autonet import Scalar, demo


def main() -> None:
    preset: dict[str, Scalar] = {
        "hdrNits": 80,
        "autoQueueSize": False,
        "ditheringAlgo": "errorDifLowNoise",
    }
    with demo() as client:
        before = client.read()
        for change in before.preview(preset):
            print(change.path, change.before, "->", change.after)
        applied = client.apply(preset, snapshot=before)
        print("After one SetSettings:", applied.revision, applied["hdrNits"])
        restored = client.undo()
        print("After undo:", restored.revision, restored["hdrNits"])

        with client.temporary({"hdrNits": 60}, snapshot=restored) as trial:
            print("Temporary:", trial["hdrNits"])
        print("Restored:", client.read()["hdrNits"])


if __name__ == "__main__":
    main()

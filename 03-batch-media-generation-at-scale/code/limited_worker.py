"""Run inside the Module 1 image. Keep the model warm between quality checks."""

import json
import signal
import sys
import time
from pathlib import Path

from batch_inference import draw_illustration, load_image_model, load_kids, write_text


def run(csv_path, output):
    config = json.loads(Path("/inputs/limits.json").read_text())
    remaining = config["worker_deadline"] - time.time()
    if remaining <= 0:
        return
    signal.setitimer(signal.ITIMER_REAL, remaining)
    kids = load_kids(25, csv_path)
    model = load_image_model()
    for index, kid in enumerate(kids, 1):
        folder = output / "cards" / kid.id
        folder.mkdir(parents=True, exist_ok=True)
        card = write_text(kid)
        (folder / "card.json").write_text(card.model_dump_json())
        draw_illustration(model, card.image_prompt).save(folder / "illustration.png")
        print(f"Saved {index}/{len(kids)}: {kid.name}", flush=True)
        if index % 5 == 0 or index == len(kids):
            (output / f"ready-{index}").write_text("ready")
            print(f"Waiting for reviews after picture {index}", flush=True)
            decision = output / f"decision-{index}"
            while not decision.exists():
                time.sleep(1)
            result = decision.read_text().strip()
            print(f"Checkpoint {index}: {result}", flush=True)
            if result != "continue":
                return


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))

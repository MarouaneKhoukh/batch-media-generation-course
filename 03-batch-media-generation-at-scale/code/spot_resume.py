"""Storage and Job helpers for the interruption demo."""

import hashlib
import io
import json
import time
from datetime import datetime

from PIL import Image

from batch_jobs import TERMINAL, cli, read_object, wait_for_jobs


def job_info(job_id):
    return json.loads(cli("ai", "job", "get", job_id, "--format", "json"))


def picture_keys(batch, attempt):
    prefix = f"{batch.prefix}/{attempt}/cards/"
    pages = batch.s3.get_paginator("list_objects_v2").paginate(Bucket=batch.bucket, Prefix=prefix)
    for page in pages:
        for item in page.get("Contents", []):
            key = item["Key"]
            if key.endswith("/illustration.png"):
                yield key


def wait_for_five(batch, job_id):
    previous = None
    deadline = time.monotonic() + 65 * 60
    while time.monotonic() < deadline:
        count = sum(1 for _ in picture_keys(batch, "first"))
        state = job_info(job_id)["status"]["state"]
        if (state, count) != previous:
            print(f"{state} · {count} pictures in the bucket", flush=True)
            previous = (state, count)
        if state in TERMINAL:
            if fingerprints(batch, "first"):
                return  # A real Spot interruption may arrive before the fifth picture.
            raise RuntimeError(f"{job_id} stopped before saving a picture. Use a new take for the demo.")
        if count >= 5:
            return
        time.sleep(5)
    raise TimeoutError(f"Check {job_id} in the Jobs console.")


def cancel_and_wait(job_id):
    state = job_info(job_id)["status"]["state"]
    if state not in TERMINAL and state not in {"CANCELLING", "CANCELING"}:
        print(f"nebius ai job cancel {job_id} --async", flush=True)
        try:
            cli("ai", "job", "cancel", job_id, "--async")
        except RuntimeError:
            if job_info(job_id)["status"]["state"] not in TERMINAL:
                raise
    return wait_for_jobs({"first": job_id}, interval=3)["first"]


def fingerprints(batch, attempt):
    pictures = {}
    for key in picture_keys(batch, attempt):
        obj = batch.s3.get_object(Bucket=batch.bucket, Key=key)
        with obj["Body"] as stream:
            data = stream.read()
        try:
            with Image.open(io.BytesIO(data)) as picture:
                if picture.format != "PNG":
                    raise ValueError("expected a PNG")
                picture.verify()
            # Pillow can decode all pixels even if the upload lost its final checksum.
            if not data.endswith(bytes.fromhex("00000000 49454e44 ae426082")):
                raise ValueError("missing complete PNG end marker")
            with Image.open(io.BytesIO(data)) as picture:
                picture.load()
        except (OSError, ValueError, SyntaxError) as error:
            print(f"Skipping incomplete picture {key}: {error}")
            continue
        child_id = key.split("/")[-2]
        pictures[child_id] = {
            "key": key,
            "sha256": hashlib.sha256(data).hexdigest(),
            "last_modified": obj["LastModified"].isoformat(),
        }
    return pictures


def save_json(batch, filename, value):
    data = json.dumps(value, indent=2, sort_keys=True)
    batch.s3.put_object(Bucket=batch.bucket, Key=f"{batch.prefix}/{filename}",
                        Body=data.encode(), ContentType="application/json")
    (batch.folder / filename).write_text(data)


def first_snapshot(batch):
    """Keep the original comparison even if the presenter restarts the notebook."""
    saved = read_object(batch.s3, batch.bucket, f"{batch.prefix}/before-resume.json")
    if saved is not None:
        return json.loads(saved)
    before = fingerprints(batch, "first")
    if not before:
        raise RuntimeError("No complete PNGs found to resume from.")
    save_json(batch, "before-resume.json", before)
    return before


def worker_draws(batch):
    data = read_object(batch.s3, batch.bucket, f"{batch.prefix}/resume/metrics_batch.json")
    if data is None:
        raise RuntimeError("The resume Job has no final metrics. Check its status and logs.")
    return set(json.loads(data)["steps"]["illustration"]["latency_s"])


def finished_time(batch, label, job):
    status = job["status"]
    if status.get("finished_at"):
        return datetime.fromisoformat(status["finished_at"])
    if status["state"] in {"CANCELLED", "CANCELED"}:
        ops = json.loads(cli("ai", "job", "operation", "list", "--resource-id",
                             job["metadata"]["id"], "--format", "json"))
        for op in ops.get("operations", []):
            if op["description"].lower() == "cancel job" and op.get("finished_at"):
                return datetime.fromisoformat(op["finished_at"])
    # Some Spot failures have no end time. The saved snapshot was taken just after the stop.
    if label == "first":
        obj = batch.s3.head_object(Bucket=batch.bucket, Key=f"{batch.prefix}/before-resume.json")
        return obj["LastModified"]
    raise ValueError("No finish time is available for the resume Job.")


def save_summary(batch, jobs, before, drawn, spot_rate, regular_rate):
    """Save the evidence for this run alongside the pictures."""
    seconds = 0.0
    states = {}
    for label, job_id in jobs.items():
        job = job_info(job_id)
        states[label] = job["status"]["state"]
        created = datetime.fromisoformat(job["metadata"]["created_at"])
        finished = finished_time(batch, label, job)
        seconds += (finished - created).total_seconds()
    hours = seconds / 3600
    cost = {
        "basis": "one GPU per Job, create-to-finish elapsed time, fixed example rates",
        "gpu_hours_estimate": round(hours, 4),
        "spot_usd_per_hour": spot_rate,
        "on_demand_usd_per_hour": regular_rate,
        "spot_usd_estimate": round(hours * spot_rate, 4),
        "on_demand_usd_estimate": round(hours * regular_rate, 4),
        "saved_usd_estimate": round(hours * (regular_rate - spot_rate), 4),
    }
    redrawn = drawn.intersection(before)
    report = {
        "run_id": batch.run_id,
        "jobs": jobs,
        "job_states": states,
        "completed_before_interruption": sorted(before),
        "drawn_on_resume": sorted(drawn),
        "regenerated_ids": sorted(redrawn),
        "regenerated_count": len(redrawn),
        "completed": len(drawn.union(before)),
        "cost": cost,
    }
    save_json(batch, "summary.json", report)
    return report

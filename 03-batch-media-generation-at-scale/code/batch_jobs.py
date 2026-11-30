"""Launch the course worker and read its pictures from Object Storage."""

import csv
import io
import json
import os
import re
import subprocess
import time
from datetime import datetime
from math import ceil
from pathlib import Path
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError
from PIL import Image, ImageDraw

TERMINAL = {"COMPLETED", "CANCELLED", "CANCELED", "FAILED", "ERROR", "DELETING"}

def cli(*args):
    result = subprocess.run(["nebius", *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write_shard(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class SpotBatch:
    """Submit the course worker and read its outputs from one run folder."""

    def __init__(self, bucket, worker, *, run_id=None):
        self.profile = cli("profile", "current")
        self.project = cli("config", "get", "parent-id")
        self.subnet = os.getenv("NEBIUS_SUBNET_ID")
        info = json.loads(cli("storage", "bucket", "get-by-name", "--name", bucket,
                              "--parent-id", self.project, "--format", "json"))
        self.region = info["status"]["region"]
        self.bucket_id = info["metadata"]["id"]
        self.bucket = bucket
        self.worker = worker
        self.storage_session = boto3.Session()
        self.s3 = self.storage_session.client(
            "s3",
            region_name=self.region,
            endpoint_url=f"https://storage.{self.region}.nebius.cloud",
        )
        self.s3.head_bucket(Bucket=bucket)

        # Keep the same three Job names when the presenter restarts the notebook.
        home = Path(__file__).parent / "runs" / self.project / bucket
        home.mkdir(parents=True, exist_ok=True)
        active = home / "active-run.txt"
        if run_id is None:
            if not active.exists():
                active.write_text(f"dtc31-{uuid4().hex[:10]}")
            run_id = os.getenv("COURSE_RUN_ID") or active.read_text().strip()
        self.run_id = run_id
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,35}[a-z0-9]", self.run_id):
            raise ValueError("Use 2–37 lowercase letters, digits or hyphens for COURSE_RUN_ID.")
        self.folder = home / self.run_id
        self.folder.mkdir(exist_ok=True)
        self.prefix = f"runs/03-batch-media-generation-at-scale/{self.run_id}"

    def show_account(self):
        """Show the routing information used by this kernel. No Job is submitted."""
        print("Nebius CLI profile:", self.profile)
        print("Jobs project:", self.project)
        print("Bucket access verified:", self.bucket, f"({self.region})")
        print("Storage profile:", self.storage_session.profile_name)
        print("Storage credential source:", self.storage_session.get_credentials().method)
        print("Subnet:", self.subnet or "project default")

    def submit(self, label, children, *, pause_after=None, limits_file=None):
        """Send one small CSV to the original Module 1 entry point on a Spot H100."""
        shard = self.folder / f"{label}.csv"
        if shard.exists() and read_rows(shard) != children:
            raise ValueError(f"{label} already has a different list of children. Use a new run name.")
        write_shard(shard, children)
        platform = "gpu-h100-sxm"
        preset = "1gpu-16vcpu-200gb"
        worker_args = (
            f"/app/batch_inference.py --kids /inputs/kids.csv --n {len(children)} "
            f"--step text --step illustration --out /data/{self.prefix}/{label} "
            f"--region {self.region} --platform {platform} --preset {preset} --billing preemptible"
        )
        extra_files = []
        if pause_after is not None:
            if not 0 < pause_after < len(children):
                raise ValueError("Pause after at least one picture and before the batch finishes.")
            script = Path(__file__).with_name("pause_worker.py")
            extra_files = ["--inject-file", f"{script}:/app/pause_worker.py"]
            worker_args = (
                f"/app/pause_worker.py /inputs/kids.csv /data/{self.prefix}/{label} {pause_after}"
            )
        if limits_file is not None:
            script = Path(__file__).with_name("limited_worker.py")
            extra_files = [
                "--inject-file", f"{script}:/app/limited_worker.py",
                "--inject-file", f"{limits_file}:/inputs/limits.json",
            ]
            worker_args = f"/app/limited_worker.py /inputs/kids.csv /data/{self.prefix}/{label}"
        request = [
            "ai", "job", "create", "--parent-id", self.project,
            "--name", f"{self.run_id}-{label}",
            "--image", self.worker,
            "--container-command", "python",
            "--args", worker_args,
            "--platform", platform,
            "--preset", preset,
            "--preemptible", "--follows-spot-price",
            "--disk-size", "100Gi",
            "--timeout", "1h",
            "--restart-policy", "never",
            "--inject-file", f"{shard}:/inputs/kids.csv",
            *extra_files,
            "--volume", f"{self.bucket_id}:/data:rw",
        ]
        if self.subnet:
            request.extend(["--subnet-id", self.subnet])
        receipt = self.folder / f"{label}-job.json"
        if not receipt.exists():
            cli(*request, "--dry-run")
        return submit_once(request, receipt)

    def image(self, label, child_id):
        key = f"{self.prefix}/{label}/cards/{child_id}/illustration.png"
        image = read_image(self.s3, self.bucket, key)
        if image is None:
            raise FileNotFoundError(f"s3://{self.bucket}/{key}")
        return image

    def results(self, groups, jobs, states):
        summary, images = collect_batch(self.s3, self.bucket, self.prefix, groups, jobs, states)
        report = json.dumps(summary, indent=2)
        (self.folder / "summary.json").write_text(report)
        self.s3.put_object(Bucket=self.bucket, Key=f"{self.prefix}/summary.json",
                           Body=report.encode(), ContentType="application/json")
        return summary, images


def submit_once(request, receipt):
    """A second execution of a cell reuses its Job, including after a kernel restart."""
    name = request[request.index("--name") + 1]
    try:
        with receipt.open("x") as stream:
            stream.write(json.dumps({"name": name}))
    except FileExistsError:
        saved = json.loads(receipt.read_text())
        if "job_id" in saved:
            return saved["job_id"]
        # A prior submission might have reached Nebius before its ID was saved.
        # If lookup fails, leave the receipt in place for manual reconciliation.
        project = request[request.index("--parent-id") + 1]
        job = json.loads(cli("ai", "job", "get-by-name", "--name", name,
                             "--parent-id", project, "--format", "json"))
        job_id = job["metadata"]["id"]
    else:
        operation = json.loads(cli(*request, "--async", "--format", "json"))
        job_id = operation["resource_id"]
    temporary = receipt.with_suffix(".tmp")
    temporary.write_text(json.dumps({"name": name, "job_id": job_id}))
    temporary.replace(receipt)
    return job_id


def wait_for_jobs(jobs, interval=15):
    states = {}
    deadline = time.monotonic() + 75 * 60
    while time.monotonic() < deadline:
        for label, job_id in jobs.items():
            if states.get(label) in TERMINAL:
                continue
            job = json.loads(cli("ai", "job", "get", job_id, "--format", "json"))
            state = job["status"]["state"]
            if states.get(label) != state:
                print(f"{label}  {job_id}  {state}", flush=True)
            states[label] = state
        if all(state in TERMINAL for state in states.values()):
            return states
        time.sleep(interval)
    raise TimeoutError(f"Check these Jobs in the console before submitting again: {jobs}")


def read_object(s3, bucket, key):
    try:
        response = s3.get_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        if exc.response["Error"]["Code"] in {"NoSuchKey", "404", "NotFound"}:
            return None
        raise
    with response["Body"] as stream:
        return stream.read()


def read_image(s3, bucket, key):
    data = read_object(s3, bucket, key)
    if data is None:
        return None
    with Image.open(io.BytesIO(data)) as image:
        if image.format != "PNG":
            raise ValueError(f"Expected a PNG at {key}")
        return image.convert("RGB")


def collect_batch(s3, bucket, prefix, groups, jobs, states):
    """Check each PNG, including outputs from workers that stopped partway through."""
    images = {}
    records = []
    windows = {}
    for label, group in groups.items():
        for row in group:
            child_id = row["id"]
            key = f"{prefix}/{label}/cards/{child_id}/illustration.png"
            record = {"id": child_id, "name": row["name"], "job_id": jobs[label]}
            try:
                image = read_image(s3, bucket, key)
            except (ValueError, OSError) as exc:
                record.update(status="failed", image=None, reason=f"invalid PNG: {exc}")
            else:
                if image is None:
                    record.update(status="failed", image=None, reason="missing PNG")
                else:
                    images[child_id] = image
                    record.update(status="completed", image=f"s3://{bucket}/{key}")
            records.append(record)
        raw = read_object(s3, bucket, f"{prefix}/{label}/metrics_batch.json")
        if raw is not None:
            timing = json.loads(raw)
            windows[label] = {k: timing[k] for k in ("started_at", "finished_at")}

    overlap = None
    if len(windows) == 2:
        start = max(datetime.fromisoformat(w["started_at"]) for w in windows.values())
        end = min(datetime.fromisoformat(w["finished_at"]) for w in windows.values())
        overlap = round(max(0.0, (end - start).total_seconds()), 3)
    summary = {
        "run_id": prefix.rsplit("/", 1)[-1],
        "jobs": jobs,
        "job_states": states,
        "worker_windows": windows,
        "worker_overlap_s": overlap,
        "completed": len(images),
        "failed": len(records) - len(images),
        "records": records,
    }
    return summary, images


def contact_sheet(records, images):
    rows = ceil(len(records) / 5)
    sheet = Image.new("RGB", (5 * 154, rows * 161), "white")
    draw = ImageDraw.Draw(sheet)
    for i, row in enumerate(records):
        x, y = (i % 5) * 154, (i // 5) * 161
        if row["id"] in images:
            tile = images[row["id"]].copy()
            tile.thumbnail((146, 136))
            sheet.paste(tile, (x, y))
        draw.text((x + 2, y + 139), f'{row["id"]}  {row["name"]}', fill="black")
    return sheet

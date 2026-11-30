"""Lesson 3.3. Time the Spot Jobs, review their pictures, and price each PASS."""

import hashlib
import io
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from batch_jobs import SpotBatch, cli, read_object, wait_for_jobs
from PIL import Image
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from spot_resume import job_info, save_json

from models import JUDGE, Brief
from review_loop import ASSETS, JudgeReply, Rubric, judge_keyframe
from tools import optional_setting, read_env
from tracing import LLMPrice, Tracer

PNG_END = bytes.fromhex("00000000 49454e44 ae426082")
RUBRIC_PATH = ASSETS / "rubric.yaml"
VISION_MODEL = "google/gemma-3-27b-it"


def split_kids(kids, size):
    return [kids[start : start + size] for start in range(0, len(kids), size)]


def picture_brief(kid):
    return Brief(
        product="A Christmas storybook illustration",
        audience=f"A child aged {kid['age']}",
        format="1:1",
        shot=kid["prompt"],
        must_show=kid["wishlist"],
        must_not="People, faces, lettering, signatures, logos or brand names.",
    )


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n")
    temporary.replace(path)


REVIEW_INSTRUCTIONS = (
    "Return one criterion for each rubric ID, in this order: must_show, must_not, shot, audience. "
    "Copy these four IDs exactly. Score each criterion against the supplied brief."
)


async def check_judge_account():
    source = "Module 2 code/.env" if read_env().get("NEBIUS_API_KEY") else "kernel environment"
    await live_judge()
    print(f"Token Factory model access verified: {VISION_MODEL} (key from {source})")


async def live_judge():
    key = optional_setting("NEBIUS_API_KEY")
    if not key:
        raise ValueError("Set NEBIUS_API_KEY in the Module 2 code/.env or your environment.")
    provider = OpenAIProvider(base_url=JUDGE.base_url, api_key=key)
    models = await provider.client.models.list()
    if VISION_MODEL not in {model.id for model in models.data}:
        raise ValueError(f"The recording judge {VISION_MODEL} is unavailable on this account.")
    rubric = Rubric.from_yaml(RUBRIC_PATH)
    ids = [c.id for c in rubric.criteria if c.scope == "keyframe"]
    schema = JudgeReply.model_json_schema()
    schema["$defs"]["CriterionResult"]["properties"]["id"]["enum"] = ids
    schema["properties"]["criteria"].update(minItems=len(ids), maxItems=len(ids))
    response_format = {
        "type": "json_schema",
        "json_schema": {"name": "picture_review", "schema": schema},
    }
    return Agent(
        OpenAIChatModel(VISION_MODEL, provider=provider),
        output_type=str,
        instructions=REVIEW_INSTRUCTIONS,
        model_settings={"temperature": 0, "extra_body": {"response_format": response_format}},
    )


def run_jobs(batch, groups, label, parallel=5):
    """Submit each group once. Use the same concurrency limit for every group size."""
    jobs = {}
    for start in range(0, len(groups), parallel):
        wave = {}
        for index, children in enumerate(groups[start : start + parallel], start=start + 1):
            name = f"{label}-{index:02d}"
            wave[name] = batch.submit(name, children)
        states = wait_for_jobs(wave)
        for name, job_id in wave.items():
            job = job_info(job_id)
            receipt = batch.folder / f"{name}-timing.json"
            # Some interrupted Jobs have no finish timestamp. Record the first observed
            # terminal state; it bounds this Job's elapsed time on the high side.
            if not receipt.exists():
                write_json(
                    receipt,
                    {
                        "id": job_id,
                        "state": states[name],
                        "created": job["metadata"]["created_at"],
                        "finished": job["status"].get("finished_at"),
                        "observed": datetime.now(UTC).isoformat(),
                    },
                )
            jobs[name] = json.loads(receipt.read_text())
    return jobs


def retry_one_missing(batch, groups, jobs):
    """One recovery Job at most. Keep any picture that reached the bucket."""
    for index, children in enumerate(groups, 1):
        name = f"one-{index:02d}"
        if jobs[name]["state"] == "COMPLETED":
            continue
        kid = children[0]
        try:
            batch.image(name, kid["id"]).close()
        except (OSError, ValueError):
            print(f"Retrying {kid['name']}, whose Job stopped before saving a usable picture.")
            return [children], run_jobs(batch, [children], "one-retry")
    return [], {}


async def review_picture(batch, name, job_id, kid, judge, rubric):
    child = kid["id"]
    key = f"{batch.prefix}/{name}/cards/{child}/illustration.png"
    data = read_object(batch.s3, batch.bucket, key)
    record = {
        "id": child,
        "name": kid["name"],
        "job_id": job_id,
        "key": key,
        "verdict": "MISSING",
        "tokens_in": 0,
        "tokens_out": 0,
    }
    if data is None:
        return record
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != "PNG" or image.size != (512, 512) or not data.endswith(PNG_END):
                raise ValueError("expected a 512 × 512 PNG from the Module 1 worker")
            image.load()
    except (OSError, ValueError) as error:
        return {**record, "verdict": "INVALID", "reasons": [str(error)]}

    record["image_sha256"] = hashlib.sha256(data).hexdigest()
    brief = picture_brief(kid)
    identity = hashlib.sha256(
        data
        + brief.model_dump_json().encode()
        + rubric.model_dump_json().encode()
        + VISION_MODEL.encode()
        + REVIEW_INSTRUCTIONS.encode()
    ).hexdigest()
    folder = batch.folder / "reviews" / name / child
    result_file = folder / f"{identity}.json"
    if result_file.exists():
        return {**record, **json.loads(result_file.read_text())}
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / "illustration.png"
    png.write_bytes(data)
    tracer = Tracer(f"{job_id}-{child}-{identity[:12]}")
    previous = tracer.events()
    # A verdict may already be on disk if the notebook closed just before the cache write.
    last = previous[-1] if previous else None
    criteria = None
    if last and last.verdict:
        verdict, reasons = last.verdict, last.reasons
    else:
        reply = await judge_keyframe(
            judge, rubric, brief, png, tracer=tracer, attempt=1, price=None, asset_ref=key
        )
        criteria = [item.model_dump() for item in reply.criteria] if reply else None
        verdict = reply.verdict if reply else "UNPARSEABLE"
        reasons = reply.reasons if reply else ["No valid verdict after the format retries."]
        expected = {c.id for c in rubric.criteria if c.scope == "keyframe"}
        if reply and {c.id for c in reply.criteria} != expected:
            verdict = "WEAK"
            reasons = ["The reply did not score all four rubric criteria.", *reasons]
    events = tracer.events()
    result = {
        **record,
        "verdict": verdict,
        "reasons": reasons,
        "tokens_in": sum(e.tokens_in or 0 for e in events),
        "tokens_out": sum(e.tokens_out or 0 for e in events),
    }
    if criteria is not None:
        result["criteria"] = criteria
    write_json(result_file, result)
    return result


def terminal_timing(timing):
    """A failed create operation can timestamp a Spot loss before the worker starts."""
    if timing["finished"] or timing["state"] != "FAILED":
        return timing
    operations = json.loads(
        cli("ai", "job", "operation", "list", "--resource-id", timing["id"], "--format", "json")
    )
    for op in operations.get("operations", []):
        error = op.get("status") or {}
        if (
            op.get("description", "").lower() == "create job"
            and op.get("finished_at")
            and "startup was interrupted" in error.get("message", "").lower()
        ):
            return {**timing, "finished": op["finished_at"], "failed_at_startup": True}
    return timing


async def score_arm(batch, groups, label, jobs, judge, rubric):
    """Keep incomplete Jobs in the spend and judge every usable PNG they produced."""
    runs = []
    for index, children in enumerate(groups, start=1):
        name = f"{label}-{index:02d}"
        timing = terminal_timing(jobs[name])
        end = datetime.fromisoformat(timing["finished"] or timing["observed"])
        created = datetime.fromisoformat(timing["created"])
        seconds = (end - created).total_seconds()
        raw = read_object(batch.s3, batch.bucket, f"{batch.prefix}/{name}/metrics_batch.json")
        startup = draw = None
        if raw is not None:
            metrics = json.loads(raw)
            images = metrics["steps"]["illustration"]
            startup = (datetime.fromisoformat(metrics["started_at"]) - created).total_seconds()
            startup += images["load_s"]
            draw = sum(images["latency_s"].values())
        elif timing.get("failed_at_startup"):
            startup, draw = seconds, 0.0
        records = []
        for kid in children:
            records.append(await review_picture(batch, name, timing["id"], kid, judge, rubric))
        runs.append(
            {
                **timing,
                "elapsed_s": seconds,
                "startup_and_load_s": startup,
                "drawing_s": draw,
                "pictures": records,
            }
        )
    return runs


def summarize(runs, spot_rate, token_price):
    pictures = [picture for run in runs for picture in run["pictures"]]
    verdicts = Counter(p["verdict"] for p in pictures)
    accepted = verdicts["PASS"]
    reviewed = sum(p["verdict"] not in {"MISSING", "INVALID"} for p in pictures)
    tokens_in = sum(p["tokens_in"] for p in pictures)
    tokens_out = sum(p["tokens_out"] for p in pictures)
    elapsed = sum(run["elapsed_s"] for run in runs)
    first_submit = min(datetime.fromisoformat(run["created"]) for run in runs)
    last_finish = max(datetime.fromisoformat(run["finished"] or run["observed"]) for run in runs)
    gpu_cost = elapsed * spot_rate / 3600
    judge_cost = token_price.cost(tokens_in, tokens_out)
    total = gpu_cost + judge_cost

    def minutes(field):
        if any(run[field] is None for run in runs):
            return None
        return sum(run[field] for run in runs) / 60

    return {
        "jobs": len(runs),
        "requested": len({p["id"] for p in pictures}),
        "reviewed": reviewed,
        "accepted": accepted,
        "verdicts": dict(verdicts),
        "pass_rate": accepted / reviewed if reviewed else None,
        "gpu_hours": elapsed / 3600,
        "wall_min": (last_finish - first_submit).total_seconds() / 60,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "startup_and_load_min": minutes("startup_and_load_s"),
        "drawing_min": minutes("drawing_s"),
        "gpu_usd": gpu_cost,
        "judge_usd": judge_cost,
        "total_usd": total,
        "usd_per_accepted": total / accepted if accepted else None,
    }


def save_comparison(batch, runs, spot_rate, price, rubric):
    report = {
        "run_id": batch.run_id,
        "judge_model": VISION_MODEL,
        "price_catalog": "https://tokenfactory.nebius.com/api/public/models_info",
        "rubric": rubric.version,
        "spot_usd_per_hour": spot_rate,
        "judge_usd_per_million": price.model_dump(),
        "runs": runs,
        "summary": {label: summarize(arm, spot_rate, price) for label, arm in runs.items()},
    }
    initial_reviews = batch.folder / "initial-review-summary.json"
    if initial_reviews.exists():
        report["initial_reviews"] = json.loads(initial_reviews.read_text())
    save_json(batch, "summary.json", report)
    return report


def show_examples(kids, batch=None):
    """Show two children from the first five-child Job."""
    import matplotlib.pyplot as plt

    _, axes = plt.subplots(1, len(kids), figsize=(6, 3), layout="constrained", squeeze=False)
    assets = Path(__file__).resolve().parent.parent / "assets" / "batch-costs"
    for ax, kid in zip(axes[0], kids, strict=True):
        ax.set_title(f"{kid['name']} wants {kid['wishlist']}", fontsize=11)
        ax.axis("off")
        try:
            picture = (
                batch.image("five-01", kid["id"])
                if batch
                else Image.open(assets / f"{kid['id']}.jpg")
            )
        except (OSError, ValueError):
            ax.text(0.5, 0.5, "Picture unavailable", ha="center")
        else:
            with picture:
                ax.imshow(picture)
    plt.show()


async def record_comparison(bucket, take, groups, *, batch=None):
    judge = await live_judge()
    if batch is None:
        batch = SpotBatch(bucket, "docker.io/mnrozhkov/santa-worker:v0.1.0", run_id=take)
    jobs = {}
    for label in ("five", "one", "all"):
        jobs[label] = run_jobs(batch, groups[label], label, parallel=5)
        if label == "one":
            retry_groups, retry_jobs = retry_one_missing(batch, groups[label], jobs[label])

    rubric = Rubric.from_yaml(RUBRIC_PATH)
    price = LLMPrice(input_per_m=0.10, output_per_m=0.30)
    runs = {}
    for label in jobs:
        runs[label] = await score_arm(batch, groups[label], label, jobs[label], judge, rubric)
    runs["one"].extend(await score_arm(batch, retry_groups, "one-retry", retry_jobs, judge, rubric))
    return batch, save_comparison(batch, runs, 0.85, price, rubric)


def deadline_table(report, deadline_minutes):
    from IPython.display import Markdown

    lines = [
        f"| Orders per Job | Jobs used | Drafts ready | Generation time | Within {deadline_minutes} min? |",
        "|---:|---:|---:|---:|---|",
    ]
    for size, label in ((1, "one"), (5, "five"), (25, "all")):
        row = report["summary"][label]
        ready = row["reviewed"]
        requested = row["requested"]
        on_time = ready == requested and row["wall_min"] <= deadline_minutes
        lines.append(f"| {size} | {row['jobs']} | {ready}/{requested} | "
                     f"{row['wall_min']:.1f} min | {'Yes' if on_time else 'No'} |")
    return Markdown("\n".join(lines))


def comparison_table(report):
    from IPython.display import Markdown

    fields = [
        ("Spot Jobs", "jobs", "d"),
        ("Pictures reviewed", "reviewed", "d"),
        ("Accepted pictures", "accepted", "d"),
        ("Judge pass rate", "pass_rate", ".0%"),
        ("Minutes until the last Job finished", "wall_min", ".1f"),
        ("Startup + model load, minutes", "startup_and_load_min", ".1f"),
        ("Drawing, minutes", "drawing_min", ".1f"),
        ("Estimated GPU cost, USD", "gpu_usd", ".4f"),
        ("Judge cost at list price, USD", "judge_usd", ".4f"),
        ("Total, USD", "total_usd", ".4f"),
        ("**USD per accepted picture**", "usd_per_accepted", ".4f"),
    ]
    lines = ["| | 1 child / Job | 5 children / Job | 25 children / Job |", "|---|---:|---:|---:|"]
    for title, key, spec in fields:
        row = [title]
        for label in ("one", "five", "all"):
            value = report["summary"][label][key]
            row.append(format(value, spec) if value is not None else "—")
        lines.append("| " + " | ".join(row) + " |")
    return Markdown("\n".join(lines))

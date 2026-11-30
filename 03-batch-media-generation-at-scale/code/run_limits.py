"""Lesson 3.4. One Spot Job, one warm model, one decision after each five drafts."""

import asyncio
import json
import math
import time
from datetime import UTC, datetime

from batch_costs import RUBRIC_PATH, VISION_MODEL, live_judge, review_picture, write_json
from batch_jobs import TERMINAL, read_object
from botocore.exceptions import ClientError
from spot_resume import cancel_and_wait, finished_time, job_info, save_json

from review_loop import Rubric
from tracing import RUNS, LLMPrice, read_events

LABEL = "orders"
PRICE = LLMPrice(input_per_m=0.10, output_per_m=0.30)
REVIEW_RESERVE = 0.001  # USD per picture, for admission at the recording's list prices.


def validate_order(order):
    if not order["wishlist"].strip():
        raise ValueError(f"{order['id']} ({order['name']}): missing wishlist")


def stored(batch, filename):
    return read_object(batch.s3, batch.bucket, f"{batch.prefix}/{filename}")


def stored_cards(batch):
    prefix = f"{batch.prefix}/{LABEL}/cards/"
    pages = batch.s3.get_paginator("list_objects_v2").paginate(Bucket=batch.bucket, Prefix=prefix)
    return {item["Key"][len(prefix) :] for page in pages for item in page.get("Contents", [])}


def judge_spend(job_id):
    events = [
        event for path in RUNS.glob(f"{job_id}-*/events.jsonl") for event in read_events(path)
    ]
    return PRICE.cost(sum(e.tokens_in or 0 for e in events), sum(e.tokens_out or 0 for e in events))


async def run_class(batch, orders, budget_usd, timeout_minutes, min_acceptance, spot_rate):
    for order in orders:
        validate_order(order)
    if len(orders) != 25 or len({o["id"] for o in orders}) != 25:
        raise ValueError("Use the same 25 distinct orders as lesson 3.3.")
    if not all(math.isfinite(v) and v > 0 for v in (budget_usd, timeout_minutes, spot_rate)):
        raise ValueError("Budget, timeout and hourly quote must be positive.")
    if not 0 <= min_acceptance <= 1:
        raise ValueError("Set the acceptance floor between zero and one.")
    settings = {
        "budget_usd": budget_usd,
        "timeout_minutes": timeout_minutes,
        "min_acceptance": min_acceptance,
        "spot_rate": spot_rate,
    }
    config_file = batch.folder / "limits.json"
    saved = stored(batch, "summary.json")
    if saved:
        report = json.loads(saved)
        if report["limits"] != settings or report["queued"] != len(orders):
            raise ValueError("Use a fresh take name for different settings.")
        if config_file.exists() and json.loads(config_file.read_text())["orders"] != orders:
            raise ValueError("Use a fresh take name for different orders.")
        if "order_ids" in report and report["order_ids"] != [o["id"] for o in orders]:
            raise ValueError("Use a fresh take name for different orders.")
        print("Reusing the finished take", batch.run_id)
        return report
    if config_file.exists():
        config = json.loads(config_file.read_text())
        if config["limits"] != settings or config["orders"] != orders:
            raise ValueError("Use a fresh take name for different settings or orders.")

    allowance = timeout_minutes / 60 * spot_rate + len(orders) * REVIEW_RESERVE
    if allowance > budget_usd:
        raise ValueError(f"Job not submitted: estimated allowance ${allowance:.4f} exceeds budget.")
    judge = await live_judge()
    rubric = Rubric.from_yaml(RUBRIC_PATH)
    if not config_file.exists():
        config = {
            "limits": settings,
            "orders": orders,
            "worker_deadline": time.time() + timeout_minutes * 60,
        }
        # Reserve this bucket prefix so a second laptop cannot attach a fresh worker
        # to an earlier take's continue signals.
        try:
            batch.s3.put_object(
                Bucket=batch.bucket,
                Key=f"{batch.prefix}/manifest.json",
                Body=json.dumps(config).encode(),
                IfNoneMatch="*",
            )
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 412:
                raise ValueError("Take already started. Resume in the original folder.") from error
            raise
        write_json(config_file, config)
    job_id = batch.submit(LABEL, orders, limits_file=config_file)
    print(f"One Spot Job · {job_id} · {len(orders)} orders", flush=True)
    reviews = []
    previous_state = None
    checkpoint = 5
    reason = None
    error_message = None
    try:
        start = datetime.fromisoformat(job_info(job_id)["metadata"]["created_at"])
        while True:
            job = job_info(job_id)
            state = job["status"]["state"]
            if state != previous_state:
                print(state, flush=True)
                previous_state = state
            if state in TERMINAL:
                break
            remaining = config["worker_deadline"] - time.time()
            if remaining <= 0:
                reason = reason or "job_timeout"
                cancel_and_wait(job_id)
                break
            if reason or not stored(batch, f"{LABEL}/ready-{checkpoint}"):
                await asyncio.sleep(min(2, remaining))
                continue
            group = orders[checkpoint - 5 : checkpoint]
            elapsed = (datetime.now(UTC) - start).total_seconds()
            estimated = elapsed / 3600 * spot_rate + judge_spend(job_id)
            if estimated + len(group) * REVIEW_RESERVE > budget_usd:
                reason = "budget_limit"
            else:
                async with asyncio.timeout(remaining):
                    results = await asyncio.gather(
                        *(review_picture(batch, LABEL, job_id, kid, judge, rubric) for kid in group)
                    )
                reviews.extend(results)
                write_json(batch.folder / "reviews.json", reviews)
                accepted = sum(p["verdict"] == "PASS" for p in reviews)
                for p in results:
                    print(f"  {p['name']}: {p['verdict']}", flush=True)
                print(
                    f"{accepted}/{len(reviews)} accepted · floor {min_acceptance:.0%}", flush=True
                )
                current_cost = (
                    datetime.now(UTC) - start
                ).total_seconds() / 3600 * spot_rate + judge_spend(job_id)
                if current_cost >= budget_usd:
                    reason = "budget_limit"
                elif accepted / len(reviews) < min_acceptance:
                    reason = "acceptance_rate_below_minimum"
                elif checkpoint == len(orders):
                    reason = "queue_completed"
            decision = reason or "continue"
            if reason:
                write_json(batch.folder / "stop.json", reason)
            batch.s3.put_object(
                Bucket=batch.bucket,
                Key=f"{batch.prefix}/{LABEL}/decision-{checkpoint}",
                Body=decision.encode(),
            )
            checkpoint += 5
    except TimeoutError:
        reason = "job_timeout"
        cancel_and_wait(job_id)
    except Exception as error:
        reason = "controller_error"
        error_message = type(error).__name__
        cancel_and_wait(job_id)
    except BaseException:
        cancel_and_wait(job_id)
        raise

    job = job_info(job_id)
    state = job["status"]["state"]
    start = datetime.fromisoformat(job["metadata"]["created_at"])
    try:
        end = finished_time(batch, LABEL, job)
        time_basis = "Job creation to terminal timestamp"
    except ValueError:
        end = datetime.now(UTC)
        time_basis = "Job creation to observed terminal state (upper estimate)"
    seconds = (end - start).total_seconds()
    if not reason and (batch.folder / "stop.json").exists():
        reason = json.loads((batch.folder / "stop.json").read_text())
    if not reason:
        reason = "job_timeout" if time.time() >= config["worker_deadline"] else state.lower()
    files = stored_cards(batch)
    generated = [o["id"] for o in orders if f"{o['id']}/illustration.png" in files]
    started = [o["id"] for o in orders if f"{o['id']}/card.json" in files or o["id"] in generated]
    # A timeout may land between two judge replies. Include every completed review.
    reviews = []
    for order in orders:
        folder = batch.folder / "reviews" / LABEL / order["id"]
        for path in folder.glob("*.json"):
            review = json.loads(path.read_text())
            if review["job_id"] == job_id:
                reviews.append(review)
                break
    accepted = sum(p["verdict"] == "PASS" for p in reviews)
    gpu = seconds / 3600 * spot_rate
    judge_usd = judge_spend(job_id)
    summary = {
        "run_id": batch.run_id,
        "job_id": job_id,
        "job_state": state,
        "stop_reason": reason,
        "limits": settings,
        "queued": len(orders),
        "generated": len(generated),
        "generated_ids": generated,
        "generation_failures": len(started) - len(generated),
        "reviewed": len(reviews),
        "awaiting_review": len(set(generated) - {p["id"] for p in reviews}),
        "accepted": accepted,
        "not_accepted": len(reviews) - accepted,
        "acceptance_rate": accepted / len(reviews) if reviews else None,
        "reviews": reviews,
        "unstarted": len(orders) - len(started),
        "unstarted_ids": [o["id"] for o in orders if o["id"] not in started],
        "created": start.isoformat(),
        "ended": end.isoformat(),
        "elapsed_seconds": seconds,
        "time_basis": time_basis,
        "judge_model": VISION_MODEL,
        "judge_usd_per_million": PRICE.model_dump(),
        "estimated_gpu_usd": gpu,
        "estimated_judge_usd": judge_usd,
        "estimated_cost_usd": gpu + judge_usd,
    }
    summary["order_ids"] = [o["id"] for o in orders]
    if error_message:
        summary["error"] = error_message
    save_json(batch, "summary.json", summary)
    return summary

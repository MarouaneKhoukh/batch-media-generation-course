## Homework 3: Factory Scale Challenge

Scale your Homework 1 idea to 200 records, interrupt one of ten parallel Spot Jobs, then resume it. Deliver card text, an illustration and a spoken greeting for each record, plus a video for a reproducible sample of 25. Your report should let a reader reconstruct what finished, how much it cost and whether you paid to remake an existing asset.

### From the lessons to the homework

1. **Prepare all 200 orders.** The [homework CSV](../../../../examples/mediafactory/data/kids.csv) contains only `id,name,age,wishlist`. The lesson worker validates each row and requires three more nonempty fields. Use your own Homework 1 idea to generate a personalized `wish`, a `greeting` for the voice model, and a `prompt` for the illustration. Save the enriched CSV and validate it locally with the Module 1 worker’s `load_kids` before you pay for GPUs.
2. **Add voice and a video sample.** The lessons run `--step text --step illustration`. Add `--step greeting` to produce Kokoro-82M speech for all 200 using their saved card text. Select 25 IDs with a fixed random seed and keep both the seed and IDs. Pass only those rows to `--step clip` (Wan2.2-I2V-A14B) and point that step at the matching Sana illustrations. Keep each child’s existing output path when regrouping the sample. Before starting another step or retry against a shard’s output folder, copy its `metrics_batch.json` to a per-attempt key such as `metrics/<job-id>.json`. The worker replaces the metrics file on each invocation, so a clip-only Job would overwrite the illustration timings needed for Question 8. Allow enough disk for the extra models. Module 1.4 gives the [full worker configuration](../../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md).
3. **Increase concurrency.** The parallel examples run two to five Jobs at once. Divide the input into disjoint shards and increase the number allowed to run at once to ten. For example, ten shards of 20 cover all 200 records. Use `--preemptible --follows-spot-price` with a timeout on each Job. The new-account default is two preemptible VMs per region. Request quota for at least ten, with the disk count, total disk capacity and IP allocations your configuration needs. [How to check and increase quota](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md#quotas-set-how-many-jobs-run-at-once)
4. **Choose limits for your workload.** Set a spending budget, a deadline and a minimum acceptance rate. Justify the floor against what makes an asset usable for your idea. The 3.3 judge passed 12 of 25 (48%). Copying the 70% floor from 3.4 stops that recorded run at the first checkpoint (3 of 5, or 60%). Choose your own floor before you see the homework results. [Cost comparison](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md) · [Run limits](../../../../03-batch-media-generation-at-scale/04-run-limits.md)

### Run and measure

Predict the wall time and estimated cost before launching. Use the [Module 1.5 cost formulas](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md). Each Job pays its own startup and model load. Within one worker, add the generation times for its assigned records and steps. Jobs in parallel overlap in wall time, while their GPU-hours add. Include the separate video sample and record assumptions about transfers, idle gaps and recovery.

Record your regional Spot and on-demand quotes and the date. At about halfway, cancel at least one Job with `nebius ai job cancel` and wait for it to stop. Snapshot completed outputs, resume under the same run ID, and compare the previously completed IDs with what the replacement worker actually generated. Use a key such as `k01/illustration` so a new video for a finished image does not count as a redraw. At the end, check for outstanding Jobs and stop any Endpoints you used. [Interruption and resume](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md) · [Spot quotes](https://docs.nebius.com/signup-billing/spot-prices) · [Regular quotes](https://docs.nebius.com/compute/resources/pricing)

### Summary.json template

Submit one `summary.json` for the whole homework. The individual lesson summaries answer different questions. Copy the template and fill it from your completed run. The empty lists and nulls below are placeholders. For a rate or percentile with no observations, keep `null` and explain the missing data.

```json
{
  "run_id": "",
  "records": null,
  "job_ids": [],
  "peak_parallel_jobs": null,
  "completed_records": null,
  "dead_lettered_records": null,
  "unstarted_records": null,
  "predicted_wall_min": null,
  "actual_wall_min": null,
  "price_date": "",
  "spot_usd_per_gpu_hour": null,
  "on_demand_usd_per_gpu_hour": null,
  "predicted_cost_usd": null,
  "total_cost_usd": null,
  "accepted_assets": null,
  "reviewed_assets": null,
  "cost_per_accepted_asset_usd": null,
  "spot_savings_usd": null,
  "image_latency_p50_s": null,
  "image_latency_p95_s": null,
  "judge_pass_rate_pct": null,
  "min_acceptance": null,
  "floor_rationale": "",
  "completed_before_interruption": [],
  "generated_on_resume": [],
  "regenerated_count": null
}
```

- **Records and Jobs.** Count a record as completed when all assets required for that ID exist and meet your delivery checks. Count a record as dead-lettered if it still fails after you exhaust its allowed retries and set it aside for manual attention. An order stopped before any work began is unstarted. Report any partially finished records as the remainder. Include every Job ID, including recovery. Count overlapping running intervals for the peak. Measure actual wall time from the first submission to the final outcome, including waits.
- **Costs and quality.** Sum GPU time at the applicable rates for every attempt and add review fees. Report which assets you judge and use that unit consistently. Count each accepted record-and-step output once in `accepted_assets`. Include the costs of failed attempts in `total_cost_usd`. Divide total cost by accepted assets for the unit cost. For `judge_pass_rate_pct`, divide the number of PASS reviews by the number of reviews and multiply by 100. Include repeat reviews in this rate. Use `reviewed_assets` for the count of distinct outputs reviewed. Spot savings are the price difference for the same summed GPU-hours at the two rates.
- **Image times.** Pool the seconds from `steps.illustration.latency_s` in the per-attempt copies of `metrics_batch.json` across Jobs with illustration timings. Use the individual values so a slow Job with many images gets the right weight. Report the median for p50. For nearest-rank p95, sort the samples and take item `ceil(0.95 * n)`, counting from one. Mention missing timings from interrupted workers alongside your answers.
- **Resume proof.** Store the completed asset keys observed before the kill and the keys the resumed worker actually generated. The size of the intersection is `regenerated_count`. The same asset may appear in more than one review without having been generated again.

### Question 1

What wall time did you predict for the run, and what did you get? Format: `predicted min, actual min`.

### Question 2

How many Jobs ran in parallel at peak?

- 10
- 5–9
- Fewer than 5

### Question 3

What was the total cost of the run, in USD?

### Question 4

What was your cost per accepted asset, in USD?

### Question 5

How much did spot save compared with on-demand for the same billable time, in USD?

### Question 6

How many items that were done before the kill were regenerated after the resume?

### Question 7

Which 3.3 setting gave you the lowest cost per accepted asset?

- One record per Job
- Five records per Job, one model load
- All 25 records in one Job, one model load
- Other

### Question 8

What were your p50 and p95 generation times per image, in seconds? Format: `p50, p95`.

### Question 9

What was the judge pass rate on your run, in percent?

### Question 10

If you used Sana or Kokoro-82M in Homework 1: what was your median generation time then, and what is it now, in seconds? Format: `HW1 s, HW3 s`. Otherwise enter `n/a`.

## Learning in Public

Share your run in a short post. Tag DataTalksClub and Nebius, and submit the post link with your homework. Don't share credentials, Endpoint tokens or bucket keys.

See the [learning in public guide](https://datatalks.club/docs/courses/zoomcamp-logistics/learning-in-public/) for more ideas.

### Example post for LinkedIn

```text
Completed Module 3 of Production AI Agents for Generative Media!

I generated personalized <image + voice> assets for <N> records on Nebius Serverless AI, over 10 spot GPU Jobs in parallel.
One accepted asset cost $<X>. Spot saved $<Y> vs on-demand.
I killed the run halfway and resumed it: <Z> finished items were regenerated.
The setting that mattered most: <your 3.3 records-per-Job setting>.

My code: <LINK>

@DataTalksClub @Nebius
```

## Submit the results

* Submit your results and your `summary.json` here: https://courses.datatalks.club/production-ai-agents-generative-media/homework/module3
* All questions are about your own run. Any honest answer counts.

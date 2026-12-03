## Homework 3: Factory Scale Challenge

> [!NOTE]
> You need a Nebius project with credits, an Object Storage bucket, and a Token Factory key for the picture judge. Check your account and Spot quota before submitting Jobs. [Module 3 setup](../../../../03-batch-media-generation-at-scale/README.md#run-from-your-own-nebius-account)

In Homework 1 you made ten assets and measured their cost. Now take one creative idea through **200 orders**. Run it on Spot GPUs, interrupt a Job, and show that its replacement finishes the missing work. At the end you should be able to answer two questions: What did one usable asset cost? Did you pay to generate anything twice?

### Choose what to make

Reuse your Homework 1 idea or adapt it to a picture and a spoken greeting. A storybook could give each child a scene and a narrator’s line. A holiday card could show each child’s wish and read their message aloud. Choose one idea you can personalize across the batch.

### Prepare the orders

1. Start with the [200-order CSV](../../../../examples/mediafactory/data/kids.csv). Keep each row’s ID. Add `wish`, `greeting`, and `prompt` for your idea. Check the enriched CSV with the Module 1 worker’s `load_kids` before submitting it.
2. Plan **text, an illustration and a spoken greeting for all 200 orders**. With the course worker, use `--step text --step illustration --step greeting`. Pick **25 IDs** for video using a fixed random seed. Save the seed and selected IDs. For those rows, run `--step clip` against their saved illustrations in the original output folders. [Module 1 worker and disk settings](../../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md)
3. Choose a budget, deadline and minimum judge pass rate **before** the run. Write down what makes an asset usable for your idea and why you chose that floor. Estimate your wall time and cost, including the video sample. Allow for startup and each model load in every Job. Parallel Jobs can overlap in time, but you pay for each GPU. [Cost formulas](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) · [Run limits](../../../../03-batch-media-generation-at-scale/04-run-limits.md)

### Generate, interrupt and measure

1. Split the orders across **10 parallel Spot Jobs**. Ten lists of 20 orders is one way to do it. Check your regional quota for preemptible VMs, disks and IP allocations. Set a timeout on each Job and use `--preemptible --follows-spot-price`. Record the Spot and on-demand hourly rates for the same GPU and region, with the date. [Quota guidance](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md#quotas-set-how-many-jobs-run-at-once) · [Spot prices](https://docs.nebius.com/signup-billing/spot-prices) · [On-demand prices](https://docs.nebius.com/compute/resources/pricing)
2. About halfway through the run, cancel one active Job and wait for it to stop. List its complete assets in the bucket by order ID **and step**, such as `k01/illustration`. Keep the same run ID and give a replacement Job only the missing work. Compare what it actually generated with your saved list. A new clip for an existing illustration is a different asset. [Interrupt and resume](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md)
3. When an attempt produces `metrics_batch.json`, save a copy before another step or retry writes to the same folder. For example, copy it to `metrics/<job-id>.json`. Use the saved timings for Question 8. Record the judge’s verdicts, the highest number of Jobs running at once, and elapsed time from first submission to final outcome.
4. Add GPU costs for every attempt and the judge fees, including rejected work and recovery. Divide by the number of distinct accepted assets. For Spot savings, compare the cost of the same summed GPU-hours at the two rates. [Cost per accepted picture](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md)

### Summary.json template

Save one `summary.json` for the whole batch. Fill it with your own results, including the interruption and recovery. Use `null` and a brief explanation for a rate or percentile you could not measure.

<details>
<summary>Copy the report template and check how to count the results</summary>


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

Count a record as complete when it has all the assets it needs and passes your delivery checks. Count it as dead-lettered if it exhausted its retries, or unstarted if no work began. The remainder is partially finished. Include every Job ID, including the replacement.

For the pass rate, divide PASS reviews by all reviews, including repeat reviews. For cost per accepted asset, count each accepted output once. Give the unit you judged (for example, illustrations) and use it throughout. For image latency, pool the individual times in `steps.illustration.latency_s` across attempts. Report the median and the nearest-rank p95 (item `ceil(0.95 × n)` in sorted order). Mention missing timings from interrupted Jobs.

</details>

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

Which batching setup did you use for the 200 orders?

- One record per Job
- Several records per Job, one model load each
- Other

### Question 8

What were your p50 and p95 generation times per image, in seconds? Format: `p50, p95`.

### Question 9

What was the judge pass rate on your run, in percent?

### Question 10

For the same model and step (Sana illustration or Kokoro-82M speech), what was your median generation time in Homework 1 and Homework 3, in seconds? Enter `HW1 s, HW3 s`, or `n/a` if you have no comparable run.

## Learning in Public

Share your run in a short post. Tag DataTalksClub and Nebius, and submit the post link with your homework. Don't share credentials, Endpoint tokens or bucket keys.

See the [learning in public guide](https://datatalks.club/docs/courses/zoomcamp-logistics/learning-in-public/) for more ideas.

### Example post for LinkedIn

```text
Completed Module 3 of Production AI Agents for Generative Media!

I generated personalized <image + voice> assets for <N> records on Nebius Serverless AI, with <peak Jobs> Spot Jobs running at once.
One accepted asset cost $<X>. Spot saved $<Y> vs on-demand.
I killed the run halfway and resumed it: <Z> finished items were regenerated.
The setting that mattered most: <how you grouped the homework orders and why>.

My code: <LINK>

@DataTalksClub @Nebius
```

## Submit the results

* Submit your results and your `summary.json` here: https://courses.datatalks.club/production-ai-agents-generative-media/homework/module3
* All questions are about your own run. Any honest answer counts.

## Clean up

Cancel any Jobs still running after a stop or failure. Stop any Endpoints you used and delete any DevLabs you created for this homework once you have saved your work. Keep the evidence for your submission, remove temporary storage you no longer need, and check **Billing → Usage** the next day.

## Homework 3: Factory Scale Challenge

> [!NOTE]
> You need a Nebius project with credits, an Object Storage bucket, and a Token Factory key for the picture judge. Check your account and Spot quota before submitting Jobs. [Module 3 setup](../../../../03-batch-media-generation-at-scale/README.md#run-from-your-own-nebius-account)

Take your Homework 1 idea through **200 orders** using the Spot quota you already have. **One available Spot GPU is enough.** Save each finished asset, interrupt one Job, and see exactly what its replacement has to draw again.

### Choose what to make

Reuse your Homework 1 idea or adapt it to a picture and a spoken greeting. A storybook could give each child a scene and a narrator’s line. A holiday card could show each child’s wish and read their message aloud. Choose one idea you can personalize across the batch.

### Prepare the orders

1. Start with the [200-order CSV](../../../../examples/mediafactory/data/kids.csv). Keep each row’s ID. Add `wish`, `greeting`, and `prompt` for your idea. Check the enriched CSV with the Module 1 worker’s `load_kids` before submitting it.
2. Plan **text, an illustration and a spoken greeting for all 200 orders**. With the course worker, use `--step text --step illustration --step greeting`. Pick **25 IDs** for video using a fixed random seed. Save the seed and selected IDs. For those rows, run `--step clip` against their saved illustrations in the original output folders. [Module 1 worker and disk settings](../../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md)
3. Before launch, choose a budget, deadline and minimum judge pass rate for your illustrations. Use these limits during the run, including recovery. If a limit stops the run, report how far you got. [Run limits](../../../../03-batch-media-generation-at-scale/04-run-limits.md)

### Run with your available quota

1. **Split the list and choose how many Jobs can run at once.** For example, eight groups of 25 cover all 200 orders. With one available Spot GPU, run one group at a time. With two, you can run two groups at a time. Start the next group when a slot is free. The same limit applies to recovery and video Jobs. Use a GPU that supports your models, set a timeout, and use `--preemptible --follows-spot-price`. [Check available quota](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md#quotas-set-how-many-jobs-run-at-once)
2. **Interrupt one Job after it has saved some assets.** Cancel it, wait for it to stop, and list the completed assets in its bucket folder. Identify each asset by order and step, for example `k01/illustration`. Give its replacement only the missing work. Compare the keys it actually generated with your saved list. Count the keys that appear on both lists. A new video made from an existing illustration is a different asset. [Interrupt and resume](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md)
3. **Read the results.** Count completed orders and illustrations that passed review. For elapsed time, include the wait between Jobs. For cost, add GPU time at your regional Spot rate for every Job, including recovery and the video sample, plus the judge fees. Record the highest number of Jobs that actually overlapped. [Cost example](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md)

### Summary.json template

Keep one `summary.json` for the whole run. Replace the placeholders with your results. Count an order as completed when all its required assets pass your delivery checks. If a limit stopped the run, put the reason in `outcome`.

```json
{
  "records": 200,
  "completed_records": null,
  "outcome": "",
  "job_ids": [],
  "peak_parallel_jobs": null,
  "actual_wall_min": null,
  "total_cost_usd": null,
  "accepted_illustrations": null,
  "reviewed_illustrations": null,
  "completed_before_interruption": [],
  "generated_on_resume": [],
  "regenerated_count": null
}
```

### Question 1

How many minutes elapsed from the first Job submission to the end of your run?

### Question 2

What was the highest number of Spot Jobs running at the same time? Enter 1 if you ran them one at a time.

### Question 3

What was the estimated total cost of your run, in USD?

### Question 4

How many already-finished assets did the replacement Job generate again? Enter 0 if it skipped them all.

## Learning in Public

Share your run in a short post. Tag DataTalksClub and Nebius, and submit the post link with your homework. Don't share credentials, Endpoint tokens or bucket keys.

See the [learning in public guide](https://datatalks.club/docs/courses/zoomcamp-logistics/learning-in-public/) for more ideas.

### Example post for LinkedIn

```text
Completed Module 3 of Production AI Agents for Generative Media!

I generated personalized <image + voice> assets for <N> records on Nebius Serverless AI, with <peak Jobs> Spot Jobs running at once.
The run took <minutes> minutes and cost about $<total>, including recovery.
I killed the run halfway and resumed it: <Z> finished items were regenerated.

My code: <LINK>

@DataTalksClub @Nebius
```

## Submit the results

* Submit your results and your `summary.json` here: https://courses.datatalks.club/production-ai-agents-generative-media/homework/module3
* All questions are about your own run. Any honest answer counts.

## Clean up

Cancel any Jobs still running after a stop or failure. Stop any Endpoints you used and delete any DevLabs you created for this homework once you have saved your work. Keep the evidence for your submission, remove temporary storage you no longer need, and check **Billing → Usage** the next day.

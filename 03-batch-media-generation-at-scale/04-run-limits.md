---
prev_url: 03-optimizing-cost.md
next_url: ../04-evaluation-observability-production/01-evaluating-media-quality.md
---
# 3.4 Keeping Batch Runs Within Limits

In 3.3 one GPU was enough for the whole class. Give one Spot Job all 25 orders again. This time the worker keeps its model loaded and waits for a decision after every five pictures.

Open the [live Job notebook](code/nb-run-limits.ipynb) in the local environment from 3.3. The live setting starts one paid H100 Job for a fresh take name. Use the same bucket, CLI login, Object Storage credentials and local Token Factory key as in 3.3. Keep the kernel running until the summary appears. To show the actual saved take without starting a GPU, select `LIVE = False`.

## Recording walkthrough

| Show | Say |
|---|---|
| The limits and the 25 names | “We have 25 cents, ten minutes, and a 70% quality floor. All 25 names go into one Job. After the first five pictures, we need four passes to keep drawing.” |
| Sofia’s failed-record test | “An empty wishlist is a bad order. We catch it before renting a GPU. I broke a copy so Sofia’s original paint-set order still goes to the worker.” |
| The live cell and the Jobs console | “Here’s our one Job ID. It loads the same drawing model as Module 1 and saves the pictures in our bucket. After five, the model stays on the GPU while our notebook sends the pictures to the judge.” |
| The five verdicts and the worker’s decision | “Count the passes. If we miss 70%, the worker exits before picture six. If we meet the floor, the same worker draws the next five.” |
| The final summary and the bucket | “Check how many PNGs reached storage. Read the stop reason and elapsed time, then add the GPU estimate and the judge’s token cost. The GPU clock includes the time we waited for the verdicts.” |

The notebook checks the spending allowance before submission and checks estimated spend again at review checkpoints. The ten-minute timer covers startup, drawing and review. The notebook can cancel an outstanding Job, and the worker also has a local deadline. The platform’s one-hour timeout provides a final backstop if the notebook disconnects during provisioning.

The live run writes `summary.json` under its take name in Object Storage and the local `code/runs` directory. It includes the Job ID, terminal state, stop reason, generated and unstarted order IDs, verdicts and cost breakdown. The failed validation example is separate from the run totals.

## Recorded run

One Job received the 25-row CSV. Emma, Lucas and Mika passed. Noah and Sofia earned `RETRY`. The notebook sent `acceptance_rate_below_minimum` at checkpoint five, and the worker exited normally. The cloud console shows `COMPLETED`. Object Storage contains five PNGs, and the remaining 20 orders never started.

| Job lifetime | Estimated GPU cost | Judge tokens at list price | Estimated total |
|---:|---:|---:|---:|
| 6 min 53 s | $0.09746 | $0.00093 | **$0.09839** |

Use the [saved run summary](assets/run-limits/recording.json) on camera to show the Job ID, individual verdicts, pending orders and cost together. Running the live notebook with the same bucket and take name reopens that summary. Use a fresh take name for a new paid run.

<!-- nav:start -->
[← Previous: 3.3 Reducing Media Generation Costs](03-optimizing-cost.md) · [Next: 4.1 Evaluating Media Quality →](../04-evaluation-observability-production/01-evaluating-media-quality.md)
<!-- nav:end -->

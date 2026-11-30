---
prev_url: 01-batch-jobs.md
next_url: 03-optimizing-cost.md
---
# 3.2 Spot GPUs and Surviving Interruptions

In this lesson we run the batch on Spot GPUs, see why a Spot Job can be interrupted, save progress after each completed record, then interrupt a run and resume it without regenerating finished assets. You're done when the resumed run's `summary.json` shows the records done before the interruption, 0 of them regenerated, and the amount Spot saved vs on-demand.

Open the [interrupt-and-resume notebook](code/nb-spot-resume.ipynb) in the local Jupyter environment from 3.1. Use the same bucket, pick a new take name, and keep the Jobs console open beside it.

## Spot GPUs and why Jobs get interrupted

In the 3.1 test, Nebius reclaimed one Spot GPU while it was downloading the worker. The other Job finished all 13 of its pictures. We kept those and retried the 12 children assigned to the interrupted Job.

## Preemption vs restart policy

For the recording, show `Saved 5/25: Mika (k05)` in the Job log. The worker pauses there. Run the notebook’s cancel cell and watch the Job move from `CANCELLING` to `CANCELLED`. A Spot eviction can happen earlier or later. Both Jobs use `--restart-policy never` so you control what gets submitted next.

## Spot pricing and savings

The final cell compares the two Jobs’ combined elapsed time at example Spot and on-demand GPU rates. The estimate includes startup and the filming pause. Use current H100 rates for your recording. [Spot prices](https://docs.nebius.com/signup-billing/spot-prices) · [On-demand prices](https://docs.nebius.com/compute/resources/pricing)

## Save progress after each record

Each child has a separate PNG in the bucket. After the first Job stops, the notebook verifies the PNGs and saves their IDs, SHA-256 fingerprints and storage timestamps in `before-resume.json`. An incomplete PNG goes back on the work list.

## Resubmit with the same run_id

Keep the run name and give the second Job only the missing children. Its outputs go into a separate `resume/` folder. Check the IDs in its actual drawing timings against the first Job’s saved IDs, then recheck the original files. The notebook writes the result to `summary.json`.

## Practice: interrupt and resume

Start with the same 25 children from 3.1. Stop a worker after it has saved a few pictures. Resume the run, then check that all 25 children have a picture and that the finished ones were generated only once.

In our Spot test, the cancelled Job saved Emma through Mika (`k01`–`k05`). The second worker’s timings listed Aino through Will (`k06`–`k25`). All five original PNGs kept their SHA-256 fingerprints and storage timestamps.

<!-- nav:start -->
[← Previous: 3.1 Batch Generation with Serverless Jobs](01-batch-jobs.md) · [Next: 3.3 Reducing Media Generation Costs →](03-optimizing-cost.md)
<!-- nav:end -->

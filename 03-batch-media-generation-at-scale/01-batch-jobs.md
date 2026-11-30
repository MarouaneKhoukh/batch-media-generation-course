---
prev_url: ../02-multi-agent-media-workflows/05-judge-loop.md
next_url: 02-spot-and-interruption.md
---
# 3.1 Batch Generation with Serverless Jobs

In this lesson we submit one GPU Job, check its status and retrieve its output, then split a small batch of records across parallel Jobs and collect the results. You're done when `summary.json` lists every record in the batch as completed or failed, with the Job that ran it.

Open the [local Jupyter notebook](code/nb-batch-jobs.ipynb). Run the Module 1 worker for Emma, then give 13 children to one Spot Job and 12 to another. The gallery shows all 25 illustrations. Use the CLI and bucket setup from [Module 1.4](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#set-up-the-cli-and-the-bucket).

The demo uses `gpu-h100-sxm` in `eu-north1`. Keep the bucket in the same region as your Jobs. If your project has several subnets, set `NEBIUS_SUBNET_ID` to your Module 1 subnet before opening Jupyter.

## One Job: submit, check status, get the output

## Quotas set how many Jobs run at once

## Split a small batch across parallel Jobs

## Collect results and track completed records

## Practice: a small batch over parallel Jobs

<!-- nav:start -->
[← Previous: 2.5 Planner, Generator, Reviewer: the Judge Loop](../02-multi-agent-media-workflows/05-judge-loop.md) · [Next: 3.2 Spot GPUs and Surviving Interruptions →](02-spot-and-interruption.md)
<!-- nav:end -->

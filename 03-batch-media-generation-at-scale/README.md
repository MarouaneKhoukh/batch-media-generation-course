<p align="center">
  <img src="../images/module-3-cover.png" alt="Module 3, Make it scale: Batch Media Generation at Scale. Run, recover, optimize, control: batch Jobs, Spot GPUs with resume, cost per usable output and run limits. You ship Homework 3: Factory Scale Challenge" width="100%">
</p>

# Module 3: Batch Media Generation at Scale

In Module 1 you ran a worker over a list. In Module 2 you reviewed its pictures. Now split 25 orders across Spot GPUs, recover after an interruption, measure what each accepted picture costs, and decide when the worker should stop.

The lessons build on the CLI and bucket from [1.4](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md), the cost formulas from [1.5](../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md), the tickets from [2.4](../02-multi-agent-media-workflows/04-long-running-tools.md), and the judge and rubric from [2.5](../02-multi-agent-media-workflows/05-judge-loop.md).

> [!IMPORTANT]
> A new account starts with two regular and two preemptible VMs per region. Homework 3 runs ten Spot Jobs in parallel, so check that you have ten available preemptible VMs, disks and their matching allocations before the homework week. [How to check and increase quota](01-batch-jobs.md#quotas-set-how-many-jobs-run-at-once)

> [!WARNING]
> If you stop a notebook early, cancel any active Jobs with `nebius ai job cancel <job_ID>` and stop any Endpoints you started. Each lesson Job has a timeout. Lesson 3.4 adds a spending limit before submission and checks it again during the run.

* Video Link (Coming Soon)
* Slides (Coming Soon)

<p align="center">
  <img src="../images/diagram-batch-scale.png" alt="Records fan out to Spot GPU workers that save progress after each record. An interrupted worker returns its records to the queue. Each result is written once to object storage, with a cost report. An interrupted run resumes and skips records that are already done" width="100%">
</p>

## Run from your own Nebius account

JupyterLab and VS Code run Python on your laptop. A live notebook submits Jobs to the project selected by your local Nebius CLI. Opening a different account in the web console only changes the browser session. The GPU Job, bucket and judge use these three settings:

| Used for | What to configure |
|---|---|
| GPU Jobs (3.1–3.4) | Sign in with your own Nebius CLI profile, select your project, and check its Spot GPU quota. The examples were tested on a Spot H100 in `eu-north1`. |
| Object Storage (3.1–3.4) | Create your course bucket in that project. Set up S3-compatible access keys with read/write access to that bucket for the notebook. The Job also needs permission to mount it. Follow the [Module 1 setup](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#set-up-the-cli-and-the-bucket). |
| Picture reviews (3.3–3.4) | Set your own Token Factory `NEBIUS_API_KEY` as in [Module 2](../02-multi-agent-media-workflows/README.md). The judge reads Module 2’s local `code/.env` first, then the kernel environment. A saved key from another account takes precedence over a new environment variable. |

Use the default AWS profile configured in Module 1. From the course repository root, start JupyterLab:

```bash
export BUCKET="your-course-bucket"
# If your project has multiple subnets, set NEBIUS_SUBNET_ID to your subnet ID.
uv sync --extra notebooks
uv run jupyter lab
```

In JupyterLab, open a notebook under `03-batch-media-generation-at-scale/code/`. All four notebooks default to `LIVE = True`. Running the setup cell creates a fresh run ID. Running the submission cells starts paid Spot Jobs. Within that take, rerunning a submission cell uses its existing Job receipt. To re-record after finishing a lesson, switch to `LIVE = False`, keep the same `run_name` (for example `"lesson31-run1"`), and run the notebook from the top. It reads your latest completed take for that lesson and name on this computer, including its Job IDs and results. Keep the local `code/runs/` folder. Choose a different name to keep another take selectable. If set, `COURSE_RUN_ID` overrides the notebook name. For the bundled examples in 3.3 and 3.4, use replay mode with the name `"course-example"` and leave the override unset.

Run the initial setup cells through **Check your account** before submitting work. Read the project, bucket, region, storage credential source and subnet on screen. Lessons 3.3 and 3.4 also check judge model access and show where the key came from. Those checks read account information without submitting a Job or buying a review. Bucket access and model access alone do not verify GPU capacity or identify the owner of a Token Factory key. When the selections match, run the next live cell. Replaying a completed take works offline in all four lessons.

## What you will learn

By the end of this module, you will be able to:

* Submit a GPU Job, check its status and retrieve its output, then split a batch across parallel Jobs and track which records completed
* Run batch work on Spot GPUs, save progress after each completed record, and resume an interrupted run without regenerating finished assets
* Measure startup and generation costs, compare one record per Job with several records sharing one model load, and pick the configuration with the lowest cost per usable output at your quality bar
* Set a spending limit, timeouts and a minimum acceptance rate, check that the run stops when a limit is breached, and report completion, failures, quality and cost

The lesson workers use Sana on a Spot H100 (`gpu-h100-sxm`). They run the text and illustration steps on the first 25 rows of the [prepared Module 1 dataset](../01-consistent-media-generation-on-serverless-gpus/assets/kids.csv). Each live notebook writes its own `summary.json` under `runs/03-batch-media-generation-at-scale/<run-id>/` in the bucket and in its local run folder. The standard Module 1 worker writes per-step timings to `metrics_batch.json` when it finishes. The custom 3.4 worker reports progress through checkpoint files. The judge writes live traces under Module 2’s `code/runs/`.

## Live run costs

Live mode is the default in all four notebooks. Replaying a saved take is free. The following live estimates cover GPU time and, where applicable, review tokens. Check current rates for your region before starting a fresh run. [Spot prices](https://docs.nebius.com/signup-billing/spot-prices) · [Compute prices](https://docs.nebius.com/compute/resources/pricing)

| Lesson | Live work | Estimated cost |
|---|---|---|
| 3.1 | Emma’s Job followed by two parallel Jobs | TODO(author): supply the measured wall time and estimated cost of the 3.1 live run. |
| 3.2 | One interrupted Job and one recovery Job | TODO(author): supply the measured wall time and estimated cost of the 3.2 live run. |
| 3.3 | 31 planned Jobs plus one recovery in the recording | About $3.03. [Recorded comparison](assets/batch-costs/recording.json) |
| 3.4 | One Job supervised at five-picture checkpoints | About $0.10. [Recorded run](assets/run-limits/recording.json) |

## Lessons

* [3.1 Batch Generation with Serverless Jobs](01-batch-jobs.md)
* [3.2 Spot GPUs and Surviving Interruptions](02-spot-and-interruption.md)
* [3.3 Reducing Media Generation Costs](03-optimizing-cost.md)
* [3.4 Keeping Batch Runs Within Limits](04-run-limits.md)

## Homework 3: Factory Scale Challenge

### From the lessons to the homework

The lessons run text and illustration, using two to five Jobs at a time in the parallel examples. Homework 3 scales to 200 records, peaks at ten parallel Spot Jobs, and adds voice for everyone and video for a fixed-seed sample of 25. Check the [quota requirements](01-batch-jobs.md#quotas-set-how-many-jobs-run-at-once) before the homework week.

The [homework CSV](../examples/mediafactory/data/kids.csv) contains only `id,name,age,wishlist`. The lesson worker requires `wish`, `greeting` and `prompt` too. Generate these fields from your Homework 1 creative idea for each row before submitting Jobs. Add `--step greeting` for Kokoro voice and run `--step clip` for the sampled IDs using their saved illustrations. Divide the prepared records into disjoint groups and allow ten Jobs to run concurrently.

Choose and justify your own minimum acceptance rate. In 3.3, the judge passed only 12 of 25 pictures. Copying the 70% floor stops the recorded 3.4 run after five. Submit one homework `summary.json` covering all attempts, including your costs, per-image timings, judge pass rate and proof of resume. The [homework instructions and summary template](../cohorts/2026/homework/03-batch-media-generation-at-scale/homework.md#summaryjson-template) define the fields and how to compute them.

## Capstone Step

Run your own records through your capstone pipeline on 100 records (10 for video) with one interruption → resume. Keep `summary.json`: it is your capstone cost report. See [projects](../projects).

# Community Notes

Did you take notes? You can share them here:

* Add your notes here!

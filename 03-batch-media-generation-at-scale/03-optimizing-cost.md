---
prev_url: 02-spot-and-interruption.md
next_url: 04-run-limits.md
---
# 3.3 Reducing Media Generation Costs

## How many GPUs would you book?

At 9:00, a print shop has 25 storybook orders waiting. The review team needs a draft for every order by 9:10. You have up to five Spot GPUs. Which setup meets the handoff and gives you the lowest cost per picture the team can approve?

Open the [lesson notebook](code/nb-batch-costs.ipynb) in local Jupyter. Leave `LIVE = False` for the video. The pictures, timings and verdicts come from the saved Spot runs.

## Recording walkthrough

| On screen | What to say |
|---|---|
| **1. Open the order queue.** Show the ten-minute deadline, then Emma’s and Sofia’s orders. | “It’s nine o’clock. Emma ordered a telescope and Sofia ordered a paint set. We have 23 more orders behind them. At ten past nine, the reviewer needs 25 pictures on the desk. How many GPUs would you book?” |
| **2. Split the same list three ways.** Run the cell that prints 25 × 1, 5 × 5 and 1 × 25. Pause before revealing the timings. | “One Job means one GPU loads our Module 1 model. We can give it Emma alone, Emma and four classmates, or the whole class. Each child still gets their own picture. With five GPUs available, which plan do you think will make the handoff?” |
| **3. Reveal the handoff table.** Point to the one-child row, then the two rows near seven minutes. | “One child per Job took 44 minutes. Spot stopped Viktor’s worker, so we used the recovery from 3.2 and counted the extra Job. Five Jobs of five took 7.2 minutes. One Job drawing all 25 took 7.1. Both had all the drafts ready by ten past.” |
| **4. Show the pictures before running the verdict cell.** Let viewers look for each gift. | “I can see Emma’s telescope. Can you find Sofia’s paint set? There’s a tree on an open book. Let’s see what our Module 2 judge says. Emma passes. Sofia needs another attempt. We paid to draw and review both.” |
| **5. Read the cost table and make the call.** Point to accepted pictures, dollars per accepted picture, then startup and drawing time. | “The same 12 pictures passed in every setup. Five Jobs cost about 48 cents altogether. Divide that by 12 and we paid four cents per keeper. One Job cost about ten cents altogether, or less than a cent per keeper. It spent six and a half minutes getting ready and just 25 seconds drawing. For this queue, I’d book one GPU.” |
| **6. Close on the remaining orders.** Show the final cell. | “We made the draft handoff. We have 12 pictures we can send and 13 orders that still need work. I’d look at what the judge flagged before spending money on another run.” |

## Recorded decision

| Orders per Job | Jobs used | Drafts ready in 10 min? | Judge PASS | Estimated cost per PASS |
|---:|---:|---|---:|---:|
| 1 | 26 including recovery | No · 44.4 min | 12/25 | 20.34¢ |
| 5 | 5 | Yes · 7.2 min | 12/25 | 4.02¢ |
| 25 | 1 | Yes · 7.1 min | 12/25 | 0.87¢ |

The ten-minute cutoff is a teaching scenario. Generation time runs from first Job submission to last Job finish. The judge evaluated saved drafts separately. Each child’s PNG was byte-identical across the three runs. One recording gives us a choice for this queue. A tighter delivery promise or a different workload needs its own timings.

Cost per PASS includes estimated GPU and judge spend across all attempts. The comparison cost $3.0287 at the recording’s rates. Testing the judge’s reply format beforehand added $0.0115. The notebook includes live-run setup, the model and rates, and the full breakdown. [Recorded timings and verdicts](assets/batch-costs/recording.json)

Before picking a batch size for Homework 3, try a six-minute cutoff on the recording. None of these setups demonstrated that handoff.

<!-- nav:start -->
[← Previous: 3.2 Spot GPUs and Surviving Interruptions](02-spot-and-interruption.md) · [Next: 3.4 Keeping Batch Runs Within Limits →](04-run-limits.md)
<!-- nav:end -->

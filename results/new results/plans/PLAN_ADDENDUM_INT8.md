# Addendum to PLAN.md: the int8 calibration recipe

Written on 30 December 2026 at 17:15 UTC, before the rerun below was started at 17:16.

**This recipe was chosen after seeing the first 20-split results.** The paper's recipe had failed on 12 of 20 Bot-IoT splits, and a small test with 5 benign flows had already worked for int8 without pruning. It is a repair, not something planned in advance. Pruning followed by int8 had not been tested with it.

## New standard recipe

- Draw the same 200 calibration flows as before.
- The sample must hold **at least 5 flows of each class**. If a class has fewer, the missing ones are drawn at random from the **training** rows of the same source network and replace flows of the other class. The unseen network is never used.
- It applies to every source, to int8 alone and to pruning followed by int8, at every level.

## What has to be rerun

- **Bot-IoT:** its sample has 0 or 1 benign flows on all 20 splits, so both networks are rerun in full on all 20.
- **NF-BoT-IoT and NF-ToN-IoT:** their samples hold 88 to 116 and 36 to 60 benign flows. The rule changes nothing, so those results stay. This is checked by converting some of them again and comparing the files.
- **Trees, logistic regression, plain pruning and QAT** do not use this sample. The Bot-IoT rerun includes plain pruning and QAT anyway, and they must come out identical.

## How it is judged

- Same tests and same meaning of "established" as in PLAN.md, applied once to the full set with the new Bot-IoT int8 values in place of the old ones.
- The results with the paper's recipe are kept and reported beside the new ones.
- The number 5 was not tuned. A separate check tries 1, 2, 3, 5, 10 and 20 benign flows with five random draws each, and a plain random sample of 1,000 flows.
- The project's verdict rule is kept. A second verdict is shown beside it that also counts an established drop in own-network F1 as a penalty. That addition was also decided after seeing the results.

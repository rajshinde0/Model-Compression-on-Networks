# Addendum to PLAN.md: pruning levels that start fresh

Written on 30 December 2026 at 17:22 UTC, before this check was started.

**Why.** The project's sweep prunes the same network again and again: the 0.4 network starts from the already pruned and
retrained 0.2 network, and so on. I confirmed this by looking at the weights. The 0.8 network has therefore had 60 extra
training epochs and the 0.2 network 15, while the uncompressed network it is compared with has had none. The paper describes
the levels as if each one started from the uncompressed network.

**What is run.** Duration removed (the main result), all 3 source networks, both network sizes, splits 0 to 19. Every level
(0.2, 0.4, 0.6, 0.8) starts again from the saved uncompressed network, with the same pruning settings and 15 epochs. One more
network gets the 15 epochs **without** pruning ("level 0"), to separate extra training from removing weights. Each is also
converted to int8 with the new calibration recipe. Accuracy on the own and unseen networks for all of them, and evasion for the
same levels as in the main study.

**How it is judged.** Same paired test and the same meaning of "established" as in PLAN.md, corrected over the comparisons of
this check alone.

- The study's main pruning numbers stay the ones from the paper's procedure, with the new int8 recipe. This check is reported
  beside them.
- A conclusion counts as "changed" if a comparison is established in one version and not in the other, or has the opposite sign.
- Whatever comes out is reported, including "no difference".

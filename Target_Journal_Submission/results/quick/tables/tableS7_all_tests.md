| family                       | name                                            | alternative    |   n_pairs |   median_diff |   ci_lo |   ci_hi |   rank_biserial |   p |   p_holm |
|:-----------------------------|:------------------------------------------------|:---------------|----------:|--------------:|--------:|--------:|----------------:|----:|---------:|
| H1_accuracy_loss_under_shift | gblup: Pearson r random-CV vs leave-group-out   | random > group |         4 |        0.1680 |     nan |     nan |             nan | nan |      nan |
| H1_accuracy_loss_under_shift | lgbm: Pearson r random-CV vs leave-group-out    | random > group |         4 |        0.2679 |     nan |     nan |             nan | nan |      nan |
| H1_accuracy_loss_under_shift | mlp: Pearson r random-CV vs leave-group-out     | random > group |         4 |        0.2392 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs RM-CP, in-sample scale: gap            | two-sided      |         4 |        0.0060 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs RM-CP, in-sample scale: bin_gap_mean   | two-sided      |         4 |        0.0036 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs RM-CP, in-sample scale: iscore_rel     | two-sided      |         4 |        0.0231 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Group cross-conformal: gap             | two-sided      |         4 |        0.0108 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Group cross-conformal: bin_gap_mean    | two-sided      |         4 |        0.0087 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Group cross-conformal: iscore_rel      | two-sided      |         4 |        0.0339 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Group + Mondrian bins: gap             | two-sided      |         4 |       -0.0007 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Group + Mondrian bins: bin_gap_mean    | two-sided      |         4 |        0.0039 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Group + Mondrian bins: iscore_rel      | two-sided      |         4 |        0.0072 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Random cross-fit + scale: gap          | two-sided      |         4 |       -0.0242 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Random cross-fit + scale: bin_gap_mean | two-sided      |         4 |       -0.0187 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Random cross-fit + scale: iscore_rel   | two-sided      |         4 |       -0.0115 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Cross-conformal (random): gap          | two-sided      |         4 |       -0.0263 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Cross-conformal (random): bin_gap_mean | two-sided      |         4 |       -0.0240 |     nan |     nan |             nan | nan |      nan |
| ablation                     | RM-CP vs Cross-conformal (random): iscore_rel   | two-sided      |         4 |       -0.0470 |     nan |     nan |             nan | nan |      nan |
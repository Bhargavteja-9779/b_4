| variant                    | key            |   coverage |   abs_cov_gap |   cond_gap_mean |   cov_lowest_rho_quintile |   width_rel |   interval_score_rel |
|:---------------------------|:---------------|-----------:|--------------:|----------------:|--------------------------:|------------:|---------------------:|
| RM-CP (relatedness-scaled) | grp_norm       |      0.913 |         0.017 |           0.036 |                     0.930 |       3.587 |                4.467 |
| RM-CP, in-sample scale     | grp_norm_naive |      0.902 |         0.015 |           0.033 |                     0.922 |       3.448 |                4.454 |
| Group cross-conformal      | grp            |      0.899 |         0.007 |           0.028 |                     0.919 |       3.422 |                4.411 |
| Group + Mondrian bins      | grp_mond       |      0.910 |         0.015 |           0.032 |                     0.923 |       3.582 |                4.461 |
| Random cross-fit + scale   | rand_norm      |      0.868 |         0.042 |           0.054 |                     0.887 |       3.162 |                4.472 |
| Cross-conformal (random)   | cv_rand        |      0.861 |         0.043 |           0.058 |                     0.879 |       3.096 |                4.507 |
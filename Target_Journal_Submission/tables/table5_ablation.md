| variant                    | key            |   coverage |   abs_cov_gap |   cond_gap_mean |   cov_lowest_rho_quintile |   width_rel |   interval_score_rel |
|:---------------------------|:---------------|-----------:|--------------:|----------------:|--------------------------:|------------:|---------------------:|
| RM-CP (relatedness-scaled) | grp_norm       |      0.906 |         0.016 |           0.029 |                     0.916 |       3.253 |                4.089 |
| RM-CP, in-sample scale     | grp_norm_naive |      0.897 |         0.014 |           0.028 |                     0.909 |       3.139 |                4.079 |
| Group cross-conformal      | grp            |      0.907 |         0.009 |           0.024 |                     0.913 |       3.186 |                4.046 |
| Group + Mondrian bins      | grp_mond       |      0.907 |         0.018 |           0.030 |                     0.916 |       3.276 |                4.122 |
| Random cross-fit + scale   | rand_norm      |      0.867 |         0.037 |           0.047 |                     0.888 |       2.870 |                4.126 |
| Cross-conformal (random)   | cv_rand        |      0.860 |         0.044 |           0.053 |                     0.869 |       2.784 |                4.127 |
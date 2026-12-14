**Supplementary Table 1.** Computational resources used by Trapiche, EXPERT and ONN4MST to classify 6,050 samples.

| Resource | Trapiche | EXPERT | ONN4MST |
| :--- | ---: | ---: | ---: |
| SLURM jobs (n) | 1 | 3 | 27 |
| Total wall time (h) | 0.42 | 0.021 | 7.46 |
| Peak memory per job (GiB) | 41.2 | 3.4 | 22.2 |
| Reserved memory per job (GiB) | 76 | 32 | 36 |
| Peak memory × wall time (GiB·h) | 17.3 | 0.055 | 32.4 |
| Throughput (samples h⁻¹) | 14,414 | 294,324 | 811 |

All tools processed the same 6,050 samples on CPU-only nodes of a SLURM cluster, one core per job. Trapiche ran as one job; EXPERT as three (count-matrix construction, expert convert, expert search); ONN4MST as 27 (13 preprocessing and 13 prediction jobs for shards of up to 500 samples, plus one input check). Wall time and peak memory × wall time are summed over jobs; peak and reserved memory are the maximum over jobs. Reserved memory is the amount requested. 1 GiB = 2^30 bytes. Values are from SLURM job reports.

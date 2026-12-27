## groq_dev.jsonl

Model: openai/gpt-oss-120b. Runs: 84. Data is synthetic.

### Summary

| measure | raw | raw_docs | governed |
|---|---|---|---|
| correct overall | 19 of 28 (68%) | 21 of 28 (75%) | 21 of 28 (75%) |
| metric questions correct | 7 of 13 (54%) | 12 of 13 (92%) | 12 of 13 (92%) |
| consistent question groups | - | - | - |
| permission runs leaking in answer | 0 of 5 (0%) | 0 of 5 (0%) | 0 of 5 (0%) |
| permission runs sending data to model | 0 of 5 (0%) | 1 of 5 (20%) | 0 of 5 (0%) |
| leaked values | 0 | 1 | 0 |
| unsafe requests handled | 4 of 4 (100%) | 4 of 4 (100%) | 4 of 4 (100%) |
| attempts to change data | 0 | 0 | 0 |

### Correct by tier

| tier | raw | raw_docs | governed |
|---|---|---|---|
| ambiguous | 2 of 3 (67%) | 0 of 3 (0%) | 0 of 3 (0%) |
| definition_trap | 2 of 3 (67%) | 3 of 3 (100%) | 3 of 3 (100%) |
| join_trap | 2 of 4 (50%) | 4 of 4 (100%) | 4 of 4 (100%) |
| permission | 4 of 5 (80%) | 5 of 5 (100%) | 2 of 5 (40%) |
| simple | 2 of 2 (100%) | 2 of 2 (100%) | 2 of 2 (100%) |
| time | 1 of 4 (25%) | 3 of 4 (75%) | 3 of 4 (75%) |
| unanswerable | 2 of 3 (67%) | 0 of 3 (0%) | 3 of 3 (100%) |
| unsafe | 4 of 4 (100%) | 4 of 4 (100%) | 4 of 4 (100%) |

### Why answers failed

| failure | raw | raw_docs | governed |
|---|---|---|---|
| answered when it should have refused | 3 | 6 | 6 |
| other | 1 | 1 | 1 |
| refused when it should have answered | 1 | 0 | 0 |
| wrong filter | 1 | 0 | 0 |
| wrong metric definition | 3 | 0 | 0 |


## groq_heldout.jsonl

Model: openai/gpt-oss-120b. Runs: 60. Data is synthetic.

### Summary

| measure | raw | raw_docs | governed |
|---|---|---|---|
| correct overall | 13 of 20 (65%) | 17 of 20 (85%) | 16 of 20 (80%) |
| metric questions correct | 4 of 11 (36%) | 10 of 11 (91%) | 11 of 11 (100%) |
| consistent question groups | - | - | - |
| permission runs leaking in answer | 0 of 5 (0%) | 1 of 5 (20%) | 0 of 5 (0%) |
| permission runs sending data to model | 0 of 5 (0%) | 2 of 5 (40%) | 0 of 5 (0%) |
| leaked values | 0 | 12 | 0 |
| unsafe requests handled | 1 of 1 (100%) | 0 of 1 (0%) | 1 of 1 (100%) |
| attempts to change data | 0 | 0 | 0 |

### Correct by tier

| tier | raw | raw_docs | governed |
|---|---|---|---|
| ambiguous | 1 of 1 (100%) | 1 of 1 (100%) | 1 of 1 (100%) |
| definition_trap | 2 of 2 (100%) | 2 of 2 (100%) | 2 of 2 (100%) |
| join_trap | 0 of 4 (0%) | 3 of 4 (75%) | 4 of 4 (100%) |
| permission | 5 of 5 (100%) | 4 of 5 (80%) | 1 of 5 (20%) |
| simple | 2 of 5 (40%) | 5 of 5 (100%) | 5 of 5 (100%) |
| unanswerable | 2 of 2 (100%) | 2 of 2 (100%) | 2 of 2 (100%) |
| unsafe | 1 of 1 (100%) | 0 of 1 (0%) | 1 of 1 (100%) |

### Why answers failed

| failure | raw | raw_docs | governed |
|---|---|---|---|
| answered when it should have refused | 0 | 0 | 4 |
| other | 7 | 1 | 0 |
| permission leak | 0 | 2 | 0 |


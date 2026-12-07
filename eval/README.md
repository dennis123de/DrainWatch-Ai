# Vision Evaluation (`eval/`)

Evaluate the vision severity scorer against the human-labelled drain photo dataset (`labels.csv`).

## Setup (DATA-01 & AI-02)
1. Store real drain photos in a shared drive (never commit raw photo sets to git).
2. Two team members label each photo on the 4-level severity scale (`none`, `low`, `moderate`, `severe`) and record consensus in `eval/labels.csv`.
3. Run `python eval/run_eval.py --labels eval/labels.csv` (uses `VISION_PROVIDER` from `.env`).

## Results (PLACEHOLDER — populate in AI-02)
| Metric | Value | Notes |
| --- | --- | --- |
| Sample size | PLACEHOLDER | Target 30+ labelled photos |
| Exact 4-level agreement | PLACEHOLDER | |
| Within-1-level agreement | PLACEHOLDER | |
| Bad-image rejection rate | PLACEHOLDER | Dark / blurry / not-a-drain |

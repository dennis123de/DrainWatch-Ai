# Drain photo evaluation

## Current dataset

DATA-01 uses the 15 available Nigerian photos, as requested: 14 user-supplied
photos and one Onitsha gutter reference. Collection has stopped. This is short
of the issue's original 30-photo target and is not yet a human-labelled test set.

`labels.csv` contains one real-photo record per selected image. Consensus fields
are blank and `label_status=pending_review`. `mock=false` means the photo is
real; it does not mean its label has been reviewed.

The source package is supplied separately and has not been uploaded to a shared
drive. A metadata-only snapshot (manifest, labels, reviewer worksheets,
reconciliation, credits and source README) is committed in `validation/data01/`.
Raw photos and the photo gallery remain excluded from Git.

## Locations

The user identified photos originally numbered 11–14 as Lagos and the other
user-supplied photos as Annex-B, Gashua, Yobe State. These photos have no EXIF
GPS; their `lat` and `lon` fields remain blank. Only PHOTO-015 has embedded GPS.
Its coordinates describe the recorded camera location, not a surveyed drain.
The package's `manifest.json` maps filenames to originals, preserves SHA-256
hashes, and records source and licence attribution.

## Independent review

1. Give two people the photos and their own `reviewer_1.csv` or `reviewer_2.csv`.
   Keep the other person's answers hidden until both finish.
2. Each person records their name, visible obstruction score, level, blockage
   type, evidence, review date and whether the photo needs further review.
3. Compare answers in `reconciliation.csv`. Discuss disagreements and record
   who resolved them and why. Do not average scores automatically.
4. Copy agreed values into `labels.csv`, set `label_status=reviewed`, and update
   `eval/labels.csv` with those completed records. Leave disputed or
   unassessable images pending; an unknown scene is not a clear drain.

Use the same rubric as `backend/app/services/vision/provider.py`:

| Level | Score | Visible obstruction |
| --- | --- | --- |
| none | 0 | Clear |
| low | greater than 0, below 34 | Minor |
| moderate | 34, below 67 | Substantial partial blockage |
| severe | 67–100 | Mostly or completely blocked |

Blockage types: `plastic`, `sediment`, `vegetation`, `mixed`, `none`.
Use `none` only for score 0. Judge visible obstruction, not flood probability
or water depth. Flag blur, darkness and unclear boundaries for review.
AI-generated suggestions cannot stand in for independent human labels.

## Evaluation status

`python eval/run_eval.py --labels eval/labels.csv` currently only counts records.
It is the AI-02 stub, not a working scorer or evidence of accuracy. The supplied
15-row labels file has 0 completed consensus labels; both reviewer sheets and
the reconciliation file also have 0 completed rows. Exact accuracy,
inter-reviewer agreement, and rejection rates are therefore not estimable. No
vision inference was run. Evaluation must exclude records without agreed human
labels.

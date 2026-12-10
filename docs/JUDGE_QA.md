# Judge Q&A Prep

### 1. "Why not just one ChatGPT call?"
An LLM vision call can tell you *a drain looks blocked*, but it cannot tell you **how many homes sit downstream** or **which drains 3 crews can actually reach in 8 hours before tonight's storm**. DrainWatch AI combines structured vision scoring with terrain criticality, live rainfall forecasts, and route optimisation.

### 2. "How accurate is it?"
We do not claim hydraulic-modelling accuracy. Our risk score (`0–100`) is a **relative prioritisation heuristic** evaluated in two ways: (1) vision scoring checked against human-labelled drain photos (`eval/labels.csv` and `validation/data01/`), and (2) an exploratory historical flood check (`validation/README.md`) where we explicitly report a no-go when verified event points fall outside the provisional Bode Thomas AOI rather than inflating overlap numbers.

### 3. "Why would anyone act on it?"
City drainage agencies and estate managers already spend budgets clearing drains—they just lack a ranked work order and proof of completion. Giving crews an ordered route, mobile checklist, PDF work-order report (`STR-03`), and before/after verification (`STR-01`) fits directly into existing dispatch workflows.

### 4. "What about fake, dark, or duplicate photos?"
Low-confidence (`<0.7`), blurry, dark, or non-drain images are flagged `needs_review` instead of receiving a confident score. In addition, `POST /api/reports` runs `STR-02` checks: perceptual `dhash` + SHA-256 image similarity merges repeat photos at the same drain without skewing priority, flags recycled photos submitted `>500 m` away or with `>500 m` EXIF/manual GPS mismatch as `suspicious` (`needs_review=true`), and tracks privacy-preserving reporter reputation.

### 5. "How do you prevent crews from marking a drain cleared without cleaning it?"
With `STR-01` before/after verification on `PATCH /api/cleanups/{id}/complete`, uploading an after-cleanup photo runs `VisionProvider.score()`. Only confident clear assessments (`confidence >= 0.7`, `needs_review=false`, `severity <= 15`) mark `verified=true` and drop drain risk to `0`; low-confidence or still-blocked after-photos route to `needs_review` (`status=unverified`) without dropping risk.

### 6. "Who pays?"
B2G / B2B SaaS and pilot contracts with state drainage/waste agencies, estate & facility managers, flood insurers looking to reduce claims, and climate adaptation funders.

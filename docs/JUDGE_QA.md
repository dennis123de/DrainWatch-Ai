# Judge Q&A Prep

### 1. "Why not just one ChatGPT call?"
An LLM vision call can tell you *a drain looks blocked*, but it cannot tell you **how many homes sit downstream** or **which 12 drains 3 crews can actually reach in 8 hours before tonight's storm**. DrainWatch AI combines structured vision scoring with terrain criticality, live rainfall forecasts, and route optimisation.

### 2. "How accurate is it?"
We do not claim hydraulic-modelling accuracy. Our risk score is a **relative prioritisation heuristic** validated in two ways: (1) vision scoring evaluated against human-labelled drain photos (`eval/labels.csv`), and (2) a historical flood backtest checking whether our top-risk zones are **consistent with** a documented flood event compared to a random baseline.

### 3. "Why would anyone act on it?"
City agencies and estate managers already spend budgets clearing drains—they just lack a ranked work order. Giving crews an ordered route ("clear these 8 drains first to protect ~310 homes") fits directly into existing dispatch workflows.

### 4. "What about fake, dark, or duplicate photos?"
Low-confidence, blurry, or non-drain images are flagged `needs_review` instead of receiving a confident score. EXIF GPS + radius matching merges repeat reports at the same drain, and duplicate/spam detection is scoped as a stretch feature (`STR-02`).

### 5. "Who pays?"
B2G / B2B SaaS and pilot contracts with state drainage/waste agencies, estate & facility managers, flood insurers looking to reduce claims, and climate adaptation funders.

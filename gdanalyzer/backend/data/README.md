# data/

- `sample_transcript.txt` - a short **invented** transcript used for the **Demo Data** workflow (no real people).
- `relevance_eval.csv` - small **Demo/Evaluation Dataset** for the relevance module.
- `history.db` - created only if you enable session history; git-ignored.

**Do not commit recordings or personal data.** Only use audio you have consent to analyse.

## relevance_eval.csv (Demo/Evaluation Dataset)
Columns: `topic, text, human_label, source` (1 = relevant, 0 = off-topic; `source` = `synthetic-author`).
44 short **synthetic** sentences on 4 topics.
Limitations: written and labelled by the project author, synthetic (not real participant data), tiny, not independently reviewed, so it is
suitable for checking that the pipeline works and for rough threshold exploration - not for claiming accuracy.
For a credible evaluation: have 2+ people label independently (blind to model scores), keep agreed labels, report
agreement (Cohen's kappa), and add consented, anonymised real examples. The loader rejects missing columns, blank
cells, labels other than 0/1, and single-class data. Run `python scripts/evaluate_relevance.py`.

**Optional annotator columns.** `annotator_a`, `annotator_b` (0/1, blank = not labelled) hold each person's own
independent labels; `scripts/evaluate_relevance.py` computes percent agreement and Cohen's kappa only from rows both
labelled. None are shipped, so agreement is currently **not available**.

# Paper

`paper.docx` (editable, IEEE two-column A4 format, Times New Roman 10 pt) and `paper.pdf` (rendered copy).

Before submission:
1. Replace the bracketed author, department, institution and email placeholders on page 1.
2. Verify every reference against its source (the entries were written from memory without internet access).
3. Update the target venue's template requirements if they differ (page limit, section naming).

Every number, table and figure is generated from `backend/eval_results/*.json` by the scripts in `source/`
(`node build.js` after `python figs_results.py`, `fig_arch.py`, `fig_scaling.py`, `eqs.py`; paths inside the scripts point to the
authoring machine and must be adjusted). Re-running the experiments (`python -m app.evaluation.run --seeds 3` and
`python -m app.evaluation.extra --part ...`) reproduces the numbers.

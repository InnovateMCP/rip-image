# Semantic review pack

Image: `still_life.png`

The deterministic analysis is complete. This pack collects the semantic description that pixels cannot supply.

1. Open `overview.jpg` and `overview_grid.jpg` (normalized 3×3 grid) plus `subject_crop.jpg`.
2. Fill `review_answers.json`. Leave unknown fields `null`; do not guess.
3. At minimum, answer `main_subject` and `scene_description`.
4. Run `rip-image apply-review "still_life.png" -o "docs\examples\still-life"`.

`review_tasks.json` contains the question list, hints and required fields. Applying answers reruns the analysis with the semantic description and regenerates every export.

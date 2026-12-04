# Image quality diagnosis

Sharpness is not one number. Laplacian variance responds to fine detail and resolution; Tenengrad responds to edge strength. Compare them with the image size and inspect the focus map before calling an image soft.

Noise is best estimated in flat regions after a median filter. Grain can be intentional; digital noise usually clusters in shadows. A single frame cannot reliably separate film grain from added grain, so say "grain-like texture" unless the source is known.

Compression artifacts appear as 8-pixel block boundaries in JPEG, ringing near hard edges, and colour smearing in chroma channels. Measure blockiness, then describe the visible result.

Motion blur is directional. A structure tensor can suggest a dominant blur direction, but hard edges also create coherence. Label it a possibility unless streaks are visible.

Dynamic range is the useful tonal span. Report clipped highlight and shadow percentages separately. A high-contrast image may still have detail in both ends; clipping is the stronger claim.

Do not declare an image AI-generated or real from forensic pixels alone. Material realism requires semantic inspection and even then remains uncertain.

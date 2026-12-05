# CLI Demonstration (Real Output)

Captured by running `rea-image` on `tests/fixtures/still_life.png` in deterministic mode (`--no-vlm`).

## `rea-image analyse tests/fixtures/still_life.png --no-vlm --quiet`

```text
File        still_life.png
Frame       1200 x 1600 px (3:4 portrait)
Style       commercial / product photography (confidence 0.45)
Subject     not described semantically
Composition moderate framing with visible surroundings; subject does not align with rule-of-thirds intersections
Camera      low angle, looking slightly upward; apparent focal length cannot be established without EXIF; perspective gives only a broad class
Lighting    from behind the subject (backlit; background brighter than subject); moderately hard directional light
Palette     brown #7b5739, light muted cream #e1d4c0, muted beige #c0b09e
Quality     acceptable but not crisp; very low noise
Prompt      82/100 (pass)
Evidence    51 claims, 0 contradictions, 6 uncertainties

Reconstruction prompt
--------------------
A commercial product photograph reconstruction of the reference image. The primary subject, its identity, pose and appearance must come from the reference image itself.

Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.

Place the subject centred horizontally and slightly above the vertical centre. The subject occupies approximately 10% of the frame area, matching the reference scale. Use moderate framing with visible surroundings. Keep the subject fully inside the frame.

Compose for a portrait frame at 3:4. Subject does not align with rule-of-thirds intersections. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 93% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).

Camera angle: low angle, looking slightly upward. Camera below the subject. Horizon roll is about 0.0 degrees.

Apparent lens character: apparent focal length cannot be established without EXIF; perspective gives only a broad class; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.

Key light comes from behind the subject (backlit; background brighter than subject). Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 5.75:1, approximately 2.5 stops. Moderately hard directional light. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Bright edge / rim light visible around the subject. Apparent light colour: neutral, around 5800 K as an estimate.

Shadows fall toward the upper right. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.

Recreate the background visible in the reference without replacing the setting. Background palette: brown #7a583a, muted beige #c7b7a5, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject.

Dominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 17%; secondary muted tan #b3a08c, muted beige #cdbdab, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.

Apply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.

Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.

Depth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.

Image quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.

Use a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.

Use the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not add, remove, duplicate or substitute objects, people, text, logos or scenery. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay. No semantic subject description was available for this run; the reference image itself must supply the subject, and no different person or object may be invented.

Pass -o <dir> to write image_prompt.txt, negative_prompt.txt, IMAGE.md, analysis.json, report.html, evidence/ and assets/.
```

## `rea-image prompt tests/fixtures/still_life.png --no-vlm --quiet --adapt midjourney`

```text
A commercial product photograph reconstruction of the reference image. The primary subject, its identity, pose and appearance must come from the reference image itself.

Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.

Place the subject centred horizontally and slightly above the vertical centre. The subject occupies approximately 10% of the frame area, matching the reference scale. Use moderate framing with visible surroundings. Keep the subject fully inside the frame.

Compose for a portrait frame at 3:4. Subject does not align with rule-of-thirds intersections. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 93% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).

Camera angle: low angle, looking slightly upward. Camera below the subject. Horizon roll is about 0.0 degrees.

Apparent lens character: apparent focal length cannot be established without EXIF; perspective gives only a broad class; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.

Key light comes from behind the subject (backlit; background brighter than subject). Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 5.75:1, approximately 2.5 stops. Moderately hard directional light. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Bright edge / rim light visible around the subject. Apparent light colour: neutral, around 5800 K as an estimate.

Shadows fall toward the upper right. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.

Recreate the background visible in the reference without replacing the setting. Background palette: brown #7a583a, muted beige #c7b7a5, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject.

Dominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 17%; secondary muted tan #b3a08c, muted beige #cdbdab, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.

Apply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.

Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.

Depth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.

Image quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.

Use a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.

Use the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not add, remove, duplicate or substitute objects, people, text, logos or scenery. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay. No semantic subject description was available for this run; the reference image itself must supply the subject, and no different person or object may be invented. --ar 3:4
```

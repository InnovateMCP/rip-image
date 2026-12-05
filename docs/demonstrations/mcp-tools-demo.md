# MCP Server Demonstration (Real Stdio Session)

All outputs below were captured from a live `stdio` MCP handshake against `python -m rea_image.mcp_server` using `tests/fixtures/still_life.png`.

## Registered tools (`tools/list`)

```text
- analyse_image
- analyse_composition
- analyse_lighting
- analyse_camera
- analyse_colors
- analyse_quality
- generate_image_prompt
- generate_negative_prompt
- export_prompt_txt
- export_analysis
```

## `analyse_colors`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png"
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "module": "colors",
  "result": {
    "dominant_colors": [
      {
        "hex": "#7b5739",
        "rgb": [
          123,
          87,
          57
        ],
        "name": "brown",
        "share": 0.2802,
        "role": "dominant",
        "lightness": 0.482,
        "saturation": 0.537
      },
      {
        "hex": "#e1d4c0",
        "rgb": [
          225,
          212,
          192
        ],
        "name": "light muted cream",
        "share": 0.2005,
        "role": "dominant",
        "lightness": 0.882,
        "saturation": 0.145
      },
      {
        "hex": "#c0b09e",
        "rgb": [
          192,
          176,
          158
        ],
        "name": "muted beige",
        "share": 0.1718,
        "role": "dominant",
        "lightness": 0.753,
        "saturation": 0.18
      }
    ],
    "secondary_colors": [
      {
        "hex": "#b3a08c",
        "rgb": [
          179,
          160,
          140
        ],
        "name": "muted tan",
        "share": 0.1305,
        "role": "secondary",
        "lightness": 0.702,
        "saturation": 0.224
      },
      {
        "hex": "#cdbdab",
        "rgb": [
          205,
          189,
          171
        ],
        "name": "muted beige",
        "share": 0.1286,
        "role": "secondary",
        "lightness": 0.8,
        "saturation": 0.169
      },
      {
        "hex": "#b17449",
        "rgb": [
          177,
          116,
          73
        ],
        "name": "tan",
        "share": 0.0638,
        "role": "secondary",
        "lightness": 0.69,
        "saturation": 0.592
      }
    ],
    "accent_colors": [
      {
        "hex": "#5b3b28",
        "rgb": [
          91,
          59,
          40
        ],
        "name": "chocolate",
        "share": 0.0245,
        "role": "accent",
        "lightness": 0.357,
        "saturation": 0.573
      }
    ],
    "color_count": 7,
    "saturation": 0.3097,
    "contrast": 0.182,
    "brightness": 0.6382,
    "dynamic_range": 0.5569,
    "black_point": 32.16,
    "white_point": 87.84,
    "shadow_tint": "neutral",
    "highlight_tint": "warm",
    "color_temperature": "neutral",
    "temperature_kelvin_estimate": 5800,
    "white_balance": "near-neutral",
    "grading_style": "natural grade close to source colours",
    "tonal_style": "balanced tonal range",
    "mean_rgb": [
      175.9,
      151.0,
      127.6
    ],
    "mean_lab": [
      63.8,
      6.3,
      16.3
    ],
    "histogram": {
      "lightness": "<32 bins omitted>"
    },
    "hue_distribution": {
      "red": 1.0
    },
    "notes": ""
  },
  "evidence": [
    {
      "claim": "Dominant palette: brown #7b5739 (28%), light muted cream #e1d4c0 (20%), muted beige #c0b09e (17%)",
      "value": [
        {
          "hex": "#7b5739",
          "name": "brown",
          "share": 0.2802
        },
        {
          "hex": "#e1d4c0",
          "name": "light muted cream",
          "share": 0.2005
        },
        {
          "hex": "#c0b09e",
          "name": "muted beige",
          "share": 0.1718
        }
      ],
      "category": "observed",
      "confidence": 0.86,
      "source": "k-means colour clustering",
      "module": "colors",
      "detail": ""
    },
    {
      "claim": "Mean saturation 0.31, contrast 0.18, brightness 0.64",
      "value": {
        "saturation": 0.31,
        "contrast": 0.182,
        "brightness": 0.638
      },
      "category": "observed",
      "confidence": 0.9,
      "source": "pixel_measurement",
      "module": "colors",
      "detail": ""
    },
    {
      "note": "... 3 more evidence claims"
    }
  ],
  "counts": {
    "observed": 2,
    "inferred": 3,
    "uncertain": 0
  },
  "contradictions": [],
  "uncertainties": [
    "Exact camera body, lens model and capture settings are unknowable from pixels alone unless EXIF supplies them.",
    "The subject's identity and anything outside the frame cannot be established from the image.",
    "Lighting directions are inferred from shading and can be ambiguous on flat, frontal or heavily retouched images.",
    "Heuristic scores (style, lens class, depth of field) are estimates with stated confidence, not measurements of the original scene.",
    "No EXIF camera settings were present; all camera and lens values are visual estimates.",
    "No semantic description was supplied, so subject identity, materials, text and scene context are limited to measurable evidence."
  ]
}
```

## `analyse_lighting`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png"
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "module": "lighting",
  "result": {
    "key_light_direction": "from behind the subject (backlit; background brighter than subject)",
    "key_light_angle_degrees": 135.0,
    "light_quality": "moderately hard directional light",
    "contrast_ratio": "4.19:1",
    "contrast_stops": 2.07,
    "fill": "minimal fill; deep shadows with strong separation",
    "rim_light": "bright edge / rim light visible around the subject",
    "ambient_light": "low ambient fill; deep shadows",
    "shadow_direction": "shadows fall toward the upper right",
    "shadow_softness": "subject-side shadows; edge detail is hard to separate from the bright background",
    "shadow_length": "not measurable against a bright background",
    "highlights": "highlights retain detail without significant clipping",
    "clipped_highlights_pct": 0.0,
    "clipped_shadows_pct": 0.0,
    "exposure": "balanced midtone exposure",
    "color_temperature": "neutral",
    "temperature_kelvin_estimate": 5800,
    "natural_or_artificial": "single dominant source; natural or artificial cannot be confirmed from pixels alone",
    "reflections": "no clear specular reflections detected",
    "light_sources": [
      "one dominant unidentified source"
    ],
    "lighting_pattern": "backlit / rim-lit composition",
    "notes": "",
    "rim_score": 1.451,
    "specular_count": 0,
    "shadow_share": 0.0,
    "softness_spread": 0.345,
    "backlit": true,
    "brightest_quadrant": "bottom_left"
  },
  "evidence": [
    {
      "claim": "Key light direction: from behind the subject (backlit; background brighter than subject) (brightest subject quadrant: bottom_left)",
      "value": "bottom_left",
      "category": "inferred",
      "confidence": 0.55,
      "source": "subject luminance quadrants + background separation",
      "module": "lighting",
      "detail": ""
    },
    {
      "claim": "Lit-to-shadow contrast is approximately 4.2:1 (2.1 stops)",
      "value": 4.194,
      "category": "observed",
      "confidence": 0.7,
      "source": "linear luminance percentiles within the subject region",
      "module": "lighting",
      "detail": ""
    },
    {
      "note": "... 6 more evidence claims"
    }
  ],
  "counts": {
    "observed": 2,
    "inferred": 5,
    "uncertain": 1
  },
  "contradictions": [],
  "uncertainties": [
    "Exact camera body, lens model and capture settings are unknowable from pixels alone unless EXIF supplies them.",
    "The subject's identity and anything outside the frame cannot be established from the image.",
    "Lighting directions are inferred from shading and can be ambiguous on flat, frontal or heavily retouched images.",
    "Heuristic scores (style, lens class, depth of field) are estimates with stated confidence, not measurements of the original scene.",
    "No EXIF camera settings were present; all camera and lens values are visual estimates.",
    "No semantic description was supplied, so subject identity, materials, text and scene context are limited to measurable evidence."
  ]
}
```

## `analyse_camera`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png"
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "module": "camera",
  "result": {
    "angle": "low angle, looking slightly upward",
    "camera_height": "camera below the subject",
    "roll_degrees": 0.0,
    "perspective": "strong converging perspective",
    "perspective_strength": 0.793,
    "apparent_focal_length": "apparent wide-angle perspective (inferred)",
    "focal_length_class": "wide-angle",
    "focal_length_35mm_exif": null,
    "lens_character": "apparent wide-angle perspective (inferred); very shallow depth of field; visible perspective convergence; verticals lean toward a vanishing point",
    "distortion": "visible perspective convergence; verticals lean toward a vanishing point",
    "depth_of_field": "very shallow depth of field",
    "dof_strength": 1.0,
    "focus_plane": "sharpest detail sits above the subject centre",
    "in_focus_area": 0.03,
    "subject_distance": "medium-close to the camera",
    "vanishing_point_count": 1,
    "vanishing_points": [
      [
        627.9,
        828.7
      ]
    ],
    "vignetting": "no significant vignetting",
    "exif_summary": null,
    "notes": "",
    "vertical_line_count": 8,
    "perspective_slant": 0.1736,
    "focus_map": "<10x10 focus grid omitted>",
    "vignette_ratio": 0.983
  },
  "evidence": [
    {
      "claim": "Depth of field reads as very shallow depth of field (subject/background sharpness ratio 4.86, in-focus area 3%)",
      "value": 4.859,
      "category": "inferred",
      "confidence": 0.66,
      "source": "tile focus map + foreground/background edge energy",
      "module": "camera",
      "detail": ""
    },
    {
      "claim": "Focus plane: sharpest detail sits above the subject centre",
      "value": "sharpest detail sits above the subject centre",
      "category": "inferred",
      "confidence": 0.55,
      "source": "focus-energy centroid vs subject centre",
      "module": "camera",
      "detail": ""
    },
    {
      "note": "... 6 more evidence claims"
    }
  ],
  "counts": {
    "observed": 1,
    "inferred": 6,
    "uncertain": 1
  },
  "contradictions": [],
  "uncertainties": [
    "Exact camera body, lens model and capture settings are unknowable from pixels alone unless EXIF supplies them.",
    "The subject's identity and anything outside the frame cannot be established from the image.",
    "Lighting directions are inferred from shading and can be ambiguous on flat, frontal or heavily retouched images.",
    "Heuristic scores (style, lens class, depth of field) are estimates with stated confidence, not measurements of the original scene.",
    "No EXIF camera settings were present; all camera and lens values are visual estimates.",
    "No semantic description was supplied, so subject identity, materials, text and scene context are limited to measurable evidence."
  ]
}
```

## `analyse_composition`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png"
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "module": "composition",
  "result": {
    "subject_box": [
      0.375,
      0.195,
      0.2708,
      0.3725
    ],
    "subject_center": [
      0.5104,
      0.3812
    ],
    "subject_placement": "upper center",
    "subject_scale": "large within the frame (20.9% of frame area)",
    "rule_of_thirds": "subject does not align with rule-of-thirds intersections",
    "thirds_distance": 0.1634,
    "symmetry": "strong bilateral symmetry",
    "symmetry_score": 0.949,
    "negative_space": 0.93,
    "balance": "broadly balanced around the centre",
    "balance_left_right": 0.4841,
    "balance_top_bottom": 0.552,
    "visual_mass": [
      0.5065,
      0.4651
    ],
    "framing": "medium-close framing",
    "crop": "subject is fully contained within the frame",
    "horizon": "low in the frame (about 71% from the top), suggesting an upward camera tilt",
    "leading_lines": false,
    "line_angle": 0.0,
    "vanishing_point_hint": null,
    "depth_layers": "clearly separated subject and background (foreground plane reads sharper)",
    "background_complexity": "moderately detailed background",
    "edge_density": 0.0886,
    "visual_balance_score": 0.95,
    "notes": "",
    "symmetry_luma": 0.901,
    "symmetry_vertical": 0.732,
    "line_count": 7,
    "subject_margin": 0.195,
    "face_count": 0
  },
  "evidence": [
    {
      "claim": "Subject placement: upper center; subject does not align with rule-of-thirds intersections",
      "value": {
        "center": [
          0.5104,
          0.3812
        ],
        "placement": "upper center"
      },
      "category": "observed",
      "confidence": 0.8,
      "source": "saliency centroid + subject mask",
      "module": "composition",
      "detail": ""
    },
    {
      "claim": "Subject scale: large within the frame; medium-close framing; subject is fully contained within the frame",
      "value": 0.2086,
      "category": "observed",
      "confidence": 0.82,
      "source": "subject mask area",
      "module": "composition",
      "detail": ""
    },
    {
      "note": "... 4 more evidence claims"
    }
  ],
  "counts": {
    "observed": 2,
    "inferred": 4,
    "uncertain": 0
  },
  "contradictions": [],
  "uncertainties": [
    "Exact camera body, lens model and capture settings are unknowable from pixels alone unless EXIF supplies them.",
    "The subject's identity and anything outside the frame cannot be established from the image.",
    "Lighting directions are inferred from shading and can be ambiguous on flat, frontal or heavily retouched images.",
    "Heuristic scores (style, lens class, depth of field) are estimates with stated confidence, not measurements of the original scene.",
    "No EXIF camera settings were present; all camera and lens values are visual estimates.",
    "No semantic description was supplied, so subject identity, materials, text and scene context are limited to measurable evidence."
  ]
}
```

## `analyse_quality`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png"
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "module": "quality",
  "result": {
    "sharpness_score": 0.389,
    "sharpness": "acceptable but not crisp",
    "edge_clarity": 0.016,
    "texture_detail": 0.888,
    "noise_level": 0.0,
    "noise": "very low noise",
    "grain": "clean, smooth tonal areas",
    "compression_artifacts": "mild compression artifacts",
    "blockiness": 1.134,
    "dynamic_range": 0.557,
    "motion_blur": "no significant directional motion blur detected",
    "depth_blur": "very shallow depth of field",
    "resolution_class": "moderate resolution",
    "material_realism": "not assessed without semantic vision",
    "overall": "good visual quality",
    "notes": "",
    "lap_var": 16.51,
    "tenengrad": 454.27,
    "clipped_pct": 0.0,
    "motion_coherence": 0.44,
    "quality_score": 0.626
  },
  "evidence": [
    {
      "claim": "Sharpness: acceptable but not crisp (Laplacian variance 17, quality score 0.39)",
      "value": 16.5,
      "category": "observed",
      "confidence": 0.78,
      "source": "Laplacian variance / Tenengrad",
      "module": "quality",
      "detail": ""
    },
    {
      "claim": "Noise: very low noise (robust sigma 0.00); clean, smooth tonal areas",
      "value": 0.0,
      "category": "inferred",
      "confidence": 0.58,
      "source": "flat-region residual estimate",
      "module": "quality",
      "detail": ""
    },
    {
      "note": "... 5 more evidence claims"
    }
  ],
  "counts": {
    "observed": 3,
    "inferred": 4,
    "uncertain": 0
  },
  "contradictions": [],
  "uncertainties": [
    "Exact camera body, lens model and capture settings are unknowable from pixels alone unless EXIF supplies them.",
    "The subject's identity and anything outside the frame cannot be established from the image.",
    "Lighting directions are inferred from shading and can be ambiguous on flat, frontal or heavily retouched images.",
    "Heuristic scores (style, lens class, depth of field) are estimates with stated confidence, not measurements of the original scene.",
    "No EXIF camera settings were present; all camera and lens values are visual estimates.",
    "No semantic description was supplied, so subject identity, materials, text and scene context are limited to measurable evidence."
  ]
}
```

## `generate_image_prompt`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png",
  "semantic": {
    "main_subject": "a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince",
    "subject_appearance": "matte terracotta with visible clay texture and a broad hand-thrown shoulder",
    "subject_pose": "upright on a wooden table, centred",
    "objects_relationships": "the vase sits behind the fruit, with the apple to its right and the quince to its left",
    "scene_description": "a quiet interior still life beside a window, warm plaster wall and a dark wooden table",
    "background_objects": [
      "window light patch",
      "plaster wall",
      "wooden table"
    ],
    "materials_textures": "matte clay, waxy fruit skin, coarse wood grain, soft plaster",
    "photography_style": "still-life photography",
    "light_sources": [
      "large window at camera left"
    ],
    "light_direction": "soft directional light from camera left and slightly above",
    "light_quality": "soft, warm, moderate contrast with gentle fill",
    "camera_angle": "slightly above table height, straight-on",
    "lens_appearance": "normal perspective with mild background falloff",
    "depth_of_field": "subject sharp, background softly defocused",
    "color_notes": "warm earth palette of terracotta, ochre and cream",
    "mood": "calm, rustic, contemplative",
    "subject_box": [
      0.36,
      0.22,
      0.33,
      0.5
    ]
  },
  "extra_features": "subtle warm dust motes in the window beam"
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "universal": "A commercial product photograph of a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince with photographic, natural perspective, controlled lighting.\n\nMatte terracotta with visible clay texture and a broad hand-thrown shoulder. Upright on a wooden table, centred. The vase sits behind the fruit, with the apple to its right and the quince to its left. Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.\n\nPlace the subject centred horizontally and centred vertically. The subject occupies approximately 23% of the frame area, matching the reference scale. Use medium-close framing. Keep the subject fully inside the frame.\n\nCompose for a portrait frame at 3:4. Centred composition rather than rule of thirds. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 94% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).\n\nCamera angle: slightly above table height, straight-on. Camera below the subject. Horizon roll is about 0.0 degrees.\n\nApparent lens character: apparent wide-angle perspective (inferred); apparent wide-angle field of view; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Visible lens behaviour: normal perspective with mild background falloff. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.\n\nKey light comes soft directional light from camera left and slightly above. Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 4.48:1, approximately 2.2 stops. Soft, warm, moderate contrast with gentle fill. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Visible or implied sources: large window at camera left. Apparent light colour: neutral, around 5800 K as an estimate.\n\nShadows fall toward the lower left. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.\n\nA quiet interior still life beside a window, warm plaster wall and a dark wooden table. Background palette: muted beige #c5b5a3, brown #7b593a, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject. Visible secondary elements in the background: window light patch, plaster wall, wooden table.\n\nDominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 18%; secondary muted beige #cdbdab, tan #b39f8b, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.\n\nApply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.\n\nMatte clay, waxy fruit skin, coarse wood grain, soft plaster. Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.\n\nDepth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.\n\nImage quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.\n\nUse a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.\n\nRequested extra features to add to the image: subtle warm dust motes in the window beam.\n\nUse the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not remove, duplicate or substitute existing objects, people, text, logos or scenery; only add the requested extra features. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay.\n",
  "negative": "different subject, substituted person, extra people, extra objects, duplicated subject, changed pose, changed clothing, changed background, altered crop, changed aspect ratio, wrong lighting direction, flat lighting, overexposed highlights, crushed shadows, plastic skin, over-smoothed surfaces, oversaturated colours, HDR halos, artificial bokeh, blurry subject, invented text, garbled lettering, watermark, signature, logo, collage, contact sheet, illustration, painting, 3D render look, plastic surfaces, warped geometry, changed product proportions, invented logo, garbled label text, extra product, floating object, wrong shadow direction, messy background, deep focus background, sharp background, asymmetric composition, landscape crop\n",
  "extra_features": "subtle warm dust motes in the window beam",
  "sections": {
    "main_subject": "A commercial product photograph of a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince with photographic, natural perspective, controlled lighting.",
    "subject_identity": "Matte terracotta with visible clay texture and a broad hand-thrown shoulder. Upright on a wooden table, centred. The vase sits behind the fruit, with the apple to its right and the quince to its left. Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.",
    "placement_scale": "Place the subject centred horizontally and centred vertically. The subject occupies approximately 23% of the frame area, matching the reference scale. Use medium-close framing. Keep the subject fully inside the frame.",
    "composition": "Compose for a portrait frame at 3:4. Centred composition rather than rule of thirds. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 94% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).",
    "camera_angle": "Camera angle: slightly above table height, straight-on. Camera below the subject. Horizon roll is about 0.0 degrees.",
    "lens_perspective": "Apparent lens character: apparent wide-angle perspective (inferred); apparent wide-angle field of view; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Visible lens behaviour: normal perspective with mild background falloff. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.",
    "lighting": "Key light comes soft directional light from camera left and slightly above. Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 4.48:1, approximately 2.2 stops. Soft, warm, moderate contrast with gentle fill. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Visible or implied sources: large window at camera left. Apparent light colour: neutral, around 5800 K as an estimate.",
    "shadows": "Shadows fall toward the lower left. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.",
    "background": "A quiet interior still life beside a window, warm plaster wall and a dark wooden table. Background palette: muted beige #c5b5a3, brown #7b593a, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject. Visible secondary elements in the background: window light patch, plaster wall, wooden table.",
    "color_palette": "Dominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 18%; secondary muted beige #cdbdab, tan #b39f8b, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.",
    "color_grade": "Apply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.",
    "materials_texture": "Matte clay, waxy fruit skin, coarse wood grain, soft plaster. Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.",
    "depth_of_field": "Depth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.",
    "image_quality": "Image quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.",
    "aspect_ratio": "Use a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.",
    "reference_fidelity": "Use the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not remove, duplicate or substitute existing objects, people, text, logos or scenery; only add the requested extra features. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay.",
    "extra_features": "Requested extra features to add to the image: subtle warm dust motes in the window beam."
  },
  "adaptations": {
    "midjourney": "A commercial product photograph of a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince with photographic, natural perspective, controlled lighting.\n\nMatte terracotta with visible clay texture and a broad hand-thrown shoulder. Upright on a wooden table, centred. The vase sits behind the fruit, with the apple to its right and the quince to its left. Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.\n\nPlace the subject centred horizontally and centred vertically. The subject occupies approximately 23% of the frame area, matching the reference scale. Use medium-close framing. Keep the subject fully inside the frame.\n\nCompose for a portrait frame at 3:4. Centred composition rather than rule of thirds. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 94% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).\n\nCamera angle: slightly above table height, straight-on. Camera below the subject. Horizon roll is about 0.0 degrees.\n\nApparent lens character: apparent wide-angle perspective (inferred); apparent wide-angle field of view; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Visible lens behaviour: normal perspective with mild background falloff. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.\n\nKey light comes soft directional light from camera left and slightly above. Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 4.48:1, approximately 2.2 stops. Soft, warm, moderate contrast with gentle fill. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Visible or implied sources: large window at camera left. Apparent light colour: neutral, around 5800 K as an estimate.\n\nShadows fall toward the lower left. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.\n\nA quiet interior still life beside a window, warm plaster wall and a dark wooden table. Background palette: muted beige #c5b5a3, brown #7b593a, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject. Visible secondary elements in the background: window light patch, plaster wall, wooden table.\n\nDominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 18%; secondary muted beige #cdbdab, tan #b39f8b, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.\n\nApply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.\n\nMatte clay, waxy fruit skin, coarse wood grain, soft plaster. Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.\n\nDepth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.\n\nImage quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.\n\nUse a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.\n\nRequested extra features to add to the image: subtle warm dust motes in the window beam.\n\nUse the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not remove, duplicate or substitute existing objects, people, text, logos or scenery; only add the requested extra features. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay. --ar 3:4",
    "stable_diffusion": "Positive prompt:\nA commercial product photograph of a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince with photographic, natural perspective, controlled lighting.\n\nMatte terracotta with visible clay texture and a broad hand-thrown shoulder. Upright on a wooden table, centred. The vase sits behind the fruit, with the apple to its right and the quince to its left. Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.\n\nPlace the subject centred horizontally and centred vertically. The subject occupies approximately 23% of the frame area, matching the reference scale. Use medium-close framing. Keep the subject fully inside the frame.\n\nCompose for a portrait frame at 3:4. Centred composition rather than rule of thirds. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 94% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).\n\nCamera angle: slightly above table height, straight-on. Camera below the subject. Horizon roll is about 0.0 degrees.\n\nApparent lens character: apparent wide-angle perspective (inferred); apparent wide-angle field of view; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Visible lens behaviour: normal perspective with mild background falloff. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.\n\nKey light comes soft directional light from camera left and slightly above. Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 4.48:1, approximately 2.2 stops. Soft, warm, moderate contrast with gentle fill. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Visible or implied sources: large window at camera left. Apparent light colour: neutral, around 5800 K as an estimate.\n\nShadows fall toward the lower left. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.\n\nA quiet interior still life beside a window, warm plaster wall and a dark wooden table. Background palette: muted beige #c5b5a3, brown #7b593a, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject. Visible secondary elements in the background: window light patch, plaster wall, wooden table.\n\nDominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 18%; secondary muted beige #cdbdab, tan #b39f8b, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.\n\nApply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.\n\nMatte clay, waxy fruit skin, coarse wood grain, soft plaster. Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.\n\nDepth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.\n\nImage quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.\n\nUse a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.\n\nRequested extra features to add to the image: subtle warm dust motes in the window beam.\n\nUse the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not remove, duplicate or substitute existing objects, people, text, logos or scenery; only add the requested extra features. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay.\n\nNegative prompt:\ndifferent subject, substituted person, extra people, extra objects, duplicated subject, changed pose, changed clothing, changed background, altered crop, changed aspect ratio, wrong lighting direction, flat lighting, overexposed highlights, crushed shadows, plastic skin, over-smoothed surfaces, oversaturated colours, HDR halos, artificial bokeh, blurry subject, invented text, garbled lettering, watermark, signature, logo, collage, contact sheet, illustration, painting, 3D render look, plastic surfaces, warped geometry, changed product proportions, invented logo, garbled label text, extra product, floating object, wrong shadow direction, messy background, deep focus background, sharp background, asymmetric composition, landscape crop",
    "flux_dalle_gemini": "A commercial product photograph of a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince with photographic, natural perspective, controlled lighting.\n\nMatte terracotta with visible clay texture and a broad hand-thrown shoulder. Upright on a wooden table, centred. The vase sits behind the fruit, with the apple to its right and the quince to its left. Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object.\n\nPlace the subject centred horizontally and centred vertically. The subject occupies approximately 23% of the frame area, matching the reference scale. Use medium-close framing. Keep the subject fully inside the frame.\n\nCompose for a portrait frame at 3:4. Centred composition rather than rule of thirds. Symmetry reads as strong bilateral symmetry with a score of 0.95. Keep roughly 94% of the frame as quiet negative space. Visual balance: broadly balanced around the centre. Horizon placement: low in the frame (about 71% from the top), suggesting an upward camera tilt. Clearly separated subject and background (foreground plane reads sharper).\n\nCamera angle: slightly above table height, straight-on. Camera below the subject. Horizon roll is about 0.0 degrees.\n\nApparent lens character: apparent wide-angle perspective (inferred); apparent wide-angle field of view; strong converging perspective; visible perspective convergence; verticals lean toward a vanishing point. Visible lens behaviour: normal perspective with mild background falloff. Depth of field: very shallow depth of field. Sharpest detail sits above the subject centre. Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour.\n\nKey light comes soft directional light from camera left and slightly above. Lighting pattern reads as backlit / rim-lit composition. Lit-to-shadow ratio is about 4.48:1, approximately 2.2 stops. Soft, warm, moderate contrast with gentle fill. Minimal fill; deep shadows with strong separation. Ambient level: low ambient fill; deep shadows. Visible or implied sources: large window at camera left. Apparent light colour: neutral, around 5800 K as an estimate.\n\nShadows fall toward the lower left. Shadow character: subject-side shadows; edge detail is hard to separate from the bright background; not measurable against a bright background. Highlight clipping is 0.0% and shadow clipping is 0.0%. Highlights retain detail without significant clipping. Reflections: no clear specular reflections detected.\n\nA quiet interior still life beside a window, warm plaster wall and a dark wooden table. Background palette: muted beige #c5b5a3, brown #7b593a, light muted cream #e1d3c0. Background texture: smooth, low-detail background. Background complexity: simple background with little competing detail. Background depth: background clearly behind the subject plane and out of focus. Background gradient: soft vertical gradient, lighter at the top. Subject-to-background separation: strong tonal or colour separation from the subject. Visible secondary elements in the background: window light patch, plaster wall, wooden table.\n\nDominant palette brown #7b5739 at about 28%, light muted cream #e1d4c0 at about 20%, muted beige #c0b09e at about 18%; secondary muted beige #cdbdab, tan #b39f8b, tan #b17449; accent chocolate #5b3b28. Colour temperature reads as neutral; white balance appears near-neutral. Tonal tint: neutral shadows and warm highlights.\n\nApply a natural grade close to source colours. Use naturally saturated colour with moderate contrast. Balanced tonal range. Black point 32 and white point 88 on a 0 to 100 lightness scale. Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured.\n\nMatte clay, waxy fruit skin, coarse wood grain, soft plaster. Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable. Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish.\n\nDepth of field reads as very shallow depth of field. Focus plane: sharpest detail sits above the subject centre. Background clearly behind the subject plane and out of focus. Approximately 3% of the frame is in the sharp focus band. Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference.\n\nImage quality: acceptable but not crisp. Noise and grain: very low noise; clean, smooth tonal areas. Compression character: mild compression artifacts. Dynamic range: 0.56 across the measured lightness range. Overall quality target: good visual quality. Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish.\n\nUse a 3:4 portrait aspect ratio. Reference dimensions are 1200 by 1600 pixels. Keep the original framing and do not add letterboxing or extra borders.\n\nRequested extra features to add to the image: subtle warm dust motes in the window beam.\n\nUse the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade. Preserve the visual hierarchy and the relative positions and sizes of all objects. Do not remove, duplicate or substitute existing objects, people, text, logos or scenery; only add the requested extra features. Do not change the framing, camera angle or aspect ratio. If a property is not specified above, follow the reference rather than inventing detail. Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay.",
    "concise": "commercial product photograph of a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince. Subject centred horizontally, centred vertically, occupying about 23% of the frame. medium-close framing. Key light soft directional light from camera left and slightly above, 4.48:1 ratio, soft, warm, moderate contrast with gentle fill. smooth, low-detail background; palette brown #7b5739, light muted cream #e1d4c0, muted beige #c0b09e. very shallow depth of field; natural grade close to source colours; 3:4. Extra features to add: subtle warm dust motes in the window beam."
  },
  "quality": {
    "score": 100,
    "passed": true,
    "issues": [],
    "warnings": [],
    "coverage": {
      "main_subject": true,
      "subject_identity": true,
      "placement_scale": true,
      "composition": true,
      "camera_angle": true,
      "lens_perspective": true,
      "lighting": true,
      "shadows": true,
      "background": true,
      "color_palette": true,
      "color_grade": true,
      "materials_texture": true,
      "depth_of_field": true,
      "image_quality": true,
      "aspect_ratio": true,
      "reference_fidelity": true
    }
  },
  "semantic_available": true,
  "provider_status": "ok",
  "addon_question": "Would you like to add extra features in the image?"
}
```

## `generate_negative_prompt`

**Request:**

```json
{
  "image_path": "tests/fixtures/still_life.png",
  "semantic": {
    "main_subject": "a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince",
    "subject_appearance": "matte terracotta with visible clay texture and a broad hand-thrown shoulder",
    "subject_pose": "upright on a wooden table, centred",
    "objects_relationships": "the vase sits behind the fruit, with the apple to its right and the quince to its left",
    "scene_description": "a quiet interior still life beside a window, warm plaster wall and a dark wooden table",
    "background_objects": [
      "window light patch",
      "plaster wall",
      "wooden table"
    ],
    "materials_textures": "matte clay, waxy fruit skin, coarse wood grain, soft plaster",
    "photography_style": "still-life photography",
    "light_sources": [
      "large window at camera left"
    ],
    "light_direction": "soft directional light from camera left and slightly above",
    "light_quality": "soft, warm, moderate contrast with gentle fill",
    "camera_angle": "slightly above table height, straight-on",
    "lens_appearance": "normal perspective with mild background falloff",
    "depth_of_field": "subject sharp, background softly defocused",
    "color_notes": "warm earth palette of terracotta, ochre and cream",
    "mood": "calm, rustic, contemplative",
    "subject_box": [
      0.36,
      0.22,
      0.33,
      0.5
    ]
  }
}
```

**Response:**

```json
{
  "ok": true,
  "image": "still_life.png",
  "negative": "different subject, substituted person, extra people, extra objects, duplicated subject, changed pose, changed clothing, changed background, altered crop, changed aspect ratio, wrong lighting direction, flat lighting, overexposed highlights, crushed shadows, plastic skin, over-smoothed surfaces, oversaturated colours, HDR halos, artificial bokeh, blurry subject, invented text, garbled lettering, watermark, signature, logo, collage, contact sheet, illustration, painting, 3D render look, plastic surfaces, warped geometry, changed product proportions, invented logo, garbled label text, extra product, floating object, wrong shadow direction, messy background, deep focus background, sharp background, asymmetric composition, landscape crop\n",
  "quality": {
    "score": 100,
    "passed": true,
    "issues": [],
    "warnings": [],
    "coverage": {
      "main_subject": true,
      "subject_identity": true,
      "placement_scale": true,
      "composition": true,
      "camera_angle": true,
      "lens_perspective": true,
      "lighting": true,
      "shadows": true,
      "background": true,
      "color_palette": true,
      "color_grade": true,
      "materials_texture": true,
      "depth_of_field": true,
      "image_quality": true,
      "aspect_ratio": true,
      "reference_fidelity": true
    }
  }
}
```

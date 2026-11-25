# Color Harmony Classifier

Classify two or three sRGB colors as **Complementary**, **Analogous**, or **Triadic** using exact OKLCH hue angles.

## Quick start

Requires Python 3.11 or later.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501), select two or three colors, and click **Analyze Harmony**.

- **How classification works** shows the processing steps and matching rules.
- **Advanced settings** contains the gap tolerance control: 0–29.9°, in 0.1° steps; default 5°.
- **Calculation details** shows measured angular gaps and each pattern's maximum gap error.
- **Download JSON** exports the analysis.

Changing tolerance immediately rechecks the last analyzed palette. Submit the form to apply new colors.

Three independent switches in **Advanced settings** are off by default:

- **Show angular gaps** adds clockwise measurement arcs and degree labels inside the wheel.
- **Show ideal pattern** overlays a purple dashed template. Choose a pattern or use the closest one automatically. Its rotation minimizes the largest movement of any color to its ideal position.
- **Show closest pattern** reports the smallest maximum gap error among applicable templates, including ties. A nearest template does not count as a match unless it passes the tolerance.

These switches only change the presentation. Overlays and nearest-pattern comparisons require all hues to be defined. The ideal overlay's color movements and the classifier's gap errors are different measurements.

## Classification rules

```text
HEX / RGB → OKLCH → Hue angles → Circular gaps → Pattern matching
```

Hue angles are normalized to [0°, 360°) and sorted. Gaps are measured between adjacent hues, including the return from the last hue to the first. The gaps sum to 360°.

The sorted gaps are compared with these templates:

| Colors | Pattern | Target gaps |
| --- | --- | --- |
| 2 | Complementary | 180°, 180° |
| 2 | Analogous | 30°, 330° |
| 3 | Analogous | 30°, 30°, 300° |
| 3 | Triadic | 120°, 120°, 120° |

A pattern matches only if **every gap** differs from its target by no more than the tolerance. The **maximum gap error** is the largest of those differences.

For example, gaps of 120.14°, 119.71°, and 120.15° have a maximum Triadic error of about 0.29°. They match at a 5° tolerance and fail at 0.1°.

The entire palette is classified. A complementary pair within a three-color palette does not make the palette Complementary. Color order and rotation of all hue angles by the same amount do not affect the result.

### Tolerance and undefined hue

- The default 5° tolerance and the 30° Analogous template are explicit geometric definitions used by this project.
- The API accepts `0 ≤ tolerance < 30°`. Zero requires an exact match, allowing `1e-9°` for floating-point noise.
- Analogous checks the closing gap too. For [0°, 34°, 68°], the gaps are 34°, 34°, and 292°; the maximum error is 8°, so a 5° tolerance rejects it.
- If any color has OKLCH chroma below `0.01` or undefined hue, the result is `cannot_classify`.
- Lightness does not affect matching. Chroma is used only to check whether hue is defined. Calculations use unrounded angles.

### Hue wheel

Squares retain the input HEX colors and sit at their exact hue angles on one shared radius. Two markers are joined by a line; three by a triangle. Identical hue angles overlap. Undefined hues are not plotted.

The 12 sectors are visual guides and do not affect classification. The background uses fixed OKLCH lightness `L = 0.73` and the maximum in-gamut sRGB chroma for each hue. It does not depend on the input palette.

## Command line

From the project root, with the virtual environment activated:

```bash
python -m src.main '#E74C3C' '#3498DB'
python -m src.main '#DF8071' '#63B376' '#819AE9' --tolerance 5
```

Output is JSON. Invalid input exits with code 2. `no_matching_pattern` and `cannot_classify` are analysis results, not input errors.

## Python API

```python
from src.main import analyze_harmony
from src.harmony_classifier import classify_harmony

result = analyze_harmony(
    ['#DF8071', '#63B376', '#819AE9'],
    tolerance_degrees=5,
)
assert result['harmony_type'] == 'triadic'

# Classify hue angles in degrees, not sector indices.
classify_harmony([0, 180])          # 'complementary'
classify_harmony([350, 20])         # 'analogous'
classify_harmony([30, 150, 270])    # 'triadic'
```

`analyze_harmony()` accepts two or three colors. Each color can be:

- A `#RGB` or `#RRGGBB` string.
- A tuple or list of three integer RGB channels from 0 to 255.

Alpha channels, CSS color names, and fractional RGB channels are rejected with `ValueError`.

| Result field | Contents |
| --- | --- |
| `input_colors` | Normalized `#RRGGBB` values in input order |
| `oklch` | L, C, H coordinates for each color |
| `hues` | Hue angles in degrees, or `None` |
| `sectors` | Display-only indices from 0 to 11, or `None` |
| `angular_gaps_degrees` | Clockwise gaps starting at the smallest hue, or `None` |
| `pattern_deviations_degrees` | Maximum gap error for each applicable pattern, or `None` |
| `tolerance_degrees` | Applied tolerance |
| `harmony_type` | `complementary`, `analogous`, `triadic`, `no_matching_pattern`, or `cannot_classify` |
| `matches_pattern` | Whether a supported pattern matched |

When hue is undefined, the result also includes `reason` and zero-based `undefined_color_indices`. Missing values are exported as JSON `null`.

## Installation options

```bash
python -m pip install .           # Core library and color-harmony CLI
python -m pip install '.[ui]'     # Include Streamlit
python -m pip install '.[dev]'    # Include Streamlit and pytest
```

## Code map

| File | Purpose |
| --- | --- |
| `src/main.py` | Analysis pipeline and CLI |
| `src/color_converter.py` | HEX/RGB validation and OKLCH conversion |
| `src/harmony_classifier.py` | Angular gaps, template errors, and classification |
| `src/hue_mapper.py` | Display-sector mapping |
| `src/hue_wheel.py` | SVG wheel and palette connections |
| `src/pattern_geometry.py` | Ideal template alignment for optional overlays |
| `app.py` | Streamlit interface |
| `assets/classification-flow.svg` | Processing diagram |

## Tests

```bash
python -m pytest -q
```

Tests cover tolerance boundaries, circular wraparound, rotation and permutation invariance, undefined hues, input validation, the CLI, wheel geometry, and Streamlit interactions.

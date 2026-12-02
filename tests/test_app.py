from pathlib import Path

from coloraide import Color
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")


def test_submit_and_reanalyze_neutral_palette():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()

    for picker, sector in zip(app.color_picker, [0, 4, 8]):
        color = Color("oklch", [0.65, 0.08, sector * 30 + 15])
        picker.set_value(color.convert("srgb").to_string(hex=True))

    app.button[0].click().run()

    assert not app.exception
    assert "Triadic" in app.success[0].value

    app.color_picker[0].set_value("#808080")
    app.button[0].click().run()

    assert not app.exception
    assert app.warning[0].value == "Cannot classify"


def test_default_palette_has_conclusion_and_named_patterns():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    app.button[0].click().run()

    assert not app.exception
    assert app.info[0].value == "No matching pattern"

    text = " ".join(element.value for element in app.markdown)

    assert "the analogous or triadic pattern" in text
    assert "Angular gaps around the wheel:" in text
    assert "±5°" in text
    assert "unevenly spaced" not in text
    assert "MVP" not in text
    assert "How classification works" in [expander.label for expander in app.expander]


def test_switch_modes_and_analyze_complementary_pair():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    app.button[0].click().run()
    app.radio(key="color_count").set_value(2).run()

    assert not app.exception
    assert len(app.color_picker) == 2
    assert len(app.session_state["analysis"]["input_colors"]) == 3
    assert app.info[0].value == "Choose your colors and click Analyze Harmony."

    for picker, sector in zip(app.color_picker, [0, 6]):
        color = Color("oklch", [0.65, 0.08, sector * 30 + 15])
        picker.set_value(color.convert("srgb").to_string(hex=True))

    app.button[0].click().run()

    assert not app.exception
    assert "Complementary" in app.success[0].value
    assert len(app.session_state["analysis"]["input_colors"]) == 2

    app.radio(key="color_count").set_value(3).run()

    assert len(app.color_picker) == 3
    assert not app.success


def test_screenshot_palette_displays_triadic_and_angular_evidence():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()

    for picker, color in zip(app.color_picker, ["#DF8071", "#63B376", "#819AE9"]):
        picker.set_value(color)

    app.button[0].click().run()

    assert not app.exception
    assert app.success[0].value == "Triadic"

    text = " ".join(element.value for element in app.markdown)

    assert "120.14°, 119.71°, 120.15°" in text
    assert "Triadic — maximum gap error: 0.29° (allowed: 5°)" in text


def test_tolerance_slider_rechecks_last_palette_without_resubmitting():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    colors = ["#DF8071", "#63B376", "#819AE9"]

    for picker, color in zip(app.color_picker, colors):
        picker.set_value(color)

    app.button[0].click().run()

    assert app.success[0].value == "Triadic"

    app.slider[0].set_value(0.1).run()

    assert not app.exception
    assert app.info[0].value == "No matching pattern"
    assert app.session_state["analysis"]["tolerance_degrees"] == 0.1
    assert app.session_state["analysis"]["input_colors"] == colors

    app.slider[0].set_value(0.3).run()

    assert not app.exception
    assert app.success[0].value == "Triadic"
    assert app.session_state["analysis"]["tolerance_degrees"] == 0.3

    text = " ".join(element.value for element in app.markdown)

    captions = " ".join(element.value for element in app.caption)

    assert "±0.3°" in captions
    assert "allowed: 0.3°" in text


def test_optional_explanations_do_not_change_classification():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    app.button[0].click().run()
    original_result = dict(app.session_state["analysis"])

    assert all(not toggle.value for toggle in app.toggle)
    assert not any("Closest pattern:" in item.value for item in app.markdown)


    for toggle in app.toggle:
        toggle.set_value(True)

    app.run()

    assert not app.exception
    assert app.info[0].value == "No matching pattern"
    assert app.session_state["analysis"] == original_result
    assert any("Closest pattern: Triadic" in item.value for item in app.markdown)
    assert app.selectbox[0].value is None

    app.selectbox[0].set_value("analogous").run()

    assert not app.exception
    assert app.session_state["analysis"] == original_result
    assert any("ideal Analogous pattern" in caption.value for caption in app.caption)

    for toggle in app.toggle:
        toggle.set_value(False)

    app.run()

    assert not app.exception
    assert not app.selectbox
    assert not any("Closest pattern:" in item.value for item in app.markdown)


def test_switching_color_models_rechecks_same_palette_and_preserves_options():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    colors = ["#FF0000", "#00FF00", "#0000FF"]

    for picker, color in zip(app.color_picker, colors):
        picker.set_value(color)

    app.button[0].click().run()

    assert app.info[0].value == "No matching pattern"

    for toggle in app.toggle:
        toggle.set_value(True)

    app.run()
    app.radio(key="color_model").set_value("hsl").run()

    assert not app.exception
    assert app.success[0].value == "Triadic"
    assert app.session_state["analysis"]["color_model"] == "hsl"
    assert app.session_state["analysis"]["input_colors"] == colors
    assert all(toggle.value for toggle in app.toggle)
    assert [picker.value.upper() for picker in app.color_picker] == colors

    text = " ".join(element.value for element in app.markdown)
    captions = " ".join(element.value for element in app.caption)

    assert "HSL Hue: 0.00°" in text
    assert "S: 100.0% · L: 50.0%" in captions
    assert "exact HSL hue angles" in captions
    assert "HSL saturation" in captions
    assert "OKLCH" not in captions

    app.radio(key="color_model").set_value("oklch").run()

    assert not app.exception
    assert app.info[0].value == "No matching pattern"
    assert app.session_state["analysis"]["input_colors"] == colors

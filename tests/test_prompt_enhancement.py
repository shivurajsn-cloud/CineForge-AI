import pytest
from prompt_enhancement import enhance_prompt, STYLE_SUFFIXES
from negative_prompt import build_negative_prompt, DEFAULT_NEGATIVE, PRESETS

def test_original_preserved():
    assert enhance_prompt("  a palace  ") == "  a palace  "
    assert build_negative_prompt() == DEFAULT_NEGATIVE
    assert build_negative_prompt(base="  custom  ") == "  custom  "

@pytest.mark.parametrize("style", ["realistic", "cinematic"])
def test_enhancement(style):
    result = enhance_prompt("A palace", style)
    assert result == "A palace, " + STYLE_SUFFIXES[style]
    assert enhance_prompt(result, style) == result

@pytest.mark.parametrize("style", ["realistic", "cinematic"])
def test_negative_presets(style):
    result = build_negative_prompt(style, "blurry, BLURRY, custom")
    terms = result.split(", ")
    assert terms[:2] == ["blurry", "custom"]
    assert set(PRESETS[style].split(", ")).issubset(terms)
    assert build_negative_prompt(style, result) == result

@pytest.mark.parametrize("prompt", ["", "   ", None, 123, "x" * 4001])
def test_invalid_positive(prompt):
    with pytest.raises(ValueError):
        enhance_prompt(prompt)

@pytest.mark.parametrize("style", ["unknown", None, []])
def test_invalid_style(style):
    with pytest.raises(ValueError):
        enhance_prompt("palace", style)
    with pytest.raises(ValueError):
        build_negative_prompt(style)

@pytest.mark.parametrize("base", [None, 123, "x" * 4001])
def test_invalid_negative(base):
    with pytest.raises(ValueError):
        build_negative_prompt(base=base)

def test_length_limits():
    assert len(enhance_prompt("x" * 4000)) == 4000
    assert len(build_negative_prompt(base="x" * 4000)) == 4000
    with pytest.raises(ValueError):
        enhance_prompt("x" * 4000, "realistic")
    with pytest.raises(ValueError):
        build_negative_prompt("realistic", "x" * 4000)

"""Optional negative prompt presets for supported video workflows."""

DEFAULT_NEGATIVE = "blurry, distorted, low quality"
PRESETS = {
    "original": "",
    "realistic": "flickering, unnatural motion, warped geometry, inconsistent textures, oversaturated colors, horizontal artifacts",
    "cinematic": "flickering, abrupt camera jumps, warped geometry, inconsistent lighting, horizontal artifacts",
}

def build_negative_prompt(style: str = "original", base: str = DEFAULT_NEGATIVE) -> str:
    if not isinstance(style, str) or style not in PRESETS:
        raise ValueError("Unknown negative prompt style")
    if not isinstance(base, str) or len(base) > 4000:
        raise ValueError("Invalid base negative prompt")
    if style == "original":
        return base
    terms = []
    seen = set()
    for term in (base + "," + PRESETS[style]).split(","):
        term = term.strip()
        if term and term.casefold() not in seen:
            seen.add(term.casefold())
            terms.append(term)
    result = ", ".join(terms)
    if len(result) > 4000:
        raise ValueError("Negative prompt exceeds 4000 characters")
    return result

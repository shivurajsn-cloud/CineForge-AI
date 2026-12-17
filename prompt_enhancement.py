"""Deterministic, opt-in prompt enhancement without external services."""

MAX_PROMPT_LENGTH = 4000
STYLE_SUFFIXES = {
    "original": "",
    "realistic": "photorealistic detail, natural lighting, physically plausible motion, coherent textures",
    "cinematic": "cinematic composition, natural lighting, coherent motion, smooth camera movement",
}

def enhance_prompt(prompt: str, style: str = "original") -> str:
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_LENGTH:
        raise ValueError("Prompt must contain 1 to 4000 characters")
    if not isinstance(style, str) or style not in STYLE_SUFFIXES:
        raise ValueError("Unknown enhancement style")
    suffix = STYLE_SUFFIXES[style]
    if not suffix:
        return prompt
    original = prompt.strip()
    if original.casefold().endswith(suffix.casefold()):
        return original
    result = original + ", " + suffix
    if len(result) > MAX_PROMPT_LENGTH:
        raise ValueError("Enhanced prompt exceeds 4000 characters")
    return result

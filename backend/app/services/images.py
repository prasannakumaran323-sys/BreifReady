import os
from urllib.parse import quote, urlencode


def build_image_result(prompt: str, width: int = 1024, height: int = 640) -> dict:
    """
    Build a Pollinations.ai image generation URL using the unified gen.pollinations.ai API.
    Supports optional POLLINATIONS_API_KEY and POLLINATIONS_IMAGE_MODEL env vars.
    """
    clean_prompt = " ".join(prompt.strip().split())
    encoded = quote(clean_prompt, safe="")
    model = os.getenv("POLLINATIONS_IMAGE_MODEL", "flux").strip() or "flux"
    api_key = os.getenv("POLLINATIONS_API_KEY", "").strip()
    params = {"width": width, "height": height, "model": model, "nologo": "true"}
    url = f"https://gen.pollinations.ai/image/{encoded}?{urlencode(params)}"
    provider = "POLLINATIONS_GEN"
    return {
        "prompt": clean_prompt,
        "image_url": url,
        "provider": provider,
        "model": model,
        "pollinations_key_configured": bool(api_key),
    }

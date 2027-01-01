import os
from urllib.parse import quote


def build_image_result(prompt: str, width: int = 1024, height: int = 640) -> dict:
    """
    Build a free AI image generation URL using Pollinations.ai (zero API key required).
    If Cloudflare Workers AI credentials are configured, reports them as available.
    """
    clean_prompt = " ".join(prompt.strip().split())
    encoded = quote(clean_prompt, safe="")
    url = f"https://image.pollinations.ai/prompt/{encoded}?width={width}&height={height}&nologo=true"
    provider = "POLLINATIONS_FREE"
    cf_ready = bool(os.getenv("CF_ACCOUNT_ID", "").strip() and os.getenv("CF_API_TOKEN", "").strip())
    return {
        "prompt": clean_prompt,
        "image_url": url,
        "provider": provider,
        "cloudflare_configured": cf_ready,
    }

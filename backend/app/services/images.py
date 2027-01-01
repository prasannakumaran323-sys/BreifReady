import base64
import os
import httpx

MODEL_ID = "@cf/black-forest-labs/flux-1-schnell"


def generate_cloudflare_image(prompt: str, steps: int = 4) -> dict:
    """
    Generate an image via Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell).
    Reads CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN from backend environment only.
    Returns a data URL containing the generated JPEG image bytes.
    """
    clean_prompt = " ".join(prompt.strip().split())
    if len(clean_prompt) < 5:
        raise ValueError("Please enter a more detailed image prompt (at least 5 characters).")

    account_id = (os.getenv("CLOUDFLARE_ACCOUNT_ID") or os.getenv("CF_ACCOUNT_ID") or "").strip()
    api_token = (os.getenv("CLOUDFLARE_API_TOKEN") or os.getenv("CF_API_TOKEN") or "").strip()

    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare Workers AI is not configured. Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in backend environment variables."
        )

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{MODEL_ID}"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload = {"prompt": clean_prompt, "steps": steps}

    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        raise RuntimeError("Cloudflare Workers AI request timed out. Please try again.") from exc
    except httpx.RequestError as exc:
        raise RuntimeError("Could not reach Cloudflare Workers AI service.") from exc

    if resp.status_code == 401 or resp.status_code == 403:
        raise RuntimeError("Cloudflare authentication failed. Verify CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN permissions.")
    if resp.status_code == 429:
        raise RuntimeError("Cloudflare Workers AI rate limit or daily free neuron quota reached. Please try again later.")
    if resp.status_code >= 400:
        msg = "Cloudflare Workers AI returned an error."
        try:
            body = resp.json()
            errors = body.get("errors") or []
            if errors and isinstance(errors, list) and errors[0].get("message"):
                msg = errors[0]["message"]
        except Exception:
            pass
        raise RuntimeError(f"Image generation failed ({resp.status_code}): {msg}")

    content_type = resp.headers.get("content-type", "")
    image_b64 = None
    mime = "image/jpeg"

    if "application/json" in content_type:
        data = resp.json()
        result = data.get("result") or {}
        image_b64 = result.get("image")
        if not image_b64:
            raise RuntimeError("Cloudflare Workers AI returned JSON without image data.")
    elif content_type.startswith("image/"):
        mime = content_type.split(";")[0].strip()
        image_b64 = base64.b64encode(resp.content).decode("ascii")
    else:
        raise RuntimeError(f"Unexpected response type from Cloudflare Workers AI: {content_type or 'unknown'}")

    return {
        "prompt": clean_prompt,
        "image_url": f"data:{mime};base64,{image_b64}",
        "provider": "CLOUDFLARE_FLUX_1_SCHNELL",
        "model": MODEL_ID,
    }

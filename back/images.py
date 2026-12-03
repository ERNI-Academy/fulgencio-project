"""Image-to-image requests through the configured external LiteLLM gateway."""

import base64
import io
from typing import Any
import httpx
from PIL import Image, UnidentifiedImageError
from settings import (
    LITELLM_IMAGE_API_BASE,
    LITELLM_IMAGE_API_KEY,
    LITELLM_IMAGE_MODEL,
    IMAGE_GENERATION_PROMPT,
)


def get_litellm_image_edits_endpoint() -> str:
    """Build the LiteLLM OpenAI-compatible image edits URL from its base URL."""
    if not LITELLM_IMAGE_API_BASE:
        return ""
    base_url = LITELLM_IMAGE_API_BASE
    if base_url.endswith("/v1"):
        return f"{base_url}/images/edits"
    return f"{base_url}/v1/images/edits"


def is_image_generation_configured() -> bool:
    """Whether the LiteLLM image gateway URL, virtual key, and model are set."""
    return bool(
        get_litellm_image_edits_endpoint()
        and LITELLM_IMAGE_API_KEY
        and LITELLM_IMAGE_MODEL
    )


def extract_base64_payload(image_data: str) -> str:
    """
    Admite data URL o base64 directo y devuelve solo el payload base64.
    """
    if not image_data:
        return ""
    marker = "base64,"
    if marker in image_data:
        return image_data.split(marker, 1)[1].strip()
    return image_data.strip()


def parse_generated_base64_list(response: Any) -> list[str]:
    """Extrae y deduplica los ``b64_json`` de una respuesta de imágenes."""
    data = getattr(response, "data", None)
    if data is None and isinstance(response, dict):
        data = response.get("data")

    results: list[str] = []
    if isinstance(data, list):
        for item in data:
            b64_json = getattr(item, "b64_json", None)
            if b64_json is None and isinstance(item, dict):
                b64_json = item.get("b64_json")
            if isinstance(b64_json, str) and b64_json.strip():
                results.append(b64_json.strip())

    return list(dict.fromkeys(results))


def call_image_generation_sync(photo_base64_or_data_url: str) -> list[str]:
    """
    Edit an uploaded photo through the LiteLLM OpenAI-compatible images API.
    """
    if not is_image_generation_configured():
        raise RuntimeError("LiteLLM para imágenes no está configurado")

    raw_base64 = extract_base64_payload(photo_base64_or_data_url)
    if not raw_base64:
        raise RuntimeError("Foto base64 vacía")

    try:
        image_bytes = base64.b64decode(raw_base64, validate=True)
    except Exception as err:
        raise RuntimeError(f"Base64 de foto inválido: {err}") from err

    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            canvas = Image.new("RGB", source.size, "white")
            rgba = source.convert("RGBA")
            canvas.paste(rgba, mask=rgba.getchannel("A"))
            output = io.BytesIO()
            canvas.save(output, format="JPEG", quality=95)
            image_bytes = output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("La foto debe ser una imagen válida") from exc

    try:
        with httpx.Client(timeout=httpx.Timeout(180.0)) as client:
            response = client.post(
                get_litellm_image_edits_endpoint(),
                headers={"Authorization": f"Bearer {LITELLM_IMAGE_API_KEY}"},
                data={
                    "model": LITELLM_IMAGE_MODEL,
                    "prompt": IMAGE_GENERATION_PROMPT,
                    "n": "1",
                },
                files={
                    "image": (
                        "image_to_edit.jpg",
                        image_bytes,
                        "image/jpeg",
                    )
                },
            )
            response.raise_for_status()
            response_payload = response.json()
    except httpx.HTTPStatusError as err:
        status_code = err.response.status_code
        raise RuntimeError(
            f"El servicio de imágenes rechazó la petición (HTTP {status_code})"
        ) from err
    except httpx.HTTPError as err:
        raise RuntimeError(
            f"No se pudo conectar con LiteLLM para generar la caricatura ({type(err).__name__})"
        ) from err
    except ValueError as err:
        raise RuntimeError("LiteLLM devolvió una respuesta JSON no válida") from err

    generated_base64_list = parse_generated_base64_list(response_payload)
    if generated_base64_list:
        print(
            f"Caricaturas generadas correctamente. Cantidad: {len(generated_base64_list)}"
        )
        return generated_base64_list

    raise RuntimeError("LiteLLM devolvió una respuesta de imagen sin b64_json")

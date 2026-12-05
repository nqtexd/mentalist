import base64
import os
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .science import ANSWERS


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    answer: Literal["MATCH", "MISMATCH", "UNREADABLE"]
    evidence: str = Field(min_length=1)
    confidence: float | None = Field(default=None, ge=0, le=1)


SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "enum": ANSWERS},
        "evidence": {"type": "string"},
        "confidence": {"type": ["number", "null"]},
    },
    "required": ["answer", "evidence", "confidence"],
    "additionalProperties": False,
}
CONTRACT = " Compare only the requested visible information. Return JSON with answer (MATCH, MISMATCH or UNREADABLE), short visible evidence, and self-reported confidence from 0 to 1 or null."


def models():
    out = []
    for provider in ("openai", "gemini", "groq"):
        prefix = provider.upper()
        model = os.getenv(prefix + "_VISION_MODEL", "")
        key = bool(os.getenv(prefix + "_API_KEY"))
        out.append(
            dict(
                provider=provider,
                model=model,
                credential=key,
                configured=bool(key and model),
                input="PNG + text",
            )
        )
    return out


async def predict(provider, model, image: bytes, question: str, config):
    prompt = question + CONTRACT
    opts = {"temperature": config.temperature} if config.temperature is not None else {}
    if provider == "groq":
        from openai import AsyncOpenAI

        async with AsyncOpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=os.environ["GROQ_API_KEY"],
            timeout=config.timeout,
            max_retries=0,
        ) as client:
            uri = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
            result = await client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": uri}},
                        ],
                    }
                ],
                response_format={"type": "json_object"},
                max_completion_tokens=config.tokens,
                **opts,
            )
            return result.choices[0].message.content or ""
    if provider == "openai":
        from openai import AsyncOpenAI

        async with AsyncOpenAI(
            api_key=os.environ["OPENAI_API_KEY"], timeout=config.timeout, max_retries=0
        ) as client:
            uri = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
            response = await client.responses.create(
                model=model,
                store=False,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                            {"type": "input_image", "image_url": uri, "detail": "high"},
                        ],
                    }
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "decision",
                        "strict": True,
                        "schema": SCHEMA,
                    }
                },
                max_output_tokens=config.tokens,
                **opts,
            )
            return response.output_text
    from google import genai
    from google.genai import types

    http = types.HttpOptions(
        timeout=config.timeout * 1000, retry_options=types.HttpRetryOptions(attempts=1)
    )
    async with genai.Client(
        api_key=os.environ["GEMINI_API_KEY"], http_options=http
    ).aio as client:
        response = await client.models.generate_content(
            model=model,
            contents=[prompt, types.Part.from_bytes(data=image, mime_type="image/png")],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=SCHEMA,
                max_output_tokens=config.tokens,
                **opts,
            ),
        )
        return response.text or ""


def error_type(exc):
    code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if (
        isinstance(exc, TimeoutError)
        or "timeout" in type(exc).__name__.lower()
        or code in (408, 504)
    ):
        return "timeout"
    if code in (401, 403):
        return "authentication"
    if code == 429:
        return "rate limit"
    if code in (500, 502, 503):
        return "service unavailable"
    return "provider error"

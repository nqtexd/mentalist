import asyncio
import json
import logging
from time import monotonic
from typing import Literal
from pydantic import BaseModel, Field, ValidationError
from . import providers, store
from .metrics import score

log = logging.getLogger(__name__)


class Experiment(BaseModel):
    name: str = Field(default="Vision experiment", min_length=1, max_length=100)
    dataset: str
    provider: Literal["openai", "gemini", "groq"]
    count: int = Field(default=5, ge=1, le=400)
    timeout: int = Field(default=45, ge=5, le=180)
    retries: int = Field(default=0, ge=0, le=3)
    concurrency: int = Field(default=1, ge=1, le=4)
    tokens: int = Field(default=512, ge=64, le=4096)
    temperature: float | None = Field(default=None, ge=0, le=2)


async def evaluate(ident, model, cases, config):
    pending = iter(cases)

    def active():
        return (
            store.rows("select status from runs where id=?", (ident,))[0][0]
            == "running"
        )

    async def consume():
        for c in pending:
            if not active():
                return
            start = monotonic()
            raw, error, decision = None, None, None
            attempts = 0
            for attempt in range(config.retries + 1):
                if not active():
                    return
                attempts += 1
                try:
                    raw = await asyncio.wait_for(
                        providers.predict(
                            config.provider,
                            model,
                            store.image_bytes(c),
                            c["question"],
                            config,
                        ),
                        config.timeout,
                    )
                    error = None
                    break
                except Exception as exc:
                    error = providers.error_type(exc)
                    # Ambiguous timeouts may already have incurred a charge.
                    if (
                        error not in ("rate limit", "service unavailable")
                        or attempt == config.retries
                    ):
                        break
                    await asyncio.sleep(2**attempt)
            outcome = "provider error"
            if error is None:
                try:
                    decision = providers.Decision.model_validate_json(raw)
                    outcome = score(c["expected"], decision.answer)
                except ValidationError:
                    outcome = "invalid response"
            record = {
                k: c[k]
                for k in (
                    "id",
                    "dataset",
                    "expected",
                    "category",
                    "difficulty",
                    "pair",
                    "pair_kind",
                    "transforms",
                    "local_id",
                    "question",
                    "rationale",
                    "change",
                )
            }
            record.update(
                run=ident,
                model=model,
                answer=decision.answer if decision else None,
                evidence=decision.evidence if decision else None,
                confidence=decision.confidence if decision else None,
                raw=raw,
                error=error,
                outcome=outcome,
                latency=round(monotonic() - start, 3),
                attempts=attempts,
            )
            with store.db() as conn:
                conn.execute(
                    "insert into results(run,item,meta) values(?,?,?)",
                    (ident, c["id"], json.dumps(record)),
                )

    status = "interrupted"
    try:
        async with asyncio.TaskGroup() as group:
            for _ in range(config.concurrency):
                group.create_task(consume())
        status = "completed" if active() else "cancelled"
    except Exception:
        log.exception("Worker interrupted for run %s", ident)
    finally:
        with store.db() as conn:
            conn.execute(
                "update runs set status=?,finished=? where id=?",
                (status, store.now(), ident),
            )

"""Background work: in-process asyncio tasks behind concurrency limits.

Tasks live in this process only, so a restart loses them; `reconcile` cleans
up after that on startup.
"""

import asyncio

from app.core.settings import settings

# Scout and research share one limit.
RESEARCH_SEMAPHORE = asyncio.Semaphore(settings.research_concurrency)
# Synthesis is one short LLM call, so it gets its own limit instead of queueing
# behind long research jobs: a draft can be written while other stories research.
SYNTHESIS_SEMAPHORE = asyncio.Semaphore(settings.synthesis_concurrency)

_background_tasks: set[asyncio.Task] = set()
# Keys of tasks that are queued or running, so the same job is not started twice.
_active_keys: set[str] = set()


async def _bounded(coro, semaphore):
    async with semaphore:
        return await coro


def is_active(key: str) -> bool:
    """True while a task with this key is queued or still running (including its
    final database writes), in this process."""
    return key in _active_keys


def enqueue(
    coro, semaphore: asyncio.Semaphore | None = None, key: str | None = None
) -> asyncio.Task | None:
    """Schedule a coroutine on the running loop behind a concurrency semaphore
    (the shared scout/research one unless another is given).

    With a `key`, a second call while a task with that key is still queued or
    running does nothing and returns None. This only knows about this process.
    """
    if key is not None:
        if key in _active_keys:
            coro.close()  # never awaited; closing it avoids a warning

            return None

        _active_keys.add(key)

    task = asyncio.create_task(_bounded(coro, semaphore or RESEARCH_SEMAPHORE))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    if key is not None:
        task.add_done_callback(lambda _task: _active_keys.discard(key))

    return task


async def run_in_thread(fn, *args):
    """Run a synchronous callable in the default thread pool."""
    loop = asyncio.get_running_loop()

    return await loop.run_in_executor(None, fn, *args)

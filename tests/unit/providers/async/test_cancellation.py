"""Cancellation of asynchronous provider injections."""

from asyncio import CancelledError, Event, get_running_loop, wait_for

import pytest

from dependency_injector import providers


@pytest.mark.asyncio
@pytest.mark.parametrize("injection", ["args", "kwargs", "attributes"])
async def test_cancelling_result_cancels_pending_injection(injection):
    started = Event()
    stopped = Event()

    async def dependency():
        started.set()

        try:
            await Event().wait()
        finally:
            stopped.set()

    class Foo:
        def __init__(self, *_, **__): ...

    dependency_provider = providers.Coroutine(dependency)
    provider = providers.Factory(Foo)

    match injection:
        case "args":
            provider.add_args(dependency_provider)
        case "kwargs":
            provider.add_kwargs(value=dependency_provider)
        case "attributes":
            provider.add_attributes(value=dependency_provider)

    result = provider()

    await started.wait()

    result.cancel()

    with pytest.raises(CancelledError):
        await result

    await wait_for(stopped.wait(), 0.2)


@pytest.mark.asyncio
async def test_cancelled_injection_cancels_result():
    dependency = get_running_loop().create_future()
    provider = providers.List(providers.Object(dependency))
    result = provider()
    dependency.cancel()

    with pytest.raises(CancelledError):
        await wait_for(result, 0.2)

    assert result.cancelled()


@pytest.mark.asyncio
async def test_cancelling_result_cancels_async_call_after_injection():
    started = Event()
    stopped = Event()

    async def foo(value):
        started.set()

        try:
            await Event().wait()
        finally:
            stopped.set()

    async def dependency():
        return 1

    result = providers.Factory(foo, providers.Coroutine(dependency))()

    await started.wait()

    result.cancel()

    with pytest.raises(CancelledError):
        await result

    await wait_for(stopped.wait(), 0.2)

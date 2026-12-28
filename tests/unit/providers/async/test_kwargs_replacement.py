"""Tests for replacing keyword injections."""

from pytest import mark

from dependency_injector import providers


@mark.parametrize("provider_cls", [providers.Factory, providers.Singleton])
def test_add_attributes_replaces_sync_injection(provider_cls):
    calls = []

    class Service:
        pass

    original = providers.Callable(lambda: calls.append(...))
    provider = provider_cls(Service)

    provider.add_attributes(value=original, other=2)

    assert provider.add_attributes(value=20) is provider

    result = provider()

    assert result.value == 20
    assert result.other == 2
    assert provider.attributes == {"value": 20, "other": 2}
    assert calls == []


@mark.asyncio
@mark.parametrize("provider_cls", [providers.Factory, providers.Singleton])
async def test_add_attributes_replaces_async_injection(provider_cls):
    calls = []

    class Service:
        pass

    async def original():
        calls.append(...)

        return 1

    async def other():
        return 2

    provider = provider_cls(Service)

    provider.add_attributes(
        value=providers.Callable(original),
        other=providers.Callable(other),
    )
    provider.add_attributes(value=20)

    result = await provider()

    assert result.value == 20
    assert result.other == 2
    assert calls == []


def test_add_kwargs_replaces_dependency():
    calls = []
    original = providers.Callable(lambda: calls.append(...))
    provider = providers.Callable(dict, value=original, other=2)

    provider.add_kwargs(value=20)

    assert provider() == {"value": 20, "other": 2}
    assert calls == []


@mark.asyncio
@mark.parametrize(
    "provider_cls",
    [providers.Callable, providers.Factory, providers.Singleton],
)
@mark.parametrize(
    ["call_kwargs", "expected"],
    [({}, 20), ({"extra": 3}, 20), ({"value": 30}, 30)],
)
async def test_add_kwargs_replaces_async_dependency(
    provider_cls, call_kwargs, expected
):
    calls = []

    async def original():
        calls.append("original")

        return 1

    async def other():
        return 2

    provider = provider_cls(
        dict,
        value=providers.Callable(original),
        other=providers.Callable(other),
    )
    provider.add_kwargs(value=20)

    result = await provider(**call_kwargs)

    assert result["value"] == expected
    assert result["other"] == 2

    if "extra" in call_kwargs:
        assert result["extra"] == 3

    assert calls == []


@mark.asyncio
@mark.parametrize(
    "provider_cls",
    [providers.Dict, providers.Resource, providers.ContextLocalResource],
)
@mark.parametrize("call_kwargs", [{}, {"extra": 3}, {"value": 30}])
async def test_add_kwargs_replaces_async_injection(provider_cls, call_kwargs):
    calls = []

    async def original():
        calls.append(True)

        return 1

    async def other():
        return 2

    if provider_cls is providers.Dict:
        provider = provider_cls(
            value=providers.Resource(original),
            other=providers.Resource(other),
        )
    else:
        provider = provider_cls(
            dict,
            value=providers.Resource(original),
            other=providers.Resource(other),
        )

    provider.add_kwargs(value=20)

    result = await provider(**call_kwargs)

    assert result == {"value": call_kwargs.get("value", 20), "other": 2, **call_kwargs}
    assert calls == []


@mark.asyncio
@mark.parametrize("method", ["add_kwargs", "set_kwargs"])
@mark.parametrize("call_kwargs", [{}, {"extra": 3}])
async def test_dict_overlapping_mapping_and_keyword_injections(method, call_kwargs):
    calls = []

    async def original():
        calls.append(...)

        return 1

    async def other():
        return 2

    provider = providers.Dict(other=providers.Resource(other))

    getattr(provider, method)(
        {
            "value": providers.Resource(original),
            "other": providers.Resource(other),
        },
        value=20,
    )

    assert await provider(**call_kwargs) == {"value": 20, "other": 2, **call_kwargs}
    assert calls == []


@mark.asyncio
async def test_singleton_replacing_only_async_resource_with_async_mode_enabled():
    calls = []

    async def original():
        calls.append(...)

        return 1

    provider = providers.Singleton(dict, value=providers.Resource(original))

    provider.add_kwargs(value=20)
    provider.enable_async_mode()

    assert await provider.async_() == {"value": 20}
    assert calls == []


def test_singleton_replacing_only_async_resource_defaults_to_sync_mode():
    async def original():
        return 1

    provider = providers.Singleton(dict, value=providers.Resource(original))

    provider.add_kwargs(value=20)

    assert provider.async_() == {"value": 20}
    assert provider.is_async_mode_disabled()

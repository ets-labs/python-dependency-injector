"""Tests for compatibility of @inject-patched functions with asyncio and inspect module checks."""

import asyncio
import inspect
import sys

from pytest import mark

from dependency_injector.wiring import inject


def test_isfunction():
    @inject
    def foo(): ...

    assert inspect.isfunction(foo)


@mark.skipif(sys.version_info > (3, 15), reason="requires Python<3.16")
@mark.filterwarnings("ignore::DeprecationWarning")
def test_asyncio_iscoroutinefunction():
    @inject
    async def foo():
        ...

    assert asyncio.iscoroutinefunction(foo)


@mark.skipif(sys.version_info < (3, 12), reason="requires Python>=3.12")
def test_inspect_iscoroutinefunction():
    @inject
    async def foo():
        ...

    assert inspect.iscoroutinefunction(foo)

from httpx import ASGITransport, AsyncClient
from pytest import mark
from pytest_asyncio import fixture as aio_fixture

# Runtime import to avoid syntax errors in samples on Python < 3.5 and reach top-dir
import os

_SAMPLES_DIR = os.path.abspath(
    os.path.sep.join(
        (
            os.path.dirname(__file__),
            "../samples/",
        )
    ),
)
import sys

sys.path.append(_SAMPLES_DIR)


from wiringfastapi import web


@aio_fixture
async def async_client():
    client = AsyncClient(transport=ASGITransport(app=web.app), base_url="http://test")
    yield client
    await client.aclose()


@mark.asyncio
async def test_depends_marker_injection(async_client: AsyncClient):
    class ServiceMock:
        async def process(self):
            return "Foo"

    with web.container.service.override(ServiceMock()):
        response = await async_client.get("/")

    assert response.status_code == 200
    assert response.json() == {"result": "Foo"}


@mark.asyncio
async def test_depends_with_annotated(async_client: AsyncClient):
    class ServiceMock:
        async def process(self):
            return "Foo"

    with web.container.service.override(ServiceMock()):
        response = await async_client.get("/annotated")

    assert response.status_code == 200
    assert response.json() == {"result": "Foo"}


@mark.asyncio
async def test_depends_injection(async_client: AsyncClient):
    response = await async_client.get("/auth", auth=("john_smith", "secret"))
    assert response.status_code == 200
    assert response.json() == {"username": "john_smith", "password": "secret"}


@mark.asyncio
@mark.parametrize("path", ["/future-annotated", "/future-annotated-alias"])
async def test_depends_with_future_annotations(async_client: AsyncClient, path: str):
    class ServiceMock:
        async def process(self):
            return "Future"

    with web.container.service.override(ServiceMock()):
        response = await async_client.get(path)

    assert response.status_code == 200
    assert response.json() == {"result": "Future"}


def test_future_annotations_do_not_resolve_return_type():
    from wiringfastapi.future_annotations import unresolved_return_type

    assert isinstance(unresolved_return_type(), web.Service)


def test_unresolved_parameter_preserves_other_injections():
    from wiringfastapi.future_annotations import unrelated_forward_reference

    assert isinstance(unrelated_forward_reference(object()), web.Service)


def test_annotated_without_marker_uses_default():
    from wiringfastapi.future_annotations import annotated_with_default

    assert isinstance(annotated_with_default(), web.Service)

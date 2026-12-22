"""Test module for wiring."""

from decimal import Decimal
from functools import partialmethod, singledispatchmethod
from typing import Callable

from dependency_injector.wiring import (
    Provide,
    Provider,
    as_,
    as_float,
    as_int,
    inject,
    invariant,
    provided,
    required,
)

from .container import Container
from .service import Service

service: Service = Provide["service"]
service_provider: Callable[..., Service] = Provider["service"]
undefined: Callable = Provide["undefined"]


class TestClass:

    service: Service = Provide["service"]
    service_provider: Callable[..., Service] = Provider["service"]
    undefined: Callable = Provide["undefined"]

    @inject
    def __init__(self, service: Service = Provide["service"]):
        self.service = service

    def method(self, service: Service = Provide["service"], return_service: bool = True):
        if return_service:
            return service
        return None

    partial_method = partialmethod(method, return_service=False)

    @classmethod
    def class_method(cls, service: Service = Provide["service"]):
        return service

    @staticmethod
    def static_method(service: Service = Provide["service"]):
        return service

    @singledispatchmethod
    @classmethod
    def single_dispatch_method(cls, param: object, service: Service = Provide["service"]):
        print("single_dispatch_method")
        return param, service


@inject
def test_function(service: Service = Provide["service"]):
    return service


@inject
def test_function_provider(
    service_provider: Callable[..., Service] = Provider["service"],
):
    service = service_provider()
    return service


@inject
def test_config_value(
    value_int: int = Provide["config.a.b.c", as_int()],
    value_float: float = Provide["config.a.b.c", as_float()],
    value_str: str = Provide["config.a.b.c", as_(str)],
    value_decimal: Decimal = Provide["config.a.b.c", as_(Decimal)],
    value_required: str = Provide["config.a.b.c", required()],
    value_required_int: int = Provide["config.a.b.c", required().as_int()],
    value_required_float: float = Provide["config.a.b.c", required().as_float()],
    value_required_str: str = Provide["config.a.b.c", required().as_(str)],
    value_required_decimal: str = Provide["config.a.b.c", required().as_(Decimal)],
):
    return (
        value_int,
        value_float,
        value_str,
        value_decimal,
        value_required,
        value_required_int,
        value_required_float,
        value_required_str,
        value_required_decimal,
    )


@inject
def test_config_value_required_undefined(
    value_required: int = Provide["config.a.b.c", required()],
):
    return value_required


@inject
def test_provide_provider(
    service_provider: Callable[..., Service] = Provide["service.provider"],
):
    service = service_provider()
    return service


@inject
def test_provider_provider(
    service_provider: Callable[..., Service] = Provider["service.provider"],
):
    service = service_provider()
    return service


@inject
def test_provided_instance(
    some_value: int = Provide["service", provided().foo["bar"].call()]
):
    return some_value


@inject
def test_provided_instance_call_with_args(
    some_value: int = Provide[
        "service_with_callable",
        provided().method_with_args.call(1, 2),
    ],
):
    return some_value


@inject
def test_provided_instance_call_with_kwargs(
    some_value: dict = Provide[
        "service_with_callable",
        provided().method_with_kwargs.call(a=1, b=2),
    ],
):
    return some_value


@inject
def test_provided_instance_call_with_args_and_kwargs(
    some_value: dict = Provide[
        "service_with_callable", provided().foo.process.call(1, 2, key="value")
    ]
):
    return some_value


@inject
def test_subcontainer_provider(some_value: int = Provide["sub.int_object"]):
    return some_value


@inject
def test_config_invariant(
    some_value: int = Provide["config.option", invariant("config.switch")]
):
    return some_value


@inject
def test_provide_from_different_containers(
    service: Service = Provide["service"],
    some_value: int = Provide["int_object"],
):
    return service, some_value


class ClassDecorator:
    def __init__(self, fn):
        self._fn = fn

    def __call__(self, *args, **kwargs):
        return self._fn(*args, **kwargs)


@ClassDecorator
@inject
def test_class_decorator(service: Service = Provide["service"]):
    return service


def test_container(container: Container = Provide["<container>"]):
    return container.service()

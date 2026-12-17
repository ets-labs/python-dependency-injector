"""Test module for wiring."""

from decimal import Decimal
from functools import partialmethod, singledispatchmethod
from typing import Callable

from dependency_injector import providers
from dependency_injector.wiring import Provide, Provider, inject

from .container import Container, SubContainer
from .service import Service

service: Service = Provide[Container.service]
service_provider: Callable[..., Service] = Provider[Container.service]
undefined: Callable = Provide[providers.Provider()]


class TestClass:

    service: Service = Provide[Container.service]
    service_provider: Callable[..., Service] = Provider[Container.service]
    undefined: Callable = Provide[providers.Provider()]

    @inject
    def __init__(self, service: Service = Provide[Container.service]):
        self.service = service

    def method(self, service: Service = Provide["service"], return_service: bool = True):
        if return_service:
            return service
        return None

    partial_method = partialmethod(method, return_service=False)

    @inject
    def method(self, service: Service = Provide[Container.service]):
        return service

    @classmethod
    @inject
    def class_method(cls, service: Service = Provide[Container.service]):
        return service

    @staticmethod
    @inject
    def static_method(service: Service = Provide[Container.service]):
        return service

    @singledispatchmethod
    @classmethod
    def single_dispatch_method(cls, param: object, service: Service = Provide["service"]):
        print("single_dispatch_method")
        return param, service


@inject
def test_function(service: Service = Provide[Container.service]):
    return service


@inject
def test_function_provider(service_provider: Callable[..., Service] = Provider[Container.service]):
    service = service_provider()
    return service


@inject
def test_config_value(
        value_int: int = Provide[Container.config.a.b.c.as_int()],
        value_float: float = Provide[Container.config.a.b.c.as_float()],
        value_str: str = Provide[Container.config.a.b.c.as_(str)],
        value_decimal: Decimal = Provide[Container.config.a.b.c.as_(Decimal)],
        value_required: str = Provide[Container.config.a.b.c.required()],
        value_required_int: int = Provide[Container.config.a.b.c.required().as_int()],
        value_required_float: float = Provide[Container.config.a.b.c.required().as_float()],
        value_required_str: str = Provide[Container.config.a.b.c.required().as_(str)],
        value_required_decimal: str = Provide[Container.config.a.b.c.required().as_(Decimal)],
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
        value_required: int = Provide[Container.config.a.b.c.required()],
):
    return value_required


@inject
def test_provide_provider(service_provider: Callable[..., Service] = Provide[Container.service.provider]):
    service = service_provider()
    return service


@inject
def test_provider_provider(service_provider: Callable[..., Service] = Provider[Container.service.provider]):
    service = service_provider()
    return service


@inject
def test_provided_instance(some_value: int = Provide[Container.service.provided.foo["bar"].call()]):
    return some_value


@inject
def test_provided_instance_call_with_args(
        some_value: int = Provide[Container.service_with_callable.provided.method_with_args.call(1, 2)]
):
    return some_value


@inject
def test_provided_instance_call_with_kwargs(
        some_value: dict = Provide[Container.service_with_callable.provided.method_with_kwargs.call(a=1, b=2)]
):
    return some_value


@inject
def test_provided_instance_call_with_args_and_kwargs(
        some_value: dict = Provide[Container.service_with_callable.provided.foo.process.call(1, 2, key="value")]
):
    return some_value


@inject
def test_subcontainer_provider(some_value: int = Provide[Container.sub.int_object]):
    return some_value


@inject
def test_config_invariant(some_value: int = Provide[Container.config.option[Container.config.switch]]):
    return some_value


@inject
def test_provide_from_different_containers(
        service: Service = Provide[Container.service],
        some_value: int = Provide[SubContainer.int_object],
):
    return service, some_value


class ClassDecorator:
    def __init__(self, fn):
        self._fn = fn

    def __call__(self, *args, **kwargs):
        return self._fn(*args, **kwargs)


@ClassDecorator
@inject
def test_class_decorator(service: Service = Provide[Container.service]):
    return service


def test_container(container: Container = Provide[Container]):
    return container.service()

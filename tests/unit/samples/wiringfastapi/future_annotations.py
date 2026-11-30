from __future__ import annotations

from typing_extensions import Annotated

from fastapi import APIRouter, Depends
from dependency_injector.wiring import Provide, inject

from wiringfastapi.web import Container, Service


router = APIRouter()
ServiceDependency = Annotated[Service, Depends(Provide[Container.service])]


@router.get("/future-annotated")
@inject
async def future_annotated(service: Annotated[Service, Depends(Provide[Container.service])]):
    return {"result": await service.process()}


@router.get("/future-annotated-alias")
@inject
async def future_annotated_alias(service: ServiceDependency):
    return {"result": await service.process()}


@inject
def unresolved_return_type(service: ServiceDependency) -> NotImported:
    return service


@inject
def unrelated_forward_reference(other: NotImported, service: ServiceDependency):
    return service


@inject
def annotated_with_default(service: Annotated[Service, "metadata"] = Provide[Container.service]):
    return service

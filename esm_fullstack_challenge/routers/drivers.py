from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

from esm_fullstack_challenge.models import AutoGenModels
from esm_fullstack_challenge.routers.utils import  (
    get_route_list_function,
    get_route_id_function,
    get_route_create_function,
    get_route_update_function,
    get_route_delete_function,
)


drivers_router = APIRouter()

table_model = AutoGenModels['drivers']


class DriverCreateInput(BaseModel):
    driver_ref: str
    number: str
    code: str
    forename: str
    surname: str
    dob: str
    nationality: str
    url: str


# Route to get a list of drivers
get_drivers = get_route_list_function('drivers', table_model)
drivers_router.add_api_route(
    '', get_drivers,
    methods=["GET"], response_model=List[table_model],
)

# Route to get driver by id
get_driver = get_route_id_function('drivers', table_model)
drivers_router.add_api_route(
    '/{id}', get_driver,
    methods=["GET"], response_model=table_model,
)

# Route to create a new driver
create_driver = get_route_create_function('drivers', table_model, DriverCreateInput)
drivers_router.add_api_route(
    '', create_driver,
    methods=["POST"], response_model=table_model, status_code=201,
)

# Route to update a driver
update_driver = get_route_update_function('drivers', table_model, DriverCreateInput)
drivers_router.add_api_route(
    '/{id}', update_driver,
    methods=["PUT"], response_model=table_model,
)

# Route to delete a driver
delete_driver = get_route_delete_function('drivers', table_model)
drivers_router.add_api_route(
    '/{id}', delete_driver,
    methods=["DELETE"], response_model=table_model,
)

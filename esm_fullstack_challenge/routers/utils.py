import sqlite3
from functools import lru_cache
from typing import Callable, List

import pandas as pd
from fastapi import (
    Depends,
    Response,
    HTTPException,
    status,
)
from pydantic import BaseModel

from esm_fullstack_challenge.db import (
    DB,
    query_builder,
)
from esm_fullstack_challenge.dependencies import (
    get_db,
    CommonQueryParams,
)
from esm_fullstack_challenge.models import AutoGenModels


@lru_cache()
def get_id_column_name(table: str) -> str | None:
    table_model = AutoGenModels[table]
    cols = table_model.model_fields.keys()
    for col in cols:
        if col == 'id' or col.endswith('_id'):
            return col
    return None


def get_route_list_function(table: str, table_model: BaseModel) -> Callable:
    """Generates an enpoint function to list all items.

    Args:
        table (str): Table name.
        table_model (BaseModel): Pydantic model for the table.

    Returns:
        Callable: Endpoint function.
    """
    def route_func_list_all(
            response: Response,
            cqp: CommonQueryParams = Depends(CommonQueryParams),
            db: DB = Depends(get_db)
    ):
        query_str = query_builder(
            table=table,
            order_by=cqp.order_by,
            limit=cqp.limit,
            offset=cqp.offset,
            filter_by=cqp.filter_by,
        )
        count_query_str = query_builder(
            table=table,
            filter_by=cqp.filter_by,
            count_only=True
        )

        with db.get_connection() as conn:
            df = pd.read_sql_query(query_str, conn)
            cur = conn.cursor()
            cur.execute(count_query_str)
            count = cur.fetchone()[0]

        data = [
            table_model(**item)
            for item in df.to_dict(orient='records')
        ]

        response.headers['Access-Control-Expose-Headers'] = 'Content-Range'
        response.headers['Content-Range'] = \
            f'{table} {cqp.offset}-{cqp.offset + len(data) - 1}/{count}'

        return data

    return route_func_list_all


def get_route_id_function(table: str, table_model: BaseModel) -> Callable:
    """Generates an enpoint function to get an item by ID.

    Args:
        table (str): Table name.
        table_model (BaseModel): Pydantic model for the table.

    Returns:
        Callable: Endpoint function.
    """
    def route_id_function(id: int, db: DB = Depends(get_db)):
        id_col = get_id_column_name(table)
        with db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(f'SELECT * FROM {table} WHERE {id_col} = ?;', (id,))
            item = cur.fetchone()
        if item:
            return table_model(**item)
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'Item with id={id} does not exist!'
            )

    return route_id_function



def get_route_create_function(
    table: str, table_model: BaseModel, input_model: BaseModel
) -> Callable:
    """Generates an endpoint function to create an item.

    Args:
        table (str): Table name.
        table_model (BaseModel): Pydantic model for the table (response).
        input_model (BaseModel): Pydantic model for the request body.

    Returns:
        Callable: Endpoint function.
    """
    id_col = get_id_column_name(table)

    def route_create_function(record: input_model, db: DB = Depends(get_db)):
        data = {k: v for k, v in record.model_dump().items() if v is not None}
        with db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            # NOTE: the <id> column is not <INTEGER PRIMARY KEY>, so <lastrowid>
            # won't reflect it — compute next <id> explicitly.
            cur.execute(f'SELECT MAX({id_col}) FROM {table};')
            max_id = cur.fetchone()[0]
            new_id = (max_id or 0) + 1
            data[id_col] = new_id
            columns = ', '.join(data.keys())
            placeholders = ', '.join('?' * len(data))
            try:
                cur.execute(
                    f'INSERT INTO {table} ({columns}) '
                    f'VALUES ({placeholders});',
                    list(data.values())
                )
            except sqlite3.IntegrityError as e:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail=str(e)
                )
            cur.execute(
                f'SELECT * FROM {table} WHERE {id_col} = ?;', (new_id,)
            )
            row = cur.fetchone()
        return table_model(**row)

    return route_create_function


def get_route_update_function(
    table: str, table_model: BaseModel, input_model: BaseModel
) -> Callable:
    """Generates an endpoint function to update an item by ID.

    Args:
        table (str): Table name.
        table_model (BaseModel): Pydantic model for the table (response).
        input_model (BaseModel): Pydantic model for the request body.

    Returns:
        Callable: Endpoint function.
    """
    id_col = get_id_column_name(table)

    def route_update_function(
        id: int, record: input_model, db: DB = Depends(get_db)
    ):
        with db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(
                f'SELECT * FROM {table} WHERE {id_col} = ?;', (id,)
            )
            existing = cur.fetchone()
            if not existing:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f'Item with id={id} does not exist!'
                )
            try:
                data = {k: v for k, v in record.model_dump().items() if v is not None}
                set_clause = ', '.join(f'{c}=?' for c in data.keys())
                cur.execute(
                    f'UPDATE {table} SET {set_clause} WHERE {id_col}=?;',
                    [*data.values(), id]
                )
            except sqlite3.IntegrityError as e:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail=str(e)
                )
            cur.execute(
                f'SELECT * FROM {table} WHERE {id_col} = ?;', (id,)
            )
            row = cur.fetchone()
        return table_model(**row)

    return route_update_function


def get_route_delete_function(
    table: str, table_model: BaseModel
) -> Callable:
    """Generates an endpoint function to delete an item by ID.

    Args:
        table (str): Table name.
        table_model (BaseModel): Pydantic model for the table (response).

    Returns:
        Callable: Endpoint function.
    """
    id_col = get_id_column_name(table)

    def route_delete_function(id: int, db: DB = Depends(get_db)):
        with db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(
                f'SELECT * FROM {table} WHERE {id_col} = ?;', (id,)
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f'Item with id={id} does not exist!'
                )
            item = table_model(**row)
            cur.execute(
                f'DELETE FROM {table} WHERE {id_col} = ?;', (id,)
            )
        return item

    return route_delete_function

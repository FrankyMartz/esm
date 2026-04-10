import pandas as pd
from fastapi import APIRouter, Depends

from esm_fullstack_challenge.db import DB, query_builder
from esm_fullstack_challenge.dependencies import get_db, CommonQueryParams


dashboard_router = APIRouter()


@dashboard_router.get("/top_drivers_by_wins")
def get_top_drivers_by_wins(
    cqp: CommonQueryParams = Depends(CommonQueryParams),
    db: DB = Depends(get_db)
) -> list:
    """Gets top drivers by wins.

    Args:
        cqp (CommonQueryParams, optional): Common query params used for filtering.
                                           Defaults to Depends(CommonQueryParams).
        db (DB, optional): SQLite DB connection. Defaults to Depends(get_db).

    Returns:
        list: list of top drivers by wins.
    """
    base_query_str = (
        "with driver_wins as (\n"
        "    select d.id,\n"
        "        d.forename || ' ' || d.surname as full_name,\n"
        "        d.nationality,\n"
        "        d.dob,\n"
        "        date() - date(dob)             as age,\n"
        "        d.url\n"
        "    from drivers d\n"
        "          join results r on d.id = r.driver_id\n"
        "          join status s on r.status_id = s.id\n"
        "    where s.status = 'Finished'\n"
        "    and r.position_order = 1\n"
        ")\n"
        "select\n"
        "    *,\n"
        "    count(*) as number_of_wins\n"
        "from driver_wins"
    )
    query_str = query_builder(
        custom_select=base_query_str,
        order_by=cqp.order_by or [('number_of_wins', 'desc')],
        limit=cqp.limit,
        offset=cqp.offset,
        filter_by=cqp.filter_by,
        group_by=['id', 'full_name', 'nationality', 'dob', 'age', 'url']
    )
    with db.get_connection() as conn:
        df = pd.read_sql_query(query_str, conn)
        drivers = list(df.to_dict(orient='records'))

    return drivers


@dashboard_router.get("/driver_performance_trajectory")
def get_driver_performance_trajectory(
    cqp: CommonQueryParams = Depends(CommonQueryParams),
    db: DB = Depends(get_db)
) -> list:
    """Gets points-per-race by season for top active drivers.

    Returns driver performance trajectory data for the top 10 drivers
    who have raced in 2023 or later, spanning seasons from 2015 onward.
    """
    base_query_str = (
        "select d.id,\n"
        "    d.forename || ' ' || d.surname as driver_name,\n"
        "    d.code,\n"
        "    races.year,\n"
        "    sum(r.points) as season_points,\n"
        "    count(*) as races_entered,\n"
        "    round(sum(r.points) * 1.0 / count(*), 2) as points_per_race\n"
        "from results r\n"
        "    join drivers d on r.driver_id = d.id\n"
        "    join races on r.race_id = races.id\n"
        "where races.year >= 2015\n"
        "    and d.id in (\n"
        "        select r2.driver_id from results r2\n"
        "        join races r3 on r2.race_id = r3.id\n"
        "        where r3.year >= 2023\n"
        "        group by r2.driver_id\n"
        "        order by sum(r2.points) desc\n"
        "        limit 10\n"
        "    )"
    )
    query_str = query_builder(
        custom_select=base_query_str,
        order_by=cqp.order_by or [('driver_name', 'asc'), ('year', 'asc')],
        limit=cqp.limit,
        offset=cqp.offset,
        filter_by=cqp.filter_by,
        group_by=['d.id', 'd.forename', 'd.surname', 'd.code', 'races.year']
    )
    with db.get_connection() as conn:
        df = pd.read_sql_query(query_str, conn)
        data = list(df.to_dict(orient='records'))

    return data


@dashboard_router.get("/constructor_competitiveness")
def get_constructor_competitiveness(
    cqp: CommonQueryParams = Depends(CommonQueryParams),
    db: DB = Depends(get_db)
) -> list:
    """Gets total season points by year for top constructors.

    Returns constructor competitiveness data for the top 10
    constructors active since 2020, spanning seasons from 2015 onward.
    """
    base_query_str = (
        "select c.id as constructor_id,\n"
        "    c.name as constructor_name,\n"
        "    races.year,\n"
        "    sum(cr.points) as season_points\n"
        "from constructor_results cr\n"
        "    join constructors c on cr.constructor_id = c.id\n"
        "    join races on cr.race_id = races.id\n"
        "where races.year >= 2015\n"
        "    and c.id in (\n"
        "        select cr2.constructor_id from constructor_results cr2\n"
        "        join races r2 on cr2.race_id = r2.id\n"
        "        where r2.year >= 2020\n"
        "        group by cr2.constructor_id\n"
        "        order by sum(cr2.points) desc\n"
        "        limit 10\n"
        "    )"
    )
    query_str = query_builder(
        custom_select=base_query_str,
        order_by=cqp.order_by or [('constructor_name', 'asc'), ('year', 'asc')],
        limit=cqp.limit,
        offset=cqp.offset,
        filter_by=cqp.filter_by,
        group_by=['c.id', 'c.name', 'races.year']
    )
    with db.get_connection() as conn:
        df = pd.read_sql_query(query_str, conn)
        data = list(df.to_dict(orient='records'))

    return data

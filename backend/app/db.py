from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import Connection, create_engine, text

from .config import settings

engine = create_engine(settings().connection_url(), pool_pre_ping=True, pool_size=8,
                       max_overflow=8, pool_timeout=5, hide_parameters=True)


def connection():
    with engine.begin() as db:
        yield db


DB = Annotated[Connection, Depends(connection, scope="function")]


def run(db, query, **values):
    return db.execute(text(query), values)


def rows(db, query, **values):
    return [dict(row) for row in run(db, query, **values).mappings()]


def first(db, query, **values):
    row = run(db, query, **values).mappings().first()
    return dict(row) if row is not None else None


def required(row, code="not_found"):
    if row is None:
        raise HTTPException(404, code)
    return row


def active_business(db, config):
    return first(db, """
        SELECT id,name,demo FROM business WHERE slug=:slug AND active AND (NOT :production OR NOT demo)
    """, slug=config.business_slug, production=config.production)


def business(db: DB):
    return required(active_business(db, settings()), "business_unavailable")


Business = Annotated[dict, Depends(business, scope="function")]


def audit(db, business_id, actor_id, action, entity, entity_id=None):
    run(db, """
        INSERT INTO audit_event (business_id,actor_id,action,entity,entity_id)
        VALUES (:business,:actor,:action,:entity,:identifier)
    """, business=business_id, actor=actor_id, action=action,
        entity=entity, identifier=str(entity_id) if entity_id is not None else None)

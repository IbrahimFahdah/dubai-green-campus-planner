"""Dispatch a browser request to the planner's own route functions."""
import inspect

from pydantic import BaseModel, ValidationError
from pydantic_core import to_json

from fastapi import HTTPException, Request, Response
from main import app


def run(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as done:
        return done.value
    raise RuntimeError("Route did not finish")


def reply(status, value):
    return status, "application/json", "", to_json(value)


def handle(method, path, body):
    body = bytes(body.to_py()) if hasattr(body, "to_py") else bytes(body or b"")
    if (method, path) not in app.routes:
        return reply(404, {"detail": "Not found"})
    function, status = app.routes[method, path]
    try:
        args = []
        for parameter in inspect.signature(function).parameters.values():
            kind = parameter.annotation
            if kind is Request:
                args.append(Request(body))
            elif isinstance(kind, type) and issubclass(kind, BaseModel):
                args.append(kind.model_validate_json(body))
        result = function(*args)
        if inspect.iscoroutine(result):
            result = run(result)
    except HTTPException as error:
        return reply(error.status_code, {"detail": error.detail})
    except ValidationError as error:
        return reply(422, {"detail": error.errors(include_url=False, include_context=False, include_input=False)})
    if isinstance(result, Response):
        return status, result.media_type, result.headers.get("Content-Disposition", ""), result.content
    return reply(status, result)

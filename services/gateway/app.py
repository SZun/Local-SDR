import json
import logging
import os
import re
from pathlib import Path
from time import monotonic
from typing import cast

from fastapi import FastAPI
from graphql import GraphQLError, parse, print_ast
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from strawberry.fastapi import GraphQLRouter

from services.health import router as health_router
from services.refresh import router

from .schema import schema

logging.getLogger("strawberry.execution").disabled = True
origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:4173,http://127.0.0.1:5173,http://127.0.0.1:4173",
).split(",")
document = parse(
    (Path(__file__).resolve().parents[2] / "web/src/lib/search.graphql").read_text()
)
query, subscription = [print_ast(node) for node in document.definitions]


def allowed(body: bytes | str, ws: bool = False) -> bool:
    try:
        data = cast(dict[str, object], json.loads(body))
        if ws:
            if data.get("type") in ("connection_init", "ping", "pong", "complete"):
                return True
            data = cast(dict[str, object], data["payload"])
        operation = data["query"]
        if not isinstance(operation, str):
            return False
        # Apollo adds __typename to nested selections.
        normalized = print_ast(parse(operation, max_tokens=256))
        clean = re.sub(r"(?m)^[ ]*__typename[ ]*\n", "", normalized)
        return clean == (subscription if ws else query)
    except (
        GraphQLError,
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
        RecursionError,
    ):
        return False


class Guard:
    def __init__(self, app: ASGIApp):
        self.app = app
        self.counts: dict[str, int] = {}
        self.start = monotonic()

    def limited(self, scope: Scope) -> bool:
        if monotonic() - self.start >= 60:
            self.start = monotonic()
            self.counts.clear()
        client = scope.get("client")
        key = str(client[0]) if client else "unknown"
        if len(self.counts) >= 4096 and key not in self.counts:
            return True
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key] > 40

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        if scope["type"] == "websocket":
            origin = dict(scope["headers"]).get(b"origin")
            if (origin and origin.decode("latin1") not in origins) or self.limited(
                scope
            ):
                await send({"type": "websocket.close", "code": 1008})
                return

            async def guarded() -> Message:
                message = await receive()
                if message["type"] == "websocket.receive":
                    body = message.get("text") or ""
                    if (
                        len(body) > 16384
                        or self.limited(scope)
                        or not allowed(body, True)
                    ):
                        await send({"type": "websocket.close", "code": 1008})
                        return {"type": "websocket.disconnect", "code": 1008}
                return message

            await self.app(scope, guarded, send)
            return
        request = Request(scope, receive)
        if self.limited(scope):
            await Response(status_code=429)(scope, receive, send)
            return
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 16384:
                await Response(status_code=413)(scope, receive, send)
                return
        if request.url.path.rstrip("/") == "/graphql" and (
            request.method != "POST" or not allowed(bytes(body))
        ):
            await Response(status_code=400)(scope, receive, send)
            return

        async def replay() -> Message:
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        async def private(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"].append((b"cache-control", b"no-store"))
            await send(message)

        await self.app(scope, replay, private)


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(health_router)
app.include_router(router)
app.include_router(
    GraphQLRouter(
        schema,
        graphql_ide=None,
        allowed_origins=origins,
        allow_queries_via_get=False,
        subscription_protocols=["graphql-transport-ws"],
    ),
    prefix="/graphql",
)
app.add_middleware(Guard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["POST"],
    allow_headers=["content-type"],
)

"""The small part of FastAPI the planner uses, so its code runs unchanged in the browser."""


class HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        super().__init__(detail)
        self.status_code, self.detail = status_code, detail


class Response:
    def __init__(self, content=b"", media_type=None, headers=None):
        self.content, self.media_type, self.headers = content, media_type, headers or {}


class Request:
    def __init__(self, body):
        self.body = body

    async def stream(self):
        yield self.body


class APIRouter:
    def __init__(self, **_):
        self.routes = {}

    def _route(self, method, path, status_code=200):
        def register(function):
            self.routes[method, path] = function, status_code
            return function
        return register

    def get(self, path, **kw):
        return self._route("GET", path, **kw)

    def post(self, path, **kw):
        return self._route("POST", path, **kw)


class FastAPI(APIRouter):
    def include_router(self, router):
        self.routes.update(router.routes)

    def mount(self, *_, **__):
        pass

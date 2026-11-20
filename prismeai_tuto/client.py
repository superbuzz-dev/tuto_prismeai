"""Clients vers la plateforme : SDK officiel (agents, Storage) et httpx (workspaces, webhooks).

Les deux partagent l'URL et le token de settings.py. Les erreurs HTTP sont transformées en
ApiError avec le statut, le chemin et le message de la plateforme (plus lisible qu'une trace httpx).
"""
import httpx
from prismeai import PrismeAI

from .settings import Settings


class ApiError(RuntimeError):
    def __init__(self, response: httpx.Response):
        self.status = response.status_code
        try:
            detail = response.json()
            detail = detail.get("message") or detail.get("error") or detail
        except ValueError:
            detail = response.text[:300]
        super().__init__(f"{response.request.method} {response.request.url.path} -> {self.status} : {detail}")


class Rest:
    """Petit client REST : GET/POST/PATCH/PUT/DELETE qui renvoient le JSON ou lèvent ApiError."""

    def __init__(self, s: Settings, timeout: float = 30):
        self.base_url = s.api_url
        self._http = httpx.Client(base_url=s.api_url, timeout=timeout,
                                  headers={"Authorization": f"Bearer {s.token}"})

    def request(self, method: str, path: str, ok_404: bool = False, **kw):
        r = self._http.request(method, path, **kw)
        if ok_404 and r.status_code == 404:
            return None
        if r.is_error:
            raise ApiError(r)
        if not r.content:
            return None
        try:
            return r.json()
        except ValueError:          # ex. webhook dont l'output est une simple chaîne
            return r.text

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def patch(self, path, **kw):
        return self.request("PATCH", path, **kw)

    def put(self, path, **kw):
        return self.request("PUT", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)

    def close(self):
        self._http.close()


def sdk(s: Settings) -> PrismeAI:
    """Client du SDK officiel (prismeai-sdk-agents)."""
    return PrismeAI(bearer_token=s.token, base_url=s.api_url)

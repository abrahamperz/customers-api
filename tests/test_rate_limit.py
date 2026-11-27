import pytest
from fastapi.testclient import TestClient

from app.api.security import API_KEY_HEADER
from app.core.rate_limit import SlidingWindowRateLimiter
from tests.conftest import MakeClient


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class TestSlidingWindowRateLimiter:
    def test_allows_up_to_limit_then_blocks(self) -> None:
        limiter = SlidingWindowRateLimiter(limit=5, window_seconds=60, clock=FakeClock())

        results = [limiter.hit("1.2.3.4") for _ in range(6)]

        assert [r.allowed for r in results] == [True] * 5 + [False]
        assert [r.remaining for r in results[:5]] == [4, 3, 2, 1, 0]
        assert results[5].retry_after == 60

    def test_window_slides(self) -> None:
        clock = FakeClock()
        limiter = SlidingWindowRateLimiter(limit=2, window_seconds=60, clock=clock)
        limiter.hit("ip")
        clock.now += 30
        limiter.hit("ip")

        clock.now += 20
        blocked = limiter.hit("ip")
        clock.now += 10
        after_first_expires = limiter.hit("ip")

        assert not blocked.allowed
        assert blocked.retry_after == 10
        assert after_first_expires.allowed

    def test_limits_each_key_independently(self) -> None:
        limiter = SlidingWindowRateLimiter(limit=1, window_seconds=60, clock=FakeClock())

        assert limiter.hit("a").allowed
        assert not limiter.hit("a").allowed
        assert limiter.hit("b").allowed


class TestRateLimitedEndpoints:
    @pytest.fixture
    def limited_client(self, make_client: MakeClient) -> TestClient:
        return make_client(rate_limit_requests=5, rate_limit_window_seconds=60)

    def test_sixth_request_in_a_minute_gets_429(self, limited_client: TestClient) -> None:
        statuses = [limited_client.get("/customers").status_code for _ in range(6)]

        assert statuses == [200] * 5 + [429]

    def test_429_includes_retry_after_and_limit_headers(self, limited_client: TestClient) -> None:
        for _ in range(5):
            limited_client.get("/customers")

        response = limited_client.get("/customers")

        assert response.status_code == 429
        assert response.json() == {"detail": "Rate limit exceeded, try again later"}
        assert 0 < int(response.headers["Retry-After"]) <= 60
        assert response.headers["X-RateLimit-Limit"] == "5"
        assert response.headers["X-RateLimit-Remaining"] == "0"

    def test_success_reports_remaining_requests(self, limited_client: TestClient) -> None:
        response = limited_client.get("/customers")

        assert response.headers["X-RateLimit-Limit"] == "5"
        assert response.headers["X-RateLimit-Remaining"] == "4"

    def test_limit_is_shared_across_endpoints(self, limited_client: TestClient) -> None:
        limited_client.post("/customers", json={"name": "Juan", "email": "juan@example.com"})
        limited_client.get("/customers/1")
        limited_client.patch("/customers/1/status", json={"status": "ACTIVE"})
        limited_client.get("/customers")
        limited_client.get("/customers/1")

        assert limited_client.get("/customers").status_code == 429

    def test_counts_requests_with_invalid_api_key(self, limited_client: TestClient) -> None:
        for _ in range(5):
            limited_client.get("/customers", headers={API_KEY_HEADER: "guess"})

        assert limited_client.get("/customers").status_code == 429

    def test_health_is_not_rate_limited(self, limited_client: TestClient) -> None:
        statuses = {limited_client.get("/health").status_code for _ in range(10)}

        assert statuses == {200}

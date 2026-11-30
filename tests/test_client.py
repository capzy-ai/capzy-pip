"""Unit tests for CapzyClient. No network: HTTP is mocked with `responses`."""

import json

import pytest
import requests
import responses

from capzy import (
    ApiError,
    AsyncCapzyClient,
    CapzyClient,
    NetworkError,
    Solution,
    TaskFailedError,
    TaskTimeoutError,
)
from capzy.client import _expand_proxy

API = "https://api.capzy.ai"


@pytest.fixture(autouse=True)
def _fast_sleep(monkeypatch):
    monkeypatch.setattr("capzy.client.time.sleep", lambda s: None)


def body(call):
    return json.loads(call.request.body)


def test_key_from_environment(monkeypatch):
    monkeypatch.setenv("CAPZY_API_KEY", "capzy_env")
    assert CapzyClient().api_key == "capzy_env"


def test_missing_key_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("CAPZY_API_KEY", raising=False)
    with pytest.raises(ValueError, match="CAPZY_API_KEY"):
        CapzyClient()


@pytest.mark.parametrize("value,expected", [
    ("http://u:p@1.2.3.4:8080", {"proxyType": "http", "proxyAddress": "1.2.3.4", "proxyPort": 8080,
                                 "proxyLogin": "u", "proxyPassword": "p"}),
    ("socks5://5.6.7.8:1080", {"proxyType": "socks5", "proxyAddress": "5.6.7.8", "proxyPort": 1080}),
    ("1.2.3.4:3128:user:pa%40ss", {"proxyType": "http", "proxyAddress": "1.2.3.4", "proxyPort": 3128,
                                   "proxyLogin": "user", "proxyPassword": "pa@ss"}),
])
def test_proxy_url_expansion(value, expected):
    assert _expand_proxy(value) == expected


def test_bad_proxy_rejected():
    with pytest.raises(ValueError):
        _expand_proxy("not-a-proxy")


@responses.activate
def test_solve_returns_solution_with_task_id_and_camelcases_params():
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t1"})
    responses.post(f"{API}/getTaskResult", json={"errorId": 0, "status": "processing"})
    responses.post(f"{API}/getTaskResult",
                   json={"errorId": 0, "status": "ready", "solution": {"token": "abc"}, "cost": 0.0012})
    sol = CapzyClient("k").solve(type="AntiTurnstileTaskProxyLess", website_url="https://x",
                                 website_key="0x4", proxy="http://u:p@1.2.3.4:80", cdata=None)
    assert isinstance(sol, Solution) and sol == {"token": "abc"}
    assert sol.task_id == "t1" and sol.cost == 0.0012
    task = body(responses.calls[0])["task"]
    assert task == {"type": "AntiTurnstileTaskProxyLess", "websiteURL": "https://x", "websiteKey": "0x4",
                    "proxyType": "http", "proxyAddress": "1.2.3.4", "proxyPort": 80,
                    "proxyLogin": "u", "proxyPassword": "p"}


@responses.activate
def test_synchronous_answer_needs_no_polling():
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t2", "solution": {"text": "42"}})
    sol = CapzyClient("k").solve(type="ImageToTextTask", body="b64")
    assert sol == {"text": "42"} and sol.task_id == "t2"
    assert len(responses.calls) == 1


@responses.activate
def test_failed_task_raises_task_failed_not_api_error():
    # The API sets errorId=1 on a failed task; that must surface as TaskFailedError.
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t3"})
    responses.post(f"{API}/getTaskResult", json={"errorId": 1, "status": "failed",
                                                 "errorCode": "ERROR_CAPTCHA_UNSOLVABLE",
                                                 "errorDescription": "nope"})
    with pytest.raises(TaskFailedError) as ei:
        CapzyClient("k").solve(type="X")
    assert ei.value.task_id == "t3" and ei.value.error_code == "ERROR_CAPTCHA_UNSOLVABLE"


@responses.activate
def test_timeout(monkeypatch):
    clock = iter(range(0, 1000, 50))
    monkeypatch.setattr("capzy.client.time.monotonic", lambda: next(clock))
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t4"})
    responses.post(f"{API}/getTaskResult", json={"errorId": 0, "status": "processing"})
    with pytest.raises(TaskTimeoutError):
        CapzyClient("k").solve(type="X", max_wait=60)


@responses.activate
def test_capacity_errors_are_retried():
    responses.post(f"{API}/createTask", json={"errorId": 1, "errorCode": "ERROR_NO_SLOT_AVAILABLE"})
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t5", "solution": {"ok": 1}})
    assert CapzyClient("k").solve(type="X") == {"ok": 1}
    assert len(responses.calls) == 2


@responses.activate
def test_permanent_errors_are_not_retried():
    responses.post(f"{API}/createTask", json={"errorId": 1, "errorCode": "ERROR_ZERO_BALANCE",
                                              "errorDescription": "empty"})
    with pytest.raises(ApiError) as ei:
        CapzyClient("k").solve(type="X")
    assert ei.value.error_code == "ERROR_ZERO_BALANCE" and not ei.value.retryable
    assert len(responses.calls) == 1


@responses.activate
def test_create_task_is_not_resent_after_a_read_timeout():
    # The request may have reached the server: re-sending could create a second task.
    responses.post(f"{API}/createTask", body=requests.ReadTimeout("slow"))
    with pytest.raises(NetworkError):
        CapzyClient("k").create_task(type="X")
    assert len(responses.calls) == 1


@responses.activate
def test_create_task_is_resent_when_the_connection_never_opened():
    responses.post(f"{API}/createTask", body=requests.ConnectTimeout("no route"))
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t6"})
    assert CapzyClient("k").create_task(type="X")["taskId"] == "t6"


@responses.activate
def test_polls_survive_a_gateway_error():
    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t7"})
    responses.post(f"{API}/getTaskResult", body="<html>502</html>", status=502)
    responses.post(f"{API}/getTaskResult", json={"errorId": 0, "status": "ready", "solution": {"a": 1}})
    assert CapzyClient("k").solve(type="X") == {"a": 1}


@responses.activate
def test_reports_and_balance():
    responses.post(f"{API}/reportCorrectCaptcha", json={"errorId": 0})
    responses.post(f"{API}/reportIncorrectCaptcha", json={"errorId": 0})
    responses.post(f"{API}/getBalance", json={"errorId": 0, "balance": 1.5})
    c = CapzyClient("k")
    c.report_correct("a")
    c.report_incorrect("b")
    assert c.get_balance() == 1.5
    assert [body(x)["taskId"] for x in responses.calls[:2]] == ["a", "b"]


@responses.activate
def test_async_client():
    import asyncio

    responses.post(f"{API}/createTask", json={"errorId": 0, "taskId": "t8"})
    responses.post(f"{API}/getTaskResult", json={"errorId": 0, "status": "ready", "solution": {"z": 1}})

    async def main():
        return await AsyncCapzyClient("k").solve(type="X", poll_interval=0)

    sol = asyncio.run(main())
    assert sol == {"z": 1} and sol.task_id == "t8"

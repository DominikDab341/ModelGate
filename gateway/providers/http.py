import httpx

from gateway.providers.errors import ProviderError, ProviderTimeout


def post(
    provider: str, url: str, *, headers: dict, payload: dict, timeout: float
) -> httpx.Response:
    try:
        response = httpx.post(url, headers=headers, json=payload, timeout=timeout)
        response.raise_for_status()
    except httpx.TimeoutException as error:
        raise ProviderTimeout(f"{provider} timed out") from error
    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code
        raise ProviderError(f"{provider} returned HTTP {status_code}") from error
    except httpx.RequestError as error:
        raise ProviderError(f"{provider} request failed") from error
    return response

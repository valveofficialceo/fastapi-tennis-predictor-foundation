import logging
import time
from typing import Any

import httpx
from pydantic import ValidationError

from tennis_predictor.providers.api_tennis.config import get_api_tennis_provider_settings
from tennis_predictor.providers.api_tennis.schemas import ApiTennisEnvelopeSchema, ApiTennisMatchSchema

logger = logging.getLogger(__name__)


class ApiTennisClient:
    """Low-level client for api-tennis.com.

    Auth strategy from provider docs:
    - query string parameter `APIkey`
    - endpoint base `https://api.api-tennis.com/tennis/`
    """

    def __init__(self) -> None:
        self._settings = None
        self._http = None

        try:
            settings = get_api_tennis_provider_settings()
            self._settings = settings
            self._http = httpx.Client(
                base_url=settings.normalized_base_url,
                timeout=httpx.Timeout(settings.tennis_api_timeout_seconds),
                follow_redirects=True,
            )
        except ValidationError as exc:
            logger.error(
                "api_tennis_config_error",
                extra={
                    "provider": "api-tennis.com",
                    "error_type": type(exc).__name__,
                },
            )

    def close(self) -> None:
        if self._http is not None:
            self._http.close()

    def _request(self, method_name: str, params: dict[str, Any] | None = None) -> ApiTennisEnvelopeSchema | None:
        """Request the provider and return parsed envelope.

        Fail-closed behavior:
        - on any transport/HTTP/parse/provider error returns None
        - logs structured details without exposing the API key
        """
        if self._settings is None or self._http is None:
            logger.error(
                "api_tennis_unavailable",
                extra={"provider": "api-tennis.com", "method": method_name},
            )
            return None

        request_params: dict[str, Any] = {
            "method": method_name,
            "APIkey": self._settings.tennis_api_key,
        }
        if params:
            request_params.update(params)

        max_attempts = self._settings.tennis_api_max_retries + 1
        for attempt in range(1, max_attempts + 1):
            try:
                response = self._http.get("", params=request_params)
                status = response.status_code

                if status >= 500 or status == 429:
                    if attempt < max_attempts:
                        logger.warning(
                            "api_tennis_request_retry",
                            extra={
                                "provider": "api-tennis.com",
                                "method": method_name,
                                "status_code": status,
                                "attempt": attempt,
                                "max_attempts": max_attempts,
                            },
                        )
                        time.sleep(self._settings.tennis_api_backoff_seconds * attempt)
                        continue

                response.raise_for_status()

                payload = response.json()
                envelope = ApiTennisEnvelopeSchema.model_validate(payload)

                if envelope.success != 1:
                    logger.error(
                        "api_tennis_provider_error",
                        extra={
                            "provider": "api-tennis.com",
                            "method": method_name,
                            "provider_error": envelope.error,
                            "attempt": attempt,
                        },
                    )
                    return None

                return envelope

            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < max_attempts:
                    logger.warning(
                        "api_tennis_transport_retry",
                        extra={
                            "provider": "api-tennis.com",
                            "method": method_name,
                            "attempt": attempt,
                            "max_attempts": max_attempts,
                            "error_type": type(exc).__name__,
                        },
                    )
                    time.sleep(self._settings.tennis_api_backoff_seconds * attempt)
                    continue

                logger.error(
                    "api_tennis_transport_failure",
                    extra={
                        "provider": "api-tennis.com",
                        "method": method_name,
                        "attempt": attempt,
                        "error_type": type(exc).__name__,
                    },
                )
                return None

            except httpx.HTTPStatusError as exc:
                logger.error(
                    "api_tennis_http_failure",
                    extra={
                        "provider": "api-tennis.com",
                        "method": method_name,
                        "status_code": exc.response.status_code,
                        "attempt": attempt,
                    },
                )
                return None

            except (ValueError, ValidationError) as exc:
                logger.error(
                    "api_tennis_parse_failure",
                    extra={
                        "provider": "api-tennis.com",
                        "method": method_name,
                        "attempt": attempt,
                        "error_type": type(exc).__name__,
                    },
                )
                return None

            except Exception as exc:
                logger.error(
                    "api_tennis_unexpected_failure",
                    extra={
                        "provider": "api-tennis.com",
                        "method": method_name,
                        "attempt": attempt,
                        "error_type": type(exc).__name__,
                    },
                )
                return None

        return None

    def get_fixtures(self, *, date_start: str | None = None, date_stop: str | None = None, match_key: str | None = None) -> list[ApiTennisMatchSchema]:
        params: dict[str, Any] = {}
        if date_start:
            params["date_start"] = date_start
        if date_stop:
            params["date_stop"] = date_stop
        if match_key:
            params["match_key"] = match_key

        envelope = self._request("get_fixtures", params=params)
        if envelope is None or not isinstance(envelope.result, list):
            return []

        matches: list[ApiTennisMatchSchema] = []
        for row in envelope.result:
            try:
                matches.append(ApiTennisMatchSchema.model_validate(row))
            except ValidationError:
                logger.warning(
                    "api_tennis_fixture_row_skipped",
                    extra={"provider": "api-tennis.com", "method": "get_fixtures"},
                )
        return matches

    def get_livescore(self) -> list[ApiTennisMatchSchema]:
        envelope = self._request("get_livescore")
        if envelope is None or not isinstance(envelope.result, list):
            return []

        matches: list[ApiTennisMatchSchema] = []
        for row in envelope.result:
            try:
                matches.append(ApiTennisMatchSchema.model_validate(row))
            except ValidationError:
                logger.warning(
                    "api_tennis_livescore_row_skipped",
                    extra={"provider": "api-tennis.com", "method": "get_livescore"},
                )
        return matches

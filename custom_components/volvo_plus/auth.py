"""Bridge between Home Assistant's OAuth2 session and the Volvo API client."""

import logging
from http import HTTPStatus

from aiohttp import ClientError, ClientResponseError

from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.config_entry_oauth2_flow import OAuth2Session

from .api import VolvoApiError, VolvoAuthError

_LOGGER = logging.getLogger(__name__)

_AUTH_STATUSES = (
    HTTPStatus.BAD_REQUEST,
    HTTPStatus.UNAUTHORIZED,
    HTTPStatus.FORBIDDEN,
)


class VolvoTokenProvider:
    """Return a valid access token, refreshing it through Home Assistant."""

    def __init__(self, oauth_session: OAuth2Session) -> None:
        """Initialize."""
        self._session = oauth_session

    async def __call__(self) -> str:
        """Return a valid access token."""
        operation = "token refresh"
        try:
            await self._session.async_ensure_token_valid()
        except ConfigEntryAuthFailed as ex:
            raise VolvoAuthError(str(ex), operation) from ex
        except ClientResponseError as ex:
            # Volvo answers 400 for a stale refresh token.
            if ex.status in _AUTH_STATUSES:
                raise VolvoAuthError(ex.message, operation, status=ex.status) from ex
            raise VolvoApiError(ex.message, operation, status=ex.status) from ex
        except (ClientError, TimeoutError, HomeAssistantError) as ex:
            raise VolvoApiError(type(ex).__name__, operation) from ex

        return str(self._session.token["access_token"])

"""Application credentials for Volvo Plus (own Volvo API application)."""

from homeassistant.components.application_credentials import ClientCredential
from homeassistant.core import HomeAssistant
from homeassistant.helpers.config_entry_oauth2_flow import (
    AbstractOAuth2Implementation,
    LocalOAuth2ImplementationWithPkce,
)

from .const import LEGACY_CLIENT_ID_PREFIX, VOLVO_DEV_PORTAL_URL

# New Volvo ID (Keycloak) and the legacy server that stops after 2027-01-31.
NEW_AUTHORIZE_URL = (
    "https://auth.volvocars.com/realms/volvocars/protocol/openid-connect/auth"
)
NEW_TOKEN_URL = (
    "https://auth.volvocars.com/realms/volvocars/protocol/openid-connect/token"
)
LEGACY_AUTHORIZE_URL = "https://volvoid.eu.volvocars.com/as/authorization.oauth2"
LEGACY_TOKEN_URL = "https://volvoid.eu.volvocars.com/as/token.oauth2"


def is_legacy_client(client_id: str) -> bool:
    """Return True if the client ID belongs to the legacy Volvo ID system."""
    return client_id.startswith(LEGACY_CLIENT_ID_PREFIX)


async def async_get_auth_implementation(
    hass: HomeAssistant, auth_domain: str, credential: ClientCredential
) -> AbstractOAuth2Implementation:
    """Return the OAuth2 implementation, picking the server from the client ID."""
    return VolvoOAuth2Implementation(hass, auth_domain, credential)


class VolvoOAuth2Implementation(LocalOAuth2ImplementationWithPkce):
    """OAuth2 with PKCE against the right Volvo ID server."""

    def __init__(
        self, hass: HomeAssistant, auth_domain: str, credential: ClientCredential
    ) -> None:
        """Initialize."""
        legacy = is_legacy_client(credential.client_id)
        super().__init__(
            hass,
            auth_domain,
            credential.client_id,
            LEGACY_AUTHORIZE_URL if legacy else NEW_AUTHORIZE_URL,
            LEGACY_TOKEN_URL if legacy else NEW_TOKEN_URL,
            credential.client_secret,
        )
        self._name = credential.name
        self.legacy = legacy
        # The legacy server wants credentials in the body, the new one in a
        # Basic header.
        self.token_auth_method = "client_secret_post" if legacy else "client_secret_basic"

    @property
    def name(self) -> str:
        """Name shown when picking an implementation."""
        return self._name or self.client_id


async def async_get_description_placeholders(hass: HomeAssistant) -> dict[str, str]:
    """Placeholders for the application credentials dialog."""
    return {
        "oauth_creds_url": VOLVO_DEV_PORTAL_URL,
        "more_info_url": "https://developer.volvocars.com/apis/docs/getting-started/",
        "redirect_url": "https://my.home-assistant.io/redirect/oauth",
    }

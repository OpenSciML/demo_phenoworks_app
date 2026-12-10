"""Examples for listing PhenoWorks projects and supported data-type catalogs."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import find_dotenv, load_dotenv
from phenoworks_sdk import PhenoWorksClient

load_dotenv(find_dotenv())

def _delegated_token(scopes: list[str]) -> str:
    """Exchange the configured integration credential for a user bearer token.

    Args:
        scopes: Permissions to request for the configured user.

    Returns:
        Short-lived access token carrying the approved permissions.

    Raises:
        KeyError: If a required integration setting is absent.
        PhenoWorksAPIError: If the exchange fails.
    """
    with PhenoWorksClient(
        base_url=os.environ["PHENOWORKS_URL"],
        integration_key=os.environ["PHENOWORKS_APPLICATION_SECRET"],
    ) as application:
        return application.integrations.delegate(
            os.environ["PHENOWORKS_USER_EMAIL"], scopes=scopes
        )["access_token"]


def list_projects(token: str | None = None) -> list[dict[str, Any]]:
    """Return projects visible through a delegated user credential.

    Args:
        token: Optional delegated bearer token with ``projects:read``.

    Returns:
        Project records visible to ``PHENOWORKS_USER_EMAIL``.

    Raises:
        KeyError: If a required environment setting is absent.
        PhenoWorksAPIError: Credentials, user approval, or requested permissions fail.
    """

    with PhenoWorksClient(
        base_url=os.environ["PHENOWORKS_URL"],
        auth_token=token if token is not None else _delegated_token(["projects:read"]),
    ) as user:
        return user.projects.list()


def list_data_products_and_modalities(token: str | None = None) -> dict[str, list[dict[str, Any]]]:
    """Return the server's supported modalities and data products.

    Args:
        token: Optional delegated bearer token with ``catalogs:read``.

    Returns:
        Mapping containing ``modalities`` and ``data_products`` catalog rows.

    Raises:
        KeyError: If a required environment setting is absent.
        PhenoWorksAPIError: If the token exchange or either catalog request fails.
    """
    with PhenoWorksClient(
        base_url=os.environ["PHENOWORKS_URL"],
        auth_token=token if token is not None else _delegated_token(["catalogs:read"]),
    ) as user:
        return {
            "modalities": user.modalities.list(),
            "data_products": user.data_products.list(),
        }


def main() -> None:
    """Print accessible projects and supported upload catalogs as JSON.

    Raises:
        SystemExit: If any required local configuration is absent.
    """
    required = (
        "PHENOWORKS_URL",
        "PHENOWORKS_APPLICATION_SECRET",
        "PHENOWORKS_USER_EMAIL",
    )
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise SystemExit(
            f"Missing required environment variables: {', '.join(missing)}. "
            "Copy .env.example to .env and replace its placeholders."
        )
    token = _delegated_token(["projects:read", "catalogs:read"])
    payload = {"projects": list_projects(token), **list_data_products_and_modalities(token)}
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()

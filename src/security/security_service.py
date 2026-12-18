from secrets import compare_digest

from fastapi import HTTPException, Request

from config.configuration import Environnement, configuration


def validate_marketplace_proxy_secret(request: Request) -> None:
    """Require a valid marketplace gateway credential in production."""
    if configuration.environnement != Environnement.PROD:
        return

    credentials = (
        ("X-RapidAPI-Proxy-Secret", configuration.rapidapi_proxy_secret),
        ("X-Api-Market-Proxy-Secret", configuration.api_market_proxy_secret),
    )
    for header_name, expected_secret in credentials:
        provided_secret = request.headers.get(header_name)
        if expected_secret and provided_secret and compare_digest(
            provided_secret.encode(), expected_secret.encode()
        ):
            return

    raise HTTPException(status_code=401, detail="Invalid marketplace gateway credentials")

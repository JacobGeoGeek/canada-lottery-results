# Require a separate gateway credential for each API marketplace

RapidAPI and API.market serve the same lottery API, and production lottery requests require a valid credential from an explicitly supported marketplace. Each marketplace has its own backend header and secret so its access can be rotated or revoked independently. The marketplace supplies that credential when it forwards a request, so the buyer-facing OpenAPI schema omits it.

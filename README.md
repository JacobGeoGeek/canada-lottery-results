# Canada Lottery API

## Overview
The Canada Lottery API is a code base that scrapes the lottery results from external websites and sends the data into JSON.

## Requirements
To use this API Project, you will need to install Python version 3.12 or later.

## Setup
After installing Python, you must
* Change the directory to canada-lottery-results `cd canada-lottery-results`
* Create a virtual environnement (e.g: `python -m venv \path\to\virtual\environnement`).
* Install the dependencies via the pip command: `pip install -r requirements.txt`.
* For the migrations, if you create a new migration script, you must run the following command: `alembic revision -m "SOME_TEXT_DESCRIPTION"`.
* To apply the migrations, you must run the following command: `alembic -x url=SOME_DATABASE_CONNECTION_STRING upgrade head`.
* To downgrade the migrations, you must run the following command: `alembic -x url=SOME_DATABASE_CONNECTION_STRING downgrade -1`.
* Start the API by typing the following command: `python WORK_FOLDER/src/main.py`.


## Environnement variables
* **ENVIRONNEMENT**: Set to `PROD` in the deployed environment to enforce marketplace authentication. Defaults to `DEV` for local development.
* **ROOT_PATH**: When the API is served via a proxy, the variable will add an extra path prefix that is not seen by your application. For more information: [Behind a Proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/?h=proxy). Default value: `""`,
* **PORT**: Specify the port that the API is running. Default value: `8080`.
* **HOST**: The IP address that the API is running. Default value: `0.0.0.0`.
* **RAPIDAPI_PROXY_SECRET**: The value RapidAPI sends in `X-RapidAPI-Proxy-Secret` for production requests.
* **API_MARKET_PROXY_SECRET**: A separate secret for the `X-Api-Market-Proxy-Secret` header in production.
* **DATABASE_CONNECTION_STRING**: The DB connection string is used to connect to a Postgresql database. format of the string is `postgresql://USER_NAME:PASSWORD@HOST:PORT/DB_NAME`. Default value: `""`.
* **SENDER_EMAIL**: The email sender. The email will be used to send the lottery results to the recipient. Default value: `""`.
* **SENDER_PASSWORD**: The email sender's password. Default value: `""`.
* **RECIPIENT_EMAIL**: The email recipient. this email will receive the lottery results saved in the database. Default value: `""`.
* **SMTP_SERVER**: The SMTP server. Default value: `smtp.gmail.com`.
* **SMTP_PORT**: The SMTP port. Default value: `587`.

## API.market setup

Production accepts requests when either marketplace header matches its configured, nonempty secret.

Generate a separate secret with `python -c 'import secrets; print(secrets.token_urlsafe(32))'` and set it as `API_MARKET_PROXY_SECRET` in the production environment. In the API.market Seller Console, import the API's OpenAPI schema. Under **Configure authentication**, select **API Key**, enter `X-Api-Market-Proxy-Secret` as the header name, and enter the same secret as the key value. [API.market's API Source guide](https://docs.api.market/seller-docs/importing-an-api-source#step-5--configure-authentication)

Before publishing, verify that a lottery endpoint works through each marketplace and returns `401` when called directly without a gateway credential.

## Rotate or revoke a marketplace credential

Store gateway secrets in your deployment's secret store and enter them only in the relevant provider settings. Keep secret values out of source control and OpenAPI files.

### Rotate a credential

1. Schedule the change during a maintenance window. For RapidAPI, coordinate a proxy-secret replacement with the provider and obtain the new value for `X-RapidAPI-Proxy-Secret` from the API's Security settings. For API.market, generate a new secret and replace the **API Key** value in the API Source's backend authentication settings. [RapidAPI proxy header docs](https://docs.rapidapi.com/docs/additional-request-headers) · [API.market authentication setup](https://docs.api.market/seller-docs/importing-an-api-source#step-5--configure-authentication)
2. Update the matching production secret (`RAPIDAPI_PROXY_SECRET` or `API_MARKET_PROXY_SECRET`) and restart or redeploy every backend instance so it loads the new value. Requests from the marketplace being rotated return `401` wherever the provider and backend values differ.
3. Call a lottery endpoint through the affected marketplace to verify the new credential works. Check that the other marketplace still succeeds with its existing credential.

### Revoke a credential

1. Set the affected marketplace's production secret to an empty value and restart or redeploy every backend instance.
2. Verify that requests using the revoked credential receive `401` from the backend and that the other marketplace can still call a lottery endpoint.


## Stack
This project uses the following libraries:
* [FastAPI](https://fastapi.tiangolo.com/)
* [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
* [SQLAlchemy](https://www.sqlalchemy.org/)
* [alembic](https://alembic.sqlalchemy.org/en/latest/)
* [APScheduler](https://apscheduler.readthedocs.io/en/3.x/index.html)

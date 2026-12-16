# Tariff Lab

A mobile plan finder for an engineering workshop in Armenia. All offers and prices are fictional. There are no real customer records or billing services.

## Run locally

Use Python 3.9+ and Node.js 20+ from the project root. The app uses the Python standard library.

    python3 -m unittest discover -s tests -v
    node --check frontend/app.js
    python3 app.py

Open http://127.0.0.1:8080/ and select 20 GB and 500 minutes with roaming off. Sevan should be the best match at 3,500 AMD. Stop the server with Ctrl+C.

## Build the static site

    python3 app.py --build

Open dist/index.html or inspect dist/api/plans.json. The build recreates the catalog from db/ and the query in api/plans.py. Keep generated dist/ files out of Git.

## Workshop

Follow the participant guide. You will write the pipeline, release policy, AI review instructions and tests, and configure GitHub yourself. Keep keys and private data out of this folder.

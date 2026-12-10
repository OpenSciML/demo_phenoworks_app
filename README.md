# PhenoWorks delegated upload demo

A small [Gradio](https://www.gradio.app/) application that demonstrates how a
trusted backend can request scoped access for a PhenoWorks user, browse that
user's projects, studies, and datasets, and upload an RGB image with live,
server-acknowledged progress.

The integration secret stays on the server running this app. It is never sent
to the browser. This is a demonstration of backend delegation, not a complete
end-user authentication system.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- A running PhenoWorks deployment
- A PhenoWorks trusted integration with these delegated scopes:
  `projects:read`, `experiments:read`, `datasets:read`, and `files:upload`
- A user grant allowing that integration to act with those scopes

This checkout currently uses the unreleased integration support from an
editable PhenoWorks SDK source tree. Keep the repositories adjacent:

```text
open-source/
├── phenoworks/
└── demo_phenoworks_app/
```

The path is declared in `pyproject.toml`. Once the integration SDK changes are
released, the local `[tool.uv.sources]` override can be removed and the demo can
use the published `phenoworks-sdk` package directly.

## Configure

Copy the example environment file and replace every placeholder:

```bash
cp .env.example .env
```

```dotenv
PHENOWORKS_URL=http://localhost:9000/api
PHENOWORKS_APPLICATION_SECRET=replace-with-your-integration-secret
PHENOWORKS_USER_EMAIL=user@example.org
```

`PHENOWORKS_APPLICATION_SECRET` is sensitive. Keep `.env` local and rotate the
credential immediately if it is ever exposed.

The email address is demo identity input. A production application should take
the identity from its authenticated server-side session rather than trusting a
browser-provided email address.

## Run the web app

```bash
uv sync
uv run python main.py
```

Open the local URL printed by Gradio. Select a project, study, dataset, and
image, then choose **Upload image**. The progress indicator reports bytes that
the resumable upload server has committed.

## API usage examples

`api_usage.py` contains two reusable functions:

- `list_projects()` requests delegated `projects:read` access and returns the
  projects visible to the configured user.
- `list_data_products_and_modalities()` uses delegated `catalogs:read` access
  and returns the server's upload catalogs.

On a PhenoWorks server that supports `catalogs:read`, open
**Administration → Integrations**. Enable **Read projects** and
**Read modalities and data products** on the integration. For **Selected users**,
enable both permissions on the grant for `PHENOWORKS_USER_EMAIL` as well.

Run both examples without starting the web interface. The script uses the URL,
integration secret, and user email from the configuration above and requests
one delegated token for all three reads. A personal API key is unnecessary.

```bash
uv run python api_usage.py
```

The command prints `projects`, `modalities`, and `data_products` as JSON. Data
products include their accepted file extensions and whether they require a
sensor modality.

## Validate

Run the repository checks before publishing changes:

```bash
make check
```

The check verifies the lockfile and compiles all Python entry points.

## Security notes

- Run this app only on a trusted backend; never embed the integration secret in
  frontend JavaScript.
- Request only the scopes needed for a workflow.
- Treat delegated access tokens and resumable upload URLs as credentials.
- Do not commit `.env`, local IDE state, virtual environments, or cache files.

## License

No license has been selected yet. Add a `LICENSE` file before distributing or
accepting contributions to this repository.

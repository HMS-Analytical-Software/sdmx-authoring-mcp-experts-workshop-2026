# FMR integration sandbox

This directory provides a standalone Fusion Metadata Registry (FMR) environment for local and cloud-agent integration testing. It uses public container images and does not require the sibling `sdmx-lab` repository or a private registry login.

## Prerequisites

- Docker Engine with Compose v2
- `uv` and Python 3.12+
- Ports `5000` available by default

## Commands

From the repository root:

```bash
./sandbox/run.sh up
./sandbox/run.sh health
./sandbox/run.sh test
./sandbox/run.sh logs
./sandbox/run.sh reset
./sandbox/run.sh down
```

`test` removes the previous sandbox state, starts a clean FMR installation, runs `pytest` with `FMR_REQUIRED=1`, prints container logs on failure, and removes the sandbox afterward. Pass pytest arguments after `test`:

```bash
./sandbox/run.sh test -q
./sandbox/run.sh test tests/test_codelists.py -v
```

`reset` permanently removes FMR database state before recreating the services. `down` stops containers but retains volumes.

## Configuration

Defaults target a local evaluation environment:

- FMR base URL: `http://localhost:5000`
- Username: `demo`
- Password: `password`

These are development-only credentials. Override them with `FMR_PORT`, `FMR_TEST_USER`, and `FMR_TEST_PASSWORD`. `FMR_SANDBOX_IMAGE_REPOSITORY` and `FMR_SANDBOX_VERSION`
can override the FMR image when testing another version; the default remains
pinned independently of any labspace `FMR_VERSION` setting.

`test` uses a unique Compose project and an available host port for each
invocation so concurrent agents do not share, delete, or bind the same resources.
Set `FMR_SANDBOX_PROJECT_NAME` to use a
stable project name intentionally; the `up`, `reset`, `health`, `logs`, and
`down` commands otherwise share the default `sdmx-authoring-fmr` project.

The sandbox includes a small FMR backup that provides the standard agency
baseline required by the integration fixtures. Dynamic test artifacts are
created with UUID-scoped ids, and `reset` returns the database to that seeded
baseline.

## Troubleshooting

```bash
./sandbox/run.sh logs --tail=200
./sandbox/run.sh logs -f fmr fmrbootstrap fmr_db
./sandbox/run.sh reset
```

The FMR service is healthy only after bootstrap has completed and `/ws/fusion/info/product` responds successfully. A failed required integration run never counts as a pass merely because FMR was unavailable.

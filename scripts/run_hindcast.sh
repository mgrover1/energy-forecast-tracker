#!/usr/bin/env bash
# Entry point for the cloud hindcast job. Fails fast until dataset locations are set.
set -euo pipefail
exec energytracker hindcast "$@"

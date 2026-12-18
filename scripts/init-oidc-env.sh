#!/usr/bin/env bash
# Write .env (mode 600) for docker-compose.override.yml: NETBOX_OIDC_SECRET, the client secret of the Authentik OIDC
# application "netbox", copied from the showroom-identity .env (same variable name). Other lines of .env are kept.
# Prints no secret.
# Usage: scripts/init-oidc-env.sh   (IDENTITY_ENV: path of the showroom-identity .env, default ../showroom-identity/.env)
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
env_file="${here}/.env"
identity_env="${IDENTITY_ENV:-${here}/../showroom-identity/.env}"

[[ -r "${identity_env}" ]] || { echo "cannot read ${identity_env} (set IDENTITY_ENV)" >&2; exit 1; }

# Values are in double quotes (lab .env rules)
secret="$(sed -n 's/^NETBOX_OIDC_SECRET="\(.*\)"$/\1/p' "${identity_env}" | head -n 1)"
[[ -n "${secret}" ]] || { echo "NETBOX_OIDC_SECRET missing in ${identity_env} (run showroom-identity/scripts/init-env.sh)" >&2; exit 1; }

umask 077
touch "${env_file}"
chmod 600 "${env_file}"
tmp="$(mktemp "${env_file}.XXXXXX")"
grep -v '^NETBOX_OIDC_SECRET=' "${env_file}" > "${tmp}" || true
printf 'NETBOX_OIDC_SECRET="%s"\n' "${secret}" >> "${tmp}"
mv "${tmp}" "${env_file}"
echo ".env: NETBOX_OIDC_SECRET written"

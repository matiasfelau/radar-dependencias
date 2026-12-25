#!/usr/bin/env bash
# Con el compose levantado y la base vacía: registra los archivos de examples/ y
# comprueba que haya alertas de PyPI y de npm. Consulta el OSV real.
set -euo pipefail

api=http://localhost:8000/api/v1
password=$(docker compose logs backend | grep -oP 'password=\K\S+' | head -n 1)
credentials=$(jq -n --arg password "$password" '{username: "admin", password: $password}')
token=$(curl -sSf --json "$credentials" "$api/auth/login" | jq -r .access_token)

for file in requirements.txt package.json; do
  project="ejemplo-${file%.*}"
  key=$(curl -sSf -H "Authorization: Bearer $token" --json "{\"project_name\": \"$project\"}" \
    "$api/projects" | jq -r .api_key)
  curl -sSf -H "X-API-Key: $key" -F "project_name=$project" -F environment=Production \
    -F "dependency_file=@examples/$file" "$api/projects/register" | jq -c .
done

alerts=$(curl -sSf -H "Authorization: Bearer $token" "$api/alerts/active")
jq -r '.items[] | select(.has_vulnerability) | [.dependency_source, .package_name, .max_severity] | @tsv' <<<"$alerts"
for package in django lodash; do
  jq -e --arg package "$package" \
    'any(.items[]; .package_name == $package and .has_vulnerability)' <<<"$alerts" >/dev/null ||
    { echo "Falta la alerta de $package"; exit 1; }
done
curl -sSf -o /dev/null http://localhost:5173/
echo "OK"

#!/usr/bin/env bash
set -euo pipefail
umask 077

app_dir=/opt/xuong-net
config_dir=/etc/xuong-net
container=xuong-net-web
previous=xuong-net-web-previous
repo="$app_dir/source.git"
app_env="$config_dir/app.env"
public_host=$(sed -n 's/^XUONG_PUBLIC_HOST=//p' "$app_env")
database=$(sed -n 's/^XUONG_DB_NAME=//p' "$app_env")
[[ "$database" =~ ^[a-zA-Z0-9_]+$ && -n "$public_host" ]]

exec 9>/run/lock/xuong-net-release.lock
flock -n 9 || exit 0

export GIT_SSH_COMMAND="ssh -i $config_dir/github-read -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=$config_dir/github-known-hosts -o StrictHostKeyChecking=yes -o ConnectTimeout=10"
if [[ ! -d "$repo" ]]; then
  git init --bare "$repo"
fi
git -C "$repo" fetch --no-tags git@github.com:KelvintranHC/QuanLyXuongThietKe.git +refs/heads/main:refs/heads/main
revision=$(git -C "$repo" rev-parse refs/heads/main)
current=$(docker inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$container")
[[ "$revision" != "$current" ]] || exit 0

workspace=$(mktemp -d "$app_dir/build.XXXXXXXX")
trap 'rm -rf -- "$workspace"' EXIT
git -C "$repo" archive "$revision" | tar -x -C "$workspace"
image="xuong-net:$revision"
docker build --label "org.opencontainers.image.revision=$revision" --tag "$image" "$workspace"
docker run --rm --network host --env-file "$config_dir/release-test.env" "$image" \
  python manage.py test --settings=config.settings --noinput
manage() {
  docker run --rm --network host --env-file "$app_env" "$image" python manage.py "$@"
}
manage check
manage makemigrations --check --dry-run
if ! manage migrate --check; then
  backup_dir=/var/backups/xuong-net/releases
  install -d -m 700 "$backup_dir"
  backup="$backup_dir/$(date -u +%Y%m%dT%H%M%SZ)-$revision.sql.gz"
  mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF --databases "$database" | gzip > "$backup.partial"
  gzip -t "$backup.partial"
  mv "$backup.partial" "$backup"
  manage migrate --noinput
fi

if docker inspect "$previous" >/dev/null 2>&1; then
  docker rm "$previous" >/dev/null
fi
candidate=$(docker create --network host --restart unless-stopped --env-file "$app_env" \
  --volume /var/lib/xuong-net/media:/app/media "$image")
rollback() {
  trap - ERR
  docker rm -f "$candidate" >/dev/null
  if docker inspect "$previous" >/dev/null 2>&1; then
    docker rename "$previous" "$container"
    docker start "$container" >/dev/null
  fi
  exit 1
}
trap rollback ERR
docker rename "$container" "$previous"
docker stop --time 15 "$previous" >/dev/null
docker rename "$candidate" "$container"
docker start "$container" >/dev/null

ready=0
for attempt in {1..15}; do
  status=$(curl --silent --max-time 2 --output /dev/null --write-out '%{http_code}' \
    --header "X-Xuong-External-Host: $public_host" --header 'X-Xuong-External-Proto: https' \
    http://127.0.0.1:8010/dang-nhap/ || true)
  if [[ "$status" == 200 ]]; then
    ready=1
    break
  fi
  sleep 1
done
[[ "$ready" == 1 ]]
trap - ERR
printf 'Thời Trang Bespoke đang chạy phiên bản %s\n' "$revision"

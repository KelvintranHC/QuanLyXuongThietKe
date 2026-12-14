#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -f .local/runtime.env && -x .local/mysql/bin/mysqld && -d .local/mysql-data ]]; then
  set -a
  source .local/runtime.env
  set +a
  admin=(.local/mysql/bin/mysqladmin "--defaults-file=$PWD/.local/mysql-admin.cnf")
  if ! "${admin[@]}" ping --silent; then
    .local/mysql/bin/mysqld --no-defaults \
      --basedir="$PWD/.local/mysql" --datadir="$PWD/.local/mysql-data" \
      --bind-address=127.0.0.1 --port="$XUONG_DB_PORT" --mysqlx=0 \
      --pid-file="$PWD/.local/mysql.pid" --socket=/tmp/xuong-net-33317.sock \
      --log-error="$PWD/.local/mysql.log" --daemonize
  fi
elif [[ -f .env ]]; then
  set -a
  source .env
  set +a
else
  printf '%s\n' 'Chưa có cấu hình MySQL. Xem README.md để thiết lập.'
  exit 1
fi

.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py seed_demo
exec .venv/bin/python manage.py runserver 127.0.0.1:8000

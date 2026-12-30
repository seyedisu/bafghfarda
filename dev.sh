#!/usr/bin/env bash
# اسکریپت ساده برای کار با محیط محلی
set -euo pipefail
cd "$(dirname "$0")"

COMPOSE="docker compose -f docker-compose.local.yml"

case "${1:-up}" in
  up)
    $COMPOSE up -d --build
    echo "سایت محلی بالا آمد: http://localhost:8080"
    ;;
  down)
    $COMPOSE down
    ;;
  logs)
    $COMPOSE logs -f "${2:-backend}"
    ;;
  shell)
    $COMPOSE exec backend python manage.py shell
    ;;
  seed)
    echo "در حال ریختن داده واقعی در دیتابیس محلی ..."
    gunzip -c backups/prod-seed.sql.gz | $COMPOSE exec -T db psql -U bafghefarda -d bafghefarda -v ON_ERROR_STOP=1
    echo "داده واقعی وارد شد."
    ;;
  backup-seed)
    echo "در حال گرفتن نسخه پشتیبان خواندنی از دیتابیس سرور ..."
    mkdir -p backups
    ssh bafghefarda@bafghefarda.ir 'docker exec postgres pg_dump -U bafghefarda -d bafghefarda --no-owner --clean --if-exists' | gzip > backups/prod-seed.sql.gz
    echo "فایل backups/prod-seed.sql.gz ساخته شد."
    ;;
  *)
    echo "استفاده: ./dev.sh [up|down|logs|shell|seed|backup-seed]"
    exit 1
    ;;
esac

# -*- coding: utf-8 -*-
"""Включает/выключает серверные логи бакета сайта.

    $env:YC_S3_KEY_ID='...'; $env:YC_S3_SECRET='...'
    python tools/toggle_s3_logs.py            # показать текущее состояние
    python tools/toggle_s3_logs.py --on
    python tools/toggle_s3_logs.py --off      # выключить, когда разбор закончен

Логи идут в отдельный бакет aitherapist-ru-logs (префикс logs/, lifecycle 14 дней),
поэтому deploy_s3.py --prune их не тронет.

⚠️ Тарификация: отдельной платы за логирование у Object Storage НЕТ — платятся
только хранение и операции, и то в пределах бесплатных порогов (1 ГБ·месяц,
10 тыс. PUT, 100 тыс. GET). Это НЕ «Cloud CDN. Log export» за 5490 ₽/мес —
у того единица instance*month и списание целым месяцем при включении.
"""
import argparse, os, sys

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    sys.exit("Нужен boto3:  pip install boto3")

SRC = os.environ.get("YC_S3_BUCKET", "aitherapist.ru")
DST = os.environ.get("YC_S3_LOG_BUCKET", "aitherapist-ru-logs")
PREFIX = "logs/"


def client():
    kid, sec = os.environ.get("YC_S3_KEY_ID"), os.environ.get("YC_S3_SECRET")
    if not (kid and sec):
        sys.exit("Нет YC_S3_KEY_ID / YC_S3_SECRET в окружении.")
    return boto3.client("s3", endpoint_url="https://storage.yandexcloud.net",
                        region_name="ru-central1",
                        aws_access_key_id=kid, aws_secret_access_key=sec)


def state(s3):
    try:
        return s3.get_bucket_logging(Bucket=SRC).get("LoggingEnabled")
    except ClientError as e:
        return {"ошибка": e.response["Error"]["Code"]}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--on", action="store_true")
    g.add_argument("--off", action="store_true")
    a = ap.parse_args()
    s3 = client()

    if a.on:
        s3.put_bucket_logging(Bucket=SRC, BucketLoggingStatus={
            "LoggingEnabled": {"TargetBucket": DST, "TargetPrefix": PREFIX}})
        print("включено ->", DST + "/" + PREFIX)
    elif a.off:
        s3.put_bucket_logging(Bucket=SRC, BucketLoggingStatus={})
        print("выключено")

    print("сейчас:", state(s3) or "логирование выключено")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

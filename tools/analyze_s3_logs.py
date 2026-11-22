# -*- coding: utf-8 -*-
"""Разбирает серверные логи бакета — кто ходит по сайту.

Заведено 30.08.2026, чтобы опознать краулер, который с 26.08 даёт ~65% визитов
в Метрике (подпись — Google Chrome 125, 0 секунд, 100% отказов). Метрика имени
не показывает: ни User-Agent, ни IP в её интерфейсе нет.

    $env:YC_S3_KEY_ID='...'; $env:YC_S3_SECRET='...'
    python tools/analyze_s3_logs.py            # сводка за всё, что скопилось
    python tools/analyze_s3_logs.py --raw 5    # + 5 сырых строк, чтобы свериться

⚠️ Логи пишутся РАЗ В ЧАС и «полнота и своевременность доставки не гарантируются»
(справка Object Storage). Сразу после включения бакет пуст — это нормально.

⚠️ Логи включены временно. Выключить: tools/toggle_s3_logs.py --off
Бакет aitherapist-ru-logs чистится сам (lifecycle: удаление через 14 дней).

⚠️ В origin приходит запрос от CDN-узла, поэтому поле с адресом — это адрес CDN,
а не посетителя. User-Agent и путь при этом настоящие: для опознания краулера
хватает их.
"""
import argparse, collections, io, json, os, re, sys

try:
    import boto3
except ImportError:
    sys.exit("Нужен boto3:  pip install boto3")

ENDPOINT = "https://storage.yandexcloud.net"
BUCKET = os.environ.get("YC_S3_LOG_BUCKET", "aitherapist-ru-logs")
PREFIX = "logs/"


def client():
    kid, sec = os.environ.get("YC_S3_KEY_ID"), os.environ.get("YC_S3_SECRET")
    if not (kid and sec):
        sys.exit("Нет YC_S3_KEY_ID / YC_S3_SECRET в окружении.")
    return boto3.client("s3", endpoint_url=ENDPOINT, region_name="ru-central1",
                        aws_access_key_id=kid, aws_secret_access_key=sec)


def records(s3):
    """Отдаёт записи лога. Формат — JSON-строки; при смене формата не падаем."""
    token, files, bad = None, 0, 0
    while True:
        kw = {"Bucket": BUCKET, "Prefix": PREFIX, "MaxKeys": 1000}
        if token:
            kw["ContinuationToken"] = token
        page = s3.list_objects_v2(**kw)
        for obj in page.get("Contents", []):
            files += 1
            body = s3.get_object(Bucket=BUCKET, Key=obj["Key"])["Body"].read()
            for line in body.decode("utf-8", "replace").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except ValueError:
                    bad += 1
                    yield {"_raw": line}
        if not page.get("IsTruncated"):
            break
        token = page.get("NextContinuationToken")
    print("файлов лога: %d, нераспознанных строк: %d\n" % (files, bad), file=sys.stderr)


def field(rec, *names):
    for n in names:
        if n in rec:
            return rec[n]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=int, default=0, help="показать N сырых записей")
    a = ap.parse_args()

    s3 = client()
    ua = collections.Counter()
    path = collections.Counter()
    ua_paths = collections.defaultdict(set)
    status = collections.Counter()
    feed_ua = collections.Counter()
    raw_shown = 0
    total = 0

    for rec in records(s3):
        total += 1
        if a.raw and raw_shown < a.raw:
            print(json.dumps(rec, ensure_ascii=False)[:900]); raw_shown += 1
        u = field(rec, "user_agent", "http_user_agent", "userAgent") or "—"
        p = field(rec, "request_path", "object_key", "key", "requestPath") or "—"
        st = field(rec, "status", "http_status") or "—"
        ua[u] += 1
        path[p] += 1
        status[str(st)] += 1
        ua_paths[u].add(p)
        if "dzen.xml" in str(p):
            feed_ua[u] += 1

    print("=" * 78)
    print("всего записей: %d" % total)

    print("\n--- КТО (top User-Agent, и сколько РАЗНЫХ страниц открыл)")
    for u, c in ua.most_common(15):
        print("  %6d запросов / %4d стр.  %s" % (c, len(ua_paths[u]), u[:96]))

    print("\n--- КТО ЧИТАЕТ ЛЕНТУ /dzen.xml  (главный вопрос)")
    if feed_ua:
        for u, c in feed_ua.most_common(10):
            print("  %6d  %s" % (c, u[:96]))
    else:
        print("  за период ленту никто не запрашивал")

    print("\n--- ЧТО (top путей)")
    for p, c in path.most_common(15):
        print("  %6d  %s" % (c, str(p)[:96]))

    print("\n--- КОДЫ ОТВЕТА")
    for st, c in status.most_common(12):
        print("  %6d  %s" % (c, st))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

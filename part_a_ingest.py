"""Offline ticket ingestion with retry, de-duplication and audit counters."""
import json
import os
import time
import requests
from mock_api import MockTicketAPI


def fetch_all(api, per_page=50, sleep=time.sleep):
    token = os.environ.get('CARE_API_TOKEN', 'demo-key')
    headers = {'Authorization': 'Bearer ' + token}
    rows, seen, waits = [], set(), []
    stats = dict(raw_rows_fetched=0, unique_tickets=0, duplicates_removed=0,
                 api_calls=0, pages_with_data=0, rate_limited_429=0,
                 timeouts=0, simulated_wait_seconds=0)
    page = 1
    while True:
        failures = 0
        while True:
            stats['api_calls'] += 1
            try:
                response = api.get(page=page, per_page=per_page, headers=headers)
            except requests.exceptions.Timeout:
                stats['timeouts'] += 1
                failures += 1
                if failures >= 5:
                    raise RuntimeError('Too many failures on page %s' % page)
                seconds = 2 ** (failures - 1)
                waits.append(seconds)
                sleep(seconds)
                continue
            if response.status_code == 429:
                stats['rate_limited_429'] += 1
                failures += 1
                if failures >= 5:
                    raise RuntimeError('Too many failures on page %s' % page)
                seconds = float(response.headers.get('Retry-After', 2 ** (failures - 1)))
                waits.append(seconds)
                sleep(seconds)
                continue
            if response.status_code in (400, 401):
                raise RuntimeError('HTTP %s' % response.status_code)
            if not response.ok:
                raise RuntimeError('HTTP %s' % response.status_code)
            batch = response.json()
            break
        if not batch:
            break
        stats['pages_with_data'] += 1
        stats['raw_rows_fetched'] += len(batch)
        for row in batch:
            if row['ticket_id'] not in seen:
                rows.append(row)
                seen.add(row['ticket_id'])
        page += 1
    stats['unique_tickets'] = len(rows)
    stats['duplicates_removed'] = stats['raw_rows_fetched'] - len(rows)
    stats['simulated_wait_seconds'] = int(sum(waits))
    return rows, stats


def main():
    os.makedirs('outputs', exist_ok=True)
    rows, stats = fetch_all(MockTicketAPI(), sleep=lambda seconds: None)
    fresh = MockTicketAPI()
    response = fresh.get(headers={})
    stats['auth_failure_status'] = response.status_code
    stats['auth_failure_retried'] = False
    with open('outputs/ingest_report.json', 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2)
    return rows


if __name__ == '__main__':
    main()

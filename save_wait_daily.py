#!/usr/bin/env python3
"""Save daily wait stats for TDL/TDS from ThemeParks.wiki history/daily.
Usage: save_wait_daily.py [YYYY-MM-DD ...]  (default: yesterday JST)
Appends to wait_daily.csv, raw JSON in wait_raw/. Skips dates already saved.
"""
import json, csv, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE, 'wait_daily.csv')
RAW_DIR = os.path.join(BASE, 'wait_raw')
PARKS = {
    'TDL': '3cc919f1-d16d-43e0-8c3f-1dd269bd1a42',
    'TDS': '67b290d5-3478-4f23-b601-2f8fb71ba803',
}
HEADER = ['date','weekday','park','attraction_id','name_en','max','mean','p50','p90','min','down_minutes','operating_minutes']
WEEKDAY = '月火水木金土日'

def fetch(park_id, date):
    url = f'https://api.themeparks.wiki/v1/entity/{park_id}/history/daily?date={date}'
    req = urllib.request.Request(url, headers={'User-Agent': 'disney-navi-personal'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def main():
    jst = timezone(timedelta(hours=9))
    dates = sys.argv[1:] or [(datetime.now(jst) - timedelta(days=1)).strftime('%Y-%m-%d')]
    os.makedirs(RAW_DIR, exist_ok=True)
    existing = set()
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                existing.add((row['date'], row['park']))
    new_rows = []
    for date in dates:
        wd = WEEKDAY[datetime.strptime(date, '%Y-%m-%d').weekday()]
        for park, pid in PARKS.items():
            if (date, park) in existing:
                print(f'skip {date} {park} (already saved)')
                continue
            data = fetch(pid, date)
            with open(os.path.join(RAW_DIR, f'{date}_{park.lower()}_daily.json'), 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
            count = 0
            for e in data.get('entities', []):
                days = e.get('days') or []
                if not days:
                    continue
                iph = days[0].get('inParkHours') or {}
                st = iph.get('standby')
                if not st:
                    continue
                new_rows.append([date, wd, park, e.get('id'), e.get('name'),
                                 st.get('max'), st.get('mean'), st.get('p50'), st.get('p90'), st.get('min'),
                                 iph.get('downMinutes'), iph.get('operatingMinutes')])
                count += 1
            print(f'{date} {park}: {count} attractions')
    if new_rows:
        write_header = not os.path.exists(CSV_PATH)
        with open(CSV_PATH, 'a', encoding='utf-8', newline='') as f:
            if write_header:
                f.write('﻿')
            w = csv.writer(f, lineterminator='\r\n')
            if write_header:
                w.writerow(HEADER)
            w.writerows(new_rows)
    print(f'total new rows: {len(new_rows)}')

if __name__ == '__main__':
    main()

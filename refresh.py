"""Publish aggregate counts only. Do not copy contact or free text fields."""
import csv
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from urllib.request import Request, urlopen

url = 'https://radar.leaddi.com/bids/notices.json'
with urlopen(Request(url, headers={'User-Agent':'LeaddiPublicData/1.0'}), timeout=30) as response:
    data = json.loads(response.read(5_000_000))
now = int(time.time())
if not 0 <= now-data['updated'] < 36*3600:
    raise ValueError('Stale source')
today = datetime.fromtimestamp(now, timezone.utc).date()
counts = Counter()
seen = set()
for row in data['rows']:
    key, trade, state = row[:3]
    if not (re.fullmatch('[a-f0-9]{32}',key) and re.fullmatch('[0-9]{6}',trade) and re.fullmatch('[A-Z]{2}',state)):
        raise ValueError('Invalid source')
    if row[5] > now and key not in seen:
        counts[state,trade] += 1
        seen.add(key)
if not counts:
    raise ValueError('Empty snapshot')
with open('federal-bids.csv','w',newline='') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['snapshot_date_utc','work_location','naics','upcoming_notices','review_url'])
    for (state, trade), count in sorted(counts.items()):
        writer.writerow([today,state,trade,count,f'https://radar.leaddi.com/bids?trade={trade}&state={state}&via=GitHub'])

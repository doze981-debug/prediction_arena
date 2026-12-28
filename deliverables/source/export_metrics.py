import csv
import json
from pathlib import Path

run = Path('results/real-b2460616732e1c76')
def read(name):
    with (run / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))

point = read('point_metrics.csv')
trading = read('trading_metrics.csv')
probability = read('probabilistic_metrics.csv')
review = json.loads(Path('reports/real-b2460616732e1c76/statistical_review.json').read_text())
audit = json.loads(Path('reports/real-b2460616732e1c76/integrity_audit.json').read_text())
Path(__file__).with_name('metrics.json').write_text(json.dumps({
    'point': point, 'trading': trading, 'probability': probability,
    'winner': review['winner'], 'audit': audit['status'], 'checks': len(audit['checks'])
}, ensure_ascii=False, indent=2), encoding='utf-8')

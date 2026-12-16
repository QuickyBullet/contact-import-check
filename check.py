"""Offline preview for a four-column contact import. Python 3.11+, standard library."""
import argparse
import csv
from collections import defaultdict
from html import escape
from pathlib import Path
import re
from string import Template

ROOT = Path(__file__).resolve().parent
FIELDS = ['id', 'name', 'email', 'company']
DECISIONS = ['Ready', 'Skip', 'Review']


def read_contacts(path):
    rows, seen = [], set()
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError(f'{path.name} must start with {",".join(FIELDS)}')
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f'{path.name}, line {reader.line_num}: wrong field count')
            for key, value in row.items():
                if value.strip().startswith(('=', '+', '-', '@')) or any(ord(c) < 32 for c in value):
                    raise ValueError(f'{path.name}, line {reader.line_num}: unsupported characters in {key}')
                row[key] = value.strip()
            if not row['id'] or row['id'].casefold() in seen:
                raise ValueError(f'{path.name}, line {reader.line_num}: missing or repeated row ID')
            seen.add(row['id'].casefold())
            rows.append(row)
    return rows


def valid_address(value):
    """Conservative ASCII format screen. Does not test delivery or ownership."""
    if not value.isascii() or len(value) > 254 or value.count('@') != 1:
        return False
    local, domain = value.lower().split('@')
    labels = domain.split('.')
    return bool(0 < len(local) <= 64 and not local.startswith('.') and not local.endswith('.')
                and '..' not in local and re.fullmatch(r"[a-z0-9._%+'-]+", local)
                and len(labels) >= 2 and re.fullmatch('[a-z]{2,63}', labels[-1])
                and all(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x) for x in labels))


def identity(row):
    return tuple(' '.join(row[k].split()).casefold() for k in ('name', 'company'))


def assess(current, incoming):
    existing, batch, addresses = defaultdict(list), defaultdict(list), defaultdict(set)
    for group, data in ((existing, current), (batch, incoming)):
        for row in data:
            address = row['email'].lower()
            group[address].append(row)
            if all(identity(row)):
                addresses[identity(row)].add(address)

    first_ids = {email:min(r['id'] for r in rows) for email,rows in batch.items()}
    conflicts = {email for email,rows in batch.items() if len({identity(r) for r in rows}) > 1}

    def decide(row):
        email = row['email'].lower()
        old = existing[email]
        if not email:
            return 'Review', 'Missing email. Ask for a contact address.'
        if not valid_address(email):
            return 'Review', 'Email format needs a manual check.'
        if len(old) > 1:
            return 'Review', 'Multiple existing contacts use this email.'
        if not all(identity(row)):
            return 'Review', 'Missing name or company.'
        if email in conflicts:
            return 'Review', 'Different details share this email in the incoming file.'
        if old and identity(old[0]) != identity(row):
            return 'Review', 'Details differ from current record ' + old[0]['id'] + '. Keep it unchanged.'
        if len(addresses[identity(row)]) > 1:
            return 'Review', 'Same name and company with another email. Check both.'
        if old:
            return 'Skip', 'Already present as ' + old[0]['id'] + '.'
        if first_ids[email] != row['id']:
            return 'Skip', 'Same details as incoming row ' + first_ids[email] + '.'
        return 'Ready', 'New email with no conflicting details.'

    results = []
    for row in incoming:
        status, reason = decide(row)
        results.append(dict(row, decision=status, reason=reason))
    return results


def render(rows, origin='Local file preview'):
    counts = {key.lower(): sum(r['decision'] == key for r in rows) for key in DECISIONS}
    fragments = []
    for row in rows:
        data = {k: escape(v) for k,v in row.items()}
        data['tag'] = data['decision'].lower()
        data['email'] = data['email'] or 'No email'
        fragments.append(('<tr data-outcome="{tag}"><td>{id}</td>'
                          '<td><b>{name}</b><small>{email}</small></td><td>{company}</td>'
                          '<td><span class="{tag}">{decision}</span></td><td>{reason}</td></tr>').format(**data))
    return Template((ROOT/'report.html.in').read_text(encoding='utf-8')).substitute(
        total=len(rows), rows='\n'.join(fragments), origin=escape(origin), **counts)


def run(current_path, incoming_path, output):
    current, incoming = read_contacts(current_path), read_contacts(incoming_path)
    if not incoming:
        raise ValueError('No incoming contacts to check')
    rows = assess(current, incoming)
    example = (current_path.resolve() == ROOT/'example/current.csv' and
               incoming_path.resolve() == ROOT/'example/incoming.csv')
    html = render(rows, 'Synthetic data · Sample batch' if example else 'Local file preview')
    output.mkdir(exist_ok=False)
    for name, fields, selected in (
        ('ready.csv', FIELDS, [r for r in rows if r['decision'] == 'Ready']),
        ('review.csv', FIELDS + ['reason'], [r for r in rows if r['decision'] == 'Review']),
        ('decisions.csv', FIELDS + ['decision','reason'], rows),
    ):
        with (output/name).open('x', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fields, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(selected)
    (output/'report.html').write_text(html, encoding='utf-8')
    return {s:sum(r['decision'] == s for r in rows) for s in DECISIONS}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--current', type=Path, default=ROOT/'example/current.csv')
    parser.add_argument('--incoming', type=Path, default=ROOT/'example/incoming.csv')
    parser.add_argument('--out', type=Path, default=ROOT/'preview')
    args = parser.parse_args()
    print(run(args.current, args.incoming, args.out))

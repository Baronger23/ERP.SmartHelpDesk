"""Compare role assignments with the pre-migration private backup, without restoring it."""
import gzip
import json
import re
from pathlib import Path
import frappe

OUT = Path(__file__).resolve().parent.parent
backup = Path('/home/viettrung1404/frappe-bench/sites/shd.localhost/private/backups/20261212_163131-shd_localhost-database.sql.gz')
frappe.init(site='shd.localhost', sites_path='.')
frappe.connect()
try:
    columns = [row[0] for row in frappe.db.sql('SHOW COLUMNS FROM `tabHas Role`')]
    old_rows = []
    statement = []
    collecting = False
    with gzip.open(backup, 'rt') as stream:
        for line in stream:
            if line.startswith('INSERT INTO `tabHas Role`'):
                collecting = True
                statement.append(line.split('VALUES',1)[1])
            elif collecting:
                statement.append(line)
            if collecting and line.rstrip().endswith(';'):
                break
    current = None
    for match in re.finditer(r"'(?:\\.|''|[^'\\])*'|NULL|-?\d+(?:\.\d+)?|[(),]", ''.join(statement)):
        token = match.group()
        if token == '(':
            current = []
        elif token == ')':
            if len(current) != len(columns):
                raise ValueError('Backup/current role column count mismatch')
            old_rows.append(dict(zip(columns,current)))
            current = None
        elif token != ',' and current is not None:
            current.append(None if token=='NULL' else token[1:-1].replace("\\'", "'").replace('\\\\','\\') if token.startswith("'") else token)
    if not old_rows:
        raise ValueError('Role assignments not found in backup')
    new_rows = frappe.db.sql('SELECT * FROM `tabHas Role`',as_dict=True)
    def assignment(rows):
        return {(r['parenttype'],r['parent'],r['role']) for r in rows}
    old, new = assignment(old_rows), assignment(new_rows)
    def safe(rows):
        return [{'parenttype':typ,'parent':parent if typ=='Page' or parent.endswith('@example.invalid') or parent=='Administrator' else '[redacted]',
                 'role':role} for typ,parent,role in sorted(rows)]
    report = {'backup':str(backup),'before_count':len(old_rows),'after_count':len(new_rows),
              'assignments_unchanged':old==new,'added':safe(new-old),'removed':safe(old-new),
              'user_assignments_unchanged':{r for r in old if r[0]=='User'}=={r for r in new if r[0]=='User'},
              'changes_only_page_policy':all(r[0]=='Page' for r in old.symmetric_difference(new)),
              'note':'Page role assignments intentionally change to the new module policy; User role assignments are checked separately.'}
    (OUT/'role-preservation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
finally:
    frappe.db.rollback()
    frappe.destroy()

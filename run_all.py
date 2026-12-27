"""Runs the whole pipeline: cleaning -> margin -> 12 questions. Writes outputs/answers.json + outputs/*.csv"""
import duckdb, json, re, pandas as pd, os
os.makedirs('outputs', exist_ok=True)
con = duckdb.connect('zippto.duckdb')
for f in ['01_clean','02_margin']:
    con.execute(open(f'sql/{f}.sql').read())
blocks = re.split(r'-- name: (\w+)\n', open('sql/03_questions.sql').read())[1:]
ans = {}
for name, sql in zip(blocks[::2], blocks[1::2]):
    d = con.execute(sql.strip().rstrip(';')).df()
    ans[name] = {'sql': sql.strip(), 'result': json.loads(d.to_json(orient='records'))}
    print('\n##', name); print(d.to_string(index=False))
json.dump(ans, open('outputs/answers.json','w'), indent=1)

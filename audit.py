import sqlite3, json
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).parent
SEED=314159
N=1_500_000
MARKETS=['Canada','United States','United Kingdom','Eurozone']
ASSETS=['Government bonds','Equities','Corporate bonds']
CUTOFFS=[300,360,420]
def reference():
    totals=defaultdict(lambda:[0]*5)
    for i in range(N):
        o=750+(127*i+SEED)%1401
        r=80+(73*i+SEED)%521
        l=40+(113*i+SEED)%461
        r=min(r,o-l)
        t=240+(37*i+SEED)%241
        d=620+(109*i+SEED)%1301
        for cutoff in CUTOFFS:
            x=totals[i%4,i//4%3,cutoff]
            ret=l if t<=cutoff else 0
            short=max(0,d-(o-r-l+ret))
            for j,v in enumerate((1,d,int(short>0),short,ret)): x[j]+=v
    return totals
def main():
    sql=(ROOT/'audit.sql').read_text()
    setup,query=sql.rsplit('WITH cutoffs',1)
    db=sqlite3.connect(':memory:')
    db.executescript(setup)
    count, unique, minid, maxid=db.execute('SELECT COUNT(*),COUNT(DISTINCT instruction),MIN(instruction),MAX(instruction) FROM facts').fetchone()
    assert (count,unique,minid,maxid)==(N*4,N,0,N-1)
    bad=db.execute('SELECT COUNT(*) FROM (SELECT instruction FROM facts GROUP BY instruction HAVING COUNT(*)!=4 OR MIN(kind)!=0 OR MAX(kind)!=3)').fetchone()[0]
    assert bad==0
    rows=db.execute('WITH cutoffs'+query).fetchall()
    ref=reference()
    assert len(rows)==len(ref)==36
    for m,a,c,*values in rows: assert values==ref[m,a,c],(m,a,c,values,ref[m,a,c])
    fields=['market','asset','cutoff','instructions','dueShares','shortInstructions','shortShares','returnedShares']
    def group(c):
        rr=[r[3:] for r in rows if r[2]==c]
        return dict(zip(fields[3:],map(sum,zip(*rr))))
    cohorts=[dict(zip(fields,[MARKETS[m],ASSETS[a],c,*v])) for m,a,c,*v in rows]
    evidence=[]
    for m in range(4):
        for a in range(3):
            for i,o,r,l,t,d in db.execute('SELECT instruction,opening,reserved,loaned,recall,due FROM reconstructed WHERE market=? AND asset=? AND recall BETWEEN 301 AND 360 AND due>opening-reserved-loaned AND due<=opening-reserved ORDER BY instruction LIMIT 2',(m,a)):
                evidence.append(dict(instruction=f'SI-{i:07d}',market=MARKETS[m],asset=ASSETS[a],opening=o,reserved=r,loaned=l,recallMinute=t,due=d,baselineShortShares=max(0,d-o+r+l),extendedShortShares=max(0,d-o+r)))
    plan=[r[-1] for r in db.execute('EXPLAIN QUERY PLAN WITH cutoffs'+query)]
    output=dict(project='Settlement Inventory Lens',facts=count,instructions=unique,seed=SEED,grain='one opening, reservation, loan recall, or delivery-obligation fact per instruction',units='synthetic units of securities; not market value',cutoffs=CUTOFFS,markets=MARKETS,assets=ASSETS,baseline=group(300),comparison=group(360),totals={c:group(c) for c in CUTOFFS},cohorts=cohorts,evidence=evidence,checks=dict(sqlPythonParity='36 cohorts × 5 metrics',uniqueKey='instruction, kind',queryPlan=plan))
    (ROOT/'decisions.json').write_text(json.dumps(output,separators=(',',':'))+'\n')
    print(json.dumps({k:output[k] for k in ('facts','instructions','baseline','comparison','checks')},indent=2))
if __name__=='__main__': main()

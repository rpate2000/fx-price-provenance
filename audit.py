"""Fictional quote feeds for an illustrative reference-rate evidence control."""
import argparse, csv, json, sqlite3, statistics
from pathlib import Path

PAIRS={"USD/INR":83.2,"EUR/USD":1.083,"USD/JPY":149.4,"GBP/USD":1.276,"AUD/USD":.651,"USD/CAD":1.363}
FEEDS=[(chr(65+i),i//2 if i<4 else i-2, "core" if i<5 else "secondary") for i in range(8)]

def rows(days=30, pairs=PAIRS, length=241):
    for d in range(days):
        for pi,(pair,base) in enumerate(pairs.items()):
            # Keep tick size consistent across currencies as integer millionths.
            for s in range(length):
                for i,(feed,group,tier) in enumerate(FEEDS):
                    event=s-((d+pi+s+i*3)%7)
                    lag=(d*13+pi*17+s*7+i*11)%17
                    if (d+s)%59>=52 and i>=5: lag+=14
                    center=base*(1+d*.00003+(event-30)*.000001)
                    tilt=((i*17+event*7+pi*3+d*11)%61-30)*.000006
                    if i==4 and (s+d)%41>=34: tilt+=.0025
                    if d%6==0 and i in (2,3) and s%80>=62: tilt-=.0015
                    mid=round(center*(1+tilt)*1000000)
                    yield(d,pair,feed,group,tier,s,event,s+lag,mid, 0 if (s+i+d)%97==13 else 1)

def assess(snapshot,max_age,band,quorum,exclude="",tier="all",mode="active"):
    eligible=[]
    for f in snapshot:
        if not f['valid'] or f['feed']==exclude or (tier=="core" and f['tier']!="core") or (mode=="active" and f['age']>max_age): continue
        eligible.append(f)
    # Freeze an initial median over independent groups before applying the band.
    groups={}
    for f in eligible:
        groups.setdefault(f["group"],[]).append(f['mid'])
    center=statistics.median([statistics.median(v) for v in groups.values()]) if groups else None
    passed=[f for f in eligible if abs(f['mid']-center)*10000 <= band*center] if center else []
    final={}
    for f in passed:final.setdefault(f['group'],[]).append(f['mid'])
    rate=statistics.median([statistics.median(v) for v in final.values()]) if len(final)>=quorum else None
    return center,rate,len(final)

SQL="""WITH observed AS (
 SELECT *,row_number() OVER (PARTITION BY feed ORDER BY quote_time DESC, arrived DESC, seq DESC) AS rn
 FROM ticks WHERE day=? AND pair=? AND arrived<=? AND quote_time<=?
)
SELECT feed,grp AS "group",tier,quote_time,arrived,mid,valid,?-quote_time AS age
FROM observed WHERE rn=1 ORDER BY feed"""
DDL="CREATE TABLE ticks(day INT,pair TEXT,feed TEXT,grp INT,tier TEXT,seq INT,quote_time INT,arrived INT,mid INT,valid INT)"
COLUMNS="day,pair,feed,group,tier,seq,quote_time,arrived,mid,valid".split(",")

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--sample',action='store_true',help='Build the browser fixture')
    p.add_argument('--csv',type=Path,help='Optional raw CSV export')
    p.add_argument('--db',type=Path,help='Optional output SQLite file')
    a=p.parse_args()
    with sqlite3.connect(a.db or ':memory:') as cx:
        cx.row_factory=sqlite3.Row
        cx.execute(DDL)
        cx.executemany('INSERT INTO ticks VALUES('+','.join('?'*10)+')',rows())
        cx.execute('CREATE INDEX observed_ticks ON ticks(day,pair,arrived)')
        print('Synthetic observations:',cx.execute('SELECT count(*) FROM ticks').fetchone()[0])
        if a.csv:
            with a.csv.open('w',newline='') as f:
                w=csv.writer(f);w.writerow(COLUMNS);w.writerows(cx.execute('SELECT * FROM ticks'))
        if a.sample:
            out={}
            for day in range(4):
                for pair in list(PAIRS)[:3]:
                    out[f'{day}|{pair}']={s:[dict(r) for r in cx.execute(SQL,(day,pair,s,s,s))] for s in range(20,91)}
            Path('docs/fixture.js').write_text('globalThis.QUOTE_FIXTURE='+json.dumps(out,separators=(',',':'))+';\n')
            print('Default result:',assess(out['0|USD/INR'][35],15,7,3))
if __name__=='__main__':main()

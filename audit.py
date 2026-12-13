"""Fictional quote feeds for an illustrative reference-rate evidence control."""
import argparse, csv, json, sqlite3, statistics
from collections import Counter
from pathlib import Path

PAIRS={"USD/INR":83.2,"EUR/USD":1.083,"USD/JPY":149.4,"GBP/USD":1.276,"AUD/USD":.651,"USD/CAD":1.363}
FEEDS=[(chr(65+i),i//2 if i<4 else i-2, "core" if i<5 else "secondary") for i in range(8)]

DAYS=550
SNAPSHOTS=(35,85,135,185,235)
def rows(days=DAYS, pairs=PAIRS, length=241):
    for d in range(days):
        for pi,(pair,base) in enumerate(pairs.items()):
            # Seed session-level drift and clustered incidents without affecting the published demo.
            seed=(d*2654435761+pi*2246822519)&0xffffffff
            regime=((seed>>14)%215-107)*.000017 if d>=4 else 0
            delay_start=25+((seed>>9)%4)*50
            delay_end=delay_start+31
            delay_incident=d>=4 and seed%21 in (0,3)
            drift_incident=d>=4 and seed%19==5
            # Keep tick size consistent across currencies as integer millionths.
            for s in range(length):
                for i,(feed,group,tier) in enumerate(FEEDS):
                    event=s-((d+pi+s+i*3)%7)
                    lag=(d*13+pi*17+s*7+i*11)%17
                    if (d+s)%59>=52 and i>=5: lag+=14
                    if delay_incident and delay_start<=s<delay_end and i<6:
                        lag+=25+(seed%9)
                    center=base*(1+d*.00003+(event-30)*.000001+regime)
                    tilt=((i*17+event*7+pi*3+d*11)%61-30)*.000006
                    if i==4 and (s+d)%41>=34: tilt+=.0025
                    if d%6==0 and i in (2,3) and s%80>=62: tilt-=.0015
                    if drift_incident and delay_start<=s<delay_end and i in (5,7):
                        tilt+=(1 if seed&1 else -1)*.0018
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

def stream_audit(all_rows):
    """Process all events; hold only one session/pair's 5×8 quote candidates in memory."""
    totals=Counter()
    feeds=Counter()
    pairs=Counter()
    current=None
    books=[{} for _ in SNAPSHOTS]
    mid_sum=0

    def grade():
        for book in books:
            snapshot=[quote for _,quote in book.values()]
            baseline=assess(snapshot,15,7,3)
            stress=assess(snapshot,8,4,5)
            totals["decisions"]+=1
            totals["baseline_release" if baseline[1] is not None else "baseline_hold"]+=1
            totals["stress_release" if stress[1] is not None else "stress_hold"]+=1

    for day,pair,feed,group,tier,seq,quote_time,arrived,mid,valid in all_rows:
        totals["events"]+=1
        feeds[feed]+=1
        pairs[pair]+=1
        mid_sum+=mid
        if not valid:totals["invalid_events"]+=1
        if arrived-quote_time>15:totals["over_15s_at_arrival"]+=1
        if (day,pair)!=current:
            if current is not None:grade()
            current=(day,pair)
            books=[{} for _ in SNAPSHOTS]
        for t,book in zip(SNAPSHOTS,books):
            if arrived>t or quote_time>t:continue
            key=(quote_time,arrived,seq)
            if feed not in book or key>book[feed][0]:
                book[feed]=(key,dict(feed=feed,group=group,tier=tier,age=t-quote_time,mid=mid,valid=valid))
    if current is not None:grade()
    totals["sum_mid_millionths"]=mid_sum
    return dict(totals,by_feed=dict(feeds),by_pair=dict(pairs))

def sample():
    with sqlite3.connect(':memory:') as cx:
        cx.row_factory=sqlite3.Row
        cx.execute(DDL)
        cx.executemany('INSERT INTO ticks VALUES('+','.join('?'*10)+')',rows(4,dict(list(PAIRS.items())[:3]),91))
        out={}
        for day in range(4):
            for pair in list(PAIRS)[:3]:
                out[f'{day}|{pair}']={s:[dict(r) for r in cx.execute(SQL,(day,pair,s,s,s))] for s in range(20,91)}
        Path('docs/fixture.js').write_text('globalThis.QUOTE_FIXTURE='+json.dumps(out,separators=(',',':'))+';\n')
        print('Demo fixture (852 point-in-time snapshots), default analysis:',assess(out['0|USD/INR'][35],15,7,3))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--sample',action='store_true',help='Build the small browser fixture via SQLite')
    p.add_argument('--audit',action='store_true',help='Stream the full event corpus and print its decision counts')
    p.add_argument('--csv',type=Path,help='Optional raw CSV export (full corpus; plenty of disk space required)')
    p.add_argument('--db',type=Path,help='Optional new SQLite file (full corpus; plenty of disk space required)')
    p.add_argument('--days',type=int,default=DAYS,help='Synthetic sessions, default: 550')
    a=p.parse_args()
    if a.days<1:p.error('--days must be positive')
    if a.db and a.db.exists():p.error('use a new SQLite filename; refusing to overwrite')
    if a.csv and a.csv.exists():p.error('use a new CSV filename; refusing to overwrite')
    if a.sample: sample()
    if a.audit or not (a.sample or a.db or a.csv):print(json.dumps(stream_audit(rows(a.days)),indent=2,sort_keys=True))
    if a.db:
        with sqlite3.connect(a.db) as cx:
            cx.execute(DDL)
            cx.executemany('INSERT INTO ticks VALUES('+','.join('?'*10)+')',rows(a.days))
            cx.execute('CREATE INDEX observed_ticks ON ticks(day,pair,arrived)')
            print('SQLite rows:',cx.execute('SELECT count(*) FROM ticks').fetchone()[0])
    if a.csv:
        with a.csv.open('x',newline='') as f:
            w=csv.writer(f);w.writerow(COLUMNS);w.writerows(rows(a.days))
if __name__=='__main__':main()

import json
import sqlite3
import subprocess
import unittest
from pathlib import Path
from audit import assess,rows, SQL, DDL

class AuditTests(unittest.TestCase):
    def test_scale(self):
        self.assertEqual(sum(1 for _ in rows()),347040)

    def test_sql_point_in_time_and_tie(self):
        with sqlite3.connect(':memory:') as cx:
            cx.row_factory=sqlite3.Row
            cx.execute(DDL)
            cx.executemany('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?,?,?)',[
                (0,"EUR/USD","A",0,"core",0,15,20,100,1),
                (0,"EUR/USD","A",0,"core",1,16,26,999,1),
                (0,"EUR/USD","A",0,"core",2,21,22,777,1),
                (0,"EUR/USD","A",0,"core",3,15,22,110,0),
            ])
            a=dict(cx.execute(SQL,(0,"EUR/USD",22,22,22)).fetchone())
            self.assertEqual((a['mid'],a['age'],a['valid']),(777,1,1))
            b=dict(cx.execute(SQL,(0,"EUR/USD",21,21,21)).fetchone())
            self.assertEqual((b['mid'],b['age']),(100,6))
            c=dict(cx.execute(SQL,(0,"EUR/USD",22,20,22)).fetchone())
            self.assertEqual((c['mid'],c['valid']),(110,0))

    def test_quorum_counts_groups_not_feeds(self):
        snapshot=[dict(feed=f,group=0,tier="core",valid=1,age=0,mid=m) for f,m in zip('ABC',[1000,1002,1004])]
        self.assertEqual(assess(snapshot,5,80,2),(1002,None,1))

    def test_empty_universe(self):
        snapshot=[dict(feed='A',group=0,tier='core',valid=0,age=0,mid=1000)]
        self.assertEqual(assess(snapshot,5,80,1),(None,None,0))

    def test_browser_parity_across_public_fixture(self):
        fixtures=json.loads(Path('docs/fixture.js').read_text().split('=',1)[1].strip().rstrip(';'))
        baseline={'age':15,'band':7,'quorum':3,'exclude':'','tier':'all'}
        stress={'age':8,'band':4,'quorum':5,'exclude':'B','tier':'core'}
        cfgs=[baseline,stress,{'age':1,'band':1,'quorum':6,'exclude':'C','tier':'all'}]
        src="require('./docs/fixture.js');const {evaluate}=require('./docs/rules.js'); const opts=JSON.parse(process.argv[1]);console.log(JSON.stringify(Object.fromEntries(Object.entries(QUOTE_FIXTURE).map(([k,v])=>[k,Object.fromEntries(Object.entries(v).map(([t,rows])=>[t,opts.map(o=>{const r=evaluate(rows,o);return [r.center,r.rate,r.groups]} )]))]))))"
        js=json.loads(subprocess.check_output(['node','-e',src,json.dumps(cfgs)],text=True))
        for key,times in fixtures.items():
            for t,snap in times.items():
                for cfg,out in zip(cfgs,js[key][t]):
                    self.assertTrue(all(f['quote_time']<=int(t) and f['arrived']<=int(t) for f in snap))
                    self.assertEqual(list(assess(snap,cfg['age'],cfg['band'],cfg['quorum'],cfg['exclude'],cfg['tier'])),out)
        self.assertEqual(js['0|USD/INR']['35'][0],[83195923,83192096,5])
        self.assertEqual(js['0|USD/INR']['35'][1][1:], [None,2])

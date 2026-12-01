"""卷18 高祖功臣侯者年表：逐国整理历代侯（供 batch22 使用）"""
import sys,re,json,glob,os; sys.path.insert(0,'scripts')
from corpus import juan_paras
from houbiao import parse
COMP=("夏侯","公孙","公上","单父","昭涉","司马")
FOUNDER={39:"傅胡害",46:"耏跖",55:"襄",74:"其石",78:"林挚",106:"邓弱",126:"秘彭祖",140:"奚意",145:"革朱",17:"吕释之"}
SURN={39:"傅",74:"其",78:"林",126:"秘",140:"奚",145:"革",55:"",52:"奚",17:"吕"}
def surname(full,pn):
    if pn in SURN: return SURN[pn]
    for c in COMP:
        if full.startswith(c): return c
    return full[0]
def nm_of(who):
    w=who.replace("复封；","").replace("复封","")
    n=re.sub(r'^.*(侯|子|孙|弟|大夫)','',w)
    return n or w
def shi_of(who):
    m=re.search(r'([^\s子孙弟封复；今年一二三四五六七八九十]{1,2})侯[^侯]*$',who)
    return m.group(1) if m else ""
rows=parse('18'); out=[]
for r in rows:
    hs=r['侯']; pn=r['段']
    if not hs and pn not in FOUNDER: continue
    people=[]
    for i,h in enumerate(hs):
        n=nm_of(h['称']); s=shi_of(h['称'])
        if i==0 and h['栏']=='高祖' and pn not in (74,):
            f0=h['称'].split('侯',1)[1] if '侯' in h['称'] else h['称']
            full=FOUNDER.get(pn, f0)
            sur=surname(full,pn)
        else:
            full=None
        people.append(dict(称=h['称'],名=n,谥=s,元年=h['元年'],元年文=h['元年文'],栏=h['栏'],格号=h['栏号'],full=full))
    if pn==74: people.insert(0,dict(称="齐哀侯",名="石",谥="齐哀",元年=200,栏="高祖",格号=2,full="其石"))
    if pn==52: people.insert(0,dict(称="奚涓",名="涓",谥="",元年=None,栏="高祖",格号=1,full="奚涓"))
    sur=surname(people[0]['full'],pn)
    for p in people[1:]:
        if not p['full']:
            p['full']=p['名'] if (p['名'].startswith(sur) and len(p['名'])>2) or p['名'] in ("吕禄",) else sur+p['名']
    # 合并复封
    seen={}; ps=[]
    for p in people:
        if p['full'] in seen: seen[p['full']].setdefault('复',[]).append(p); continue
        seen[p['full']]=p; ps.append(p)
    out.append(dict(段=pn,国=r['国'],人=ps))
ex=set(os.path.basename(f)[:-3] for f in glob.glob('人物/史记/*.md'))


# ---- 定案：每人 处理=已有/待/新，文件名
EXIST={(6,'曹窋'),(8,'王吸'),(12,'薛欧'),(15,'陈婴'),(16,'吕泽'),(17,'吕释之'),(17,'吕禄'),(27,'董赤'),(28,'孔藂'),(29,'陈贺'),(33,'吕臣'),(34,'郭蒙'),(35,'雍齿'),
       (50,'缯贺'),(65,'丁义'),(77,'吕胜'),(82,'吕马童'),(83,'王翳'),(84,'杨喜'),(94,'杨武'),(100,'刘仲'),(101,'纪通'),(109,'张相如'),(110,'陶青'),(125,'靳彊'),(141,'刘舍')}
FILE={(19,'项缠'):'项伯',(36,'陈武'):'柴武',(72,'刘它'):'刘它（平皋侯）',(122,'戚鳃'):'鳃（高武侯）',(141,'刘襄'):'刘襄（桃侯）',(33,'吕清'):'吕青'}
DEFER={(6,'曹参'):'本传在曹相国世家（卷54）',(7,'靳歙'):'本传在傅靳蒯成列传（卷98）',(9,'夏侯婴'):'本传在樊郦滕灌列传（卷95）',(10,'傅宽'):'本传在傅靳蒯成列传（卷98）',
       (14,'陈平'):'本传在陈丞相世家（卷56）',(18,'张良'):'本传在留侯世家（卷55）',(20,'萧何'):'本传在萧相国世家（卷53）',(21,'郦商'):'本传在樊郦滕灌列传（卷95）',
       (21,'郦寄'):'本传附樊郦滕灌列传（卷95）',(22,'周勃'):'本传在绛侯周勃世家（卷57）',(22,'周亚夫'):'本传附绛侯周勃世家（卷57）',(23,'樊哙'):'本传在樊郦滕灌列传（卷95）',
       (24,'灌婴'):'本传在樊郦滕灌列传（卷95）',(25,'周昌'):'本传在张丞相列传（卷96）',(30,'陈豨'):'本传附韩信卢绾列传（卷93）',(45,'韩信'):'本传在淮阴侯列传（卷92）',
       (64,'王陵'):'本传附陈丞相世家（卷56）',(68,'周惞'):'本传在傅靳蒯成列传（卷98）',(69,'张仓'):'本传在张丞相列传（卷96）',(79,'刘信'):'立传于楚元王世家（卷50）',
       (108,'张敖'):'本传附张耳陈余列传（卷89）',(111,'刘濞'):'本传在吴王濞列传（卷106）',(117,'赵尧'):'本传附张丞相列传（卷96）',(118,'刘泽'):'本传在荆燕世家（卷51）',
       (120,'任敖'):'本传附张丞相列传（卷96）',(136,'贲赫'):'立传于黥布列传（卷91）',(142,'郦疥'):'立传于郦生陆贾列传（卷97）',(66,'审食其'):'已立传'}
DIS={(59,'丁义'),(88,'陈婴'),(124,'吕臣'),(33,'吕它')}
SHI={(24,'灌贤'):'',(52,'疵'):''}
FIX={(52,'疵'):('疵','疵（鲁侯）'),(55,'襄'):('襄','襄（棘丘侯）')}
import collections
cnt=collections.Counter()
for r in out:
    for i,p in enumerate(r['人']):
        k=(r['段'],p['full'])
        if k in FIX:
            p['full'],p['文件0']=FIX[k]; k=(r['段'],p['full'])
        if i==0: p['谥']=p['称'].split('侯',1)[0] if '侯' in p['称'] else ''
        if k in SHI: p['谥']=SHI[k]
        p['处理']='已有' if k in EXIST or k in FILE else '待' if k in DEFER else '新'
        p['文件']=FILE.get(k, p.get('文件0') or p['full'])
        if k in DEFER: p['备注']=DEFER[k]
        if k in DIS: p['文件']=f"{p['full']}（{r['国']}侯）"
        if p['处理']=='新': cnt[p['文件']]+=1
for r in out:
    for p in r['人']:
        f0=f"人物/史记/{p['文件']}.md"
        mine=os.path.exists(f0) and 'id: SJ018-' in open(f0,encoding='utf-8').read(300)   # 本批旧稿不算重名
        if p['处理']=='新' and (cnt[p['文件']]>1 or (os.path.exists(f0) and not mine)) and '（' not in p['文件']:
            p['文件']=f"{p['full']}（{r['国']}侯）"


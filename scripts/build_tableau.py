"""data/ CSV로 Tableau 통합문서(.twbx)를 만든다.
usage: python3 scripts/build_tableau.py scripts data downloads
(scripts/dalba-authoring.twb = Tableau Desktop에서 저장한 빈 틀)"""
from copy import deepcopy
from pathlib import Path
from uuid import UUID, uuid5
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E

import sys
directory=Path(sys.argv[1]); data_dir=Path(sys.argv[2]); out_dir=Path(sys.argv[3])
book=E.parse(directory/'dalba-authoring.twb').getroot()
namespace={'user':'http://www.tableausoftware.com/xml/user'}
uuid_ns=UUID('A09BB06C-5F6C-4CC5-AEB1-AD5F542E62BA')
sample=deepcopy(book.find("./datasources/datasource[contains(@caption,'광고')]")) if False else deepcopy(next(s for s in book.findall('./datasources/datasource') if '광고' in s.get('caption','')))
for key in list(book.attrib):
    if 'Fingerprinting' in key:
        del book.attrib[key]
for name in ('datasources','worksheets','windows','thumbnails'):
    book.remove(book.find(name))
window_list=E.Element('windows', {'source-height':'40'})
sources=E.SubElement(book,'datasources')
sheets=E.SubElement(book,'worksheets')
dashboards=E.SubElement(book,'dashboards')
book.append(window_list)

def element(parent, tag, contents=None, **attrs):
    item=E.SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})
    if contents is not None: item.text=str(contents)
    return item

def uid(label):
    return str(uuid5(uuid_ns,label)).replace('-','').upper()

def label(parent, contents, size=14, color='#272421', bold=False):
    return element(element(parent,'formatted-text'),'run',contents,fontsize=size,fontcolor=color,bold=str(bold).lower(),fontname='Apple SD Gothic Neo')

def col(parent,name,dt,fmt=None):
    role,kind=('dimension','nominal') if dt=='string' else ('measure','quantitative')
    attrs={'datatype':dt,'name':f'[{name}]','role':role,'type':kind}
    if fmt is not None: attrs['default-format']=fmt
    return E.SubElement(parent,'column',attrs)

def source(filename,caption,fields):
    root=deepcopy(sample)
    stem=Path(filename).stem
    dsid='federated.'+uid(stem).lower()
    cid='textscan.'+uid(filename).lower()
    oid=filename+'_'+uid(caption)
    root.attrib.update(dict(caption=caption,name=dsid))
    connection=root.find('connection')
    named=connection.find('./named-connections/named-connection')
    named.attrib.update(dict(caption=caption,name=cid))
    named.find('connection').attrib.update(dict(directory='Data',filename=filename))
    for relation in root.findall('.//relation'):
        relation.attrib.update(dict(connection=cid,name=filename,table=f'[{stem}#csv]'))
        columns=relation.find('columns')
        for child in list(columns): columns.remove(child)
        for i,(name,datatype,_) in enumerate(fields):
            element(columns,'column',datatype=datatype,name=name,ordinal=i)
    meta=connection.find('metadata-records')
    original={row.findtext('local-type'):row for row in meta.findall('./metadata-record[@class="column"]')}
    cap=meta.find('./metadata-record[@class="capability"]')
    cap.find('parent-name').text=f'[{filename}]'
    for old in original.values():
        pass
    for row in list(meta):
        if row is not cap: meta.remove(row)
    for i,(name,dt,_) in enumerate(fields):
        row=deepcopy(original['integer' if dt=='real' else dt])
        for key,val in [('remote-name',name),('local-name',f'[{name}]'),('remote-alias',name),('ordinal',str(i)),('parent-name',f'[{filename}]'),('object-id',f'[{oid}]')]:
            row.find(key).text=val
        if dt=='real':
            row.find('remote-type').text='5'
            row.find('local-type').text='real'
        meta.append(row)
    root.find('./object-graph/objects/object').attrib.update(dict(id=oid,caption=filename))
    hidden=root.find('column')
    hidden.attrib.update(dict(caption=filename,name=f'[__tableau_internal_object_id__].[{oid}]'))
    index=root.index(hidden)+1
    for spec in reversed(fields):
        item=col(root,*spec)
        root.remove(item)
        root.insert(index,item)
    sources.append(root)
    return dsid,caption,{name:(dt,fmt) for name,dt,fmt in fields}

INK='#2D2B26'; GOLD='#A87A3F'; SAND='#D9C7A6'; GHOST='#ECE4D4'; MUTED='#7A7062'
int_fmt='n#,##0;-#,##0'

def palette(spec, field, mapping):
    """datasource 안 semantic-values 앞에 범주 색 지정."""
    ds=next(s for s in sources if s.get('name')==spec[0])
    st=E.Element('style')
    rule=E.SubElement(st,'style-rule',{'element':'mark'})
    enc=E.SubElement(rule,'encoding',{'attr':'color','field':f'[none:{field}:nk]','type':'palette'})
    for value,color in mapping.items():
        m=E.SubElement(enc,'map',{'to':color.lower()})
        E.SubElement(m,'bucket').text=f'"{value}"'
    sem=ds.find('semantic-values')
    ds.insert(ds.index(sem),st)
    inst=E.Element('column-instance',{'column':f'[{field}]','derivation':'None','name':f'[none:{field}:nk]','pivot':'key','type':'nominal'})
    lay=ds.find('layout')
    ds.insert(ds.index(lay),inst)

ads=source('01_주간_광고.csv','Meta·Google 광고 · 합성',[
    ('기간','string',None),('매체','string',None),('캠페인','string',None),
    ('광고비','integer',int_fmt),('노출','integer',int_fmt),('링크 클릭','integer',int_fmt)])
funnel=source('02_자사몰_퍼널.csv','자사몰 퍼널 · 합성',[
    ('기간','string',None),('퍼널 단계','string',None),('세션 수','integer',int_fmt),('상세 세션','integer',int_fmt),('상세 대비 도달률','real','p0.00%')])
parts=source('04_판매조건_분해.csv','판매 조건 분해 · 공개 관측',[
    ('판매 오퍼','string',None),('구성 요소','string',None),('금액','integer',int_fmt)])
kpi=source('05_주간_KPI.csv','주간 KPI · 합성',[
    ('지표','string',None),('구분','string',None),('값','string',None)])
palette(ads,'매체',{'Google':INK,'Meta':GOLD})
palette(funnel,'기간',{'11/30–12/6':SAND,'12/7–12/13':GOLD})
palette(parts,'구성 요소',{'판매가':INK,'기본배송비':GOLD,'세일로 빠진 금액':GHOST})

def deps_for(view, spec, used):
    ds,caption,fields=spec
    element(element(view,'datasources'),'datasource',caption=caption,name=ds)
    deps=element(view,'datasource-dependencies',datasource=ds)
    for f in used: col(deps,f,*fields[f])
    items={}
    for f in used:
        dt=fields[f][0]
        base=f'[none:{f}:nk]' if dt=='string' else f'[sum:{f}:qk]'
        element(deps,'column-instance',column=f'[{f}]',derivation='None' if dt=='string' else 'Sum',name=base,pivot='key',type='nominal' if dt=='string' else 'quantitative')
        items[f]=f'[{ds}].{base}'
    return items

def add_window(name):
    win=element(window_list,'window',name=name,**{'class':'worksheet'})
    cards=element(win,'cards')
    for edge,cardtypes in [('left',['pages','filters','marks']),('top',['columns','rows','title'])]:
        strip=element(element(cards,'edge',name=edge),'strip',size=220 if edge=='left' else 2147483647)
        for card in cardtypes: element(strip,'card',type=card)
    element(element(win,'viewpoint'),'zoom',type='entire-view')

def bar_sheet(name, spec, dims, measure, axis_title, colorby=None, tooltip_fields=(), single=GOLD):
    ws=element(sheets,'worksheet',name=name)
    label(element(element(ws,'layout-options'),'title'),name,12,bold=True)
    table=element(ws,'table'); view=element(table,'view')
    used=list(dict.fromkeys([*dims,measure,*([colorby] if colorby else []),*tooltip_fields]))
    items=deps_for(view,spec,used)
    element(view,'aggregation',value='true')
    style=element(table,'style')
    ax=element(style,'style-rule',element='axis')
    element(ax,'format',attr='title',field=items[measure],scope='cols',value=axis_title,**{'class':'0'})
    st=element(style,'style-rule',element='worksheet')
    element(st,'format',attr='display-field-labels',scope='rows',value='false')
    lab=element(style,'style-rule',element='header')
    for f in dims: element(lab,'format',attr='font-size',field=items[f],value='10')
    pane=element(element(table,'panes'),'pane',selection_relaxation_option='selection-relaxation-allow')
    element(element(pane,'view'),'breakdown',value='auto')
    element(pane,'mark',**{'class':'Bar'})
    enc=element(pane,'encodings')
    if colorby: element(enc,'color',column=items[colorby])
    for f in tooltip_fields: element(enc,'lod',column=items[f])
    element(enc,'text',column=items[measure])
    ps=element(element(pane,'style'),'style-rule',element='mark')
    element(ps,'format',attr='mark-labels-show',value='true')
    if not colorby: element(ps,'format',attr='color',value=single)
    expr=' / '.join(items[d] for d in dims)
    element(table,'rows',f'({expr})' if len(dims)>1 else expr)
    element(table,'cols',items[measure])
    element(ws,'simple-id',uuid='{'+str(uuid5(uuid_ns,name)).upper()+'}')
    add_window(name)
    return name

def text_sheet(name, spec, row, column, value):
    ws=element(sheets,'worksheet',name=name)
    label(element(element(ws,'layout-options'),'title'),name,12,bold=True)
    table=element(ws,'table'); view=element(table,'view')
    items=deps_for(view,spec,[row,column,value])
    element(view,'aggregation',value='true')
    style=element(table,'style')
    st=element(style,'style-rule',element='worksheet')
    element(st,'format',attr='display-field-labels',scope='rows',value='false')
    element(st,'format',attr='display-field-labels',scope='cols',value='false')
    hd=element(style,'style-rule',element='header')
    element(hd,'format',attr='font-size',field=items[column],value='11')
    element(hd,'format',attr='font-size',field=items[row],value='10')
    cell=element(style,'style-rule',element='cell')
    element(cell,'format',attr='font-size',value='17')
    element(cell,'format',attr='font-weight',value='bold')
    element(cell,'format',attr='text-align',value='center')
    pane=element(element(table,'panes'),'pane',selection_relaxation_option='selection-relaxation-allow')
    element(element(pane,'view'),'breakdown',value='auto')
    element(pane,'mark',**{'class':'Text'})
    enc=element(pane,'encodings')
    element(enc,'text',column=items[value])
    ps=element(element(pane,'style'),'style-rule',element='mark')
    element(ps,'format',attr='mark-labels-show',value='true')
    element(ps,'format',attr='color',value=INK)
    element(table,'rows',items[row])
    element(table,'cols',items[column])
    element(ws,'simple-id',uuid='{'+str(uuid5(uuid_ns,name)).upper()+'}')
    add_window(name)
    return name

names=[
    text_sheet('주간 KPI · 합성 · 공통 주문 귀속 전이라 ⑤는 참고값',kpi,'구분','지표','값'),
    bar_sheet('매체별 광고비 (원) · 합성',ads,['기간','매체'],'광고비','광고비 (원)','매체',('노출','링크 클릭')),
    bar_sheet('매체별 링크 클릭 · 합성',ads,['기간','매체'],'링크 클릭','링크 클릭 (회)','매체',('노출','광고비')),
    bar_sheet('상품 상세 이후 도달률 · 합성',funnel,['퍼널 단계','기간'],'상세 대비 도달률','상세 조회 대비 (%)','기간',('세션 수','상세 세션')),
    bar_sheet('같은 100mL, 1개 예상 결제액 분해 · 공개 관측 2026.12.13 · 연한 칸 = 세일로 빠진 금액',parts,['판매 오퍼'],'금액','막대 끝 = 정가 + 기본배송비 · 연한 칸을 뺀 길이 = 1개 예상 결제액 (원)','구성 요소'),
]
dashboard_name='달바 그로스 주간 리뷰'
dashboard=element(dashboards,'dashboard',name=dashboard_name)
label(element(element(dashboard,'layout-options'),'title'),dashboard_name,21,bold=True)
element(dashboard,'style')
element(dashboard,'size',minheight=720,maxheight=720,minwidth=1200,maxwidth=1200,sizing_mode='fixed')
dash_sources=element(dashboard,'datasources')
for ds,caption,_ in (ads,funnel,parts,kpi):
    element(dash_sources,'datasource',name=ds,caption=caption)
zones=element(dashboard,'zones')
frame=element(zones,'zone',h=100000,id=1,type_v2='layout-basic',w=100000,x=0,y=0)
container=element(frame,'zone',h=100000,id=2,param='vert',type_v2='layout-flow',w=100000,x=0,y=0)
H=lambda px: round(px/720*100000)
header=element(container,'zone',h=H(44),id=3,type_v2='text',w=100000,x=0,y=0,fixed_size=44,is_fixed='true')
label(header,'달바 퍼스트 스프레이 세럼 주간 리뷰 · 12/7–12/13 · 광고·퍼널 = 합성 데이터 · 판매 조건 = 2026.12.13 공개 관측',15,bold=True)
hs=element(header,'zone-style')
element(hs,'format',attr='background-color',value='#F2E9D8')
element(hs,'format',attr='margin',value='6')
y=H(44)
kz=element(container,'zone',h=H(132),id=20,name=names[0],w=100000,x=0,y=y,fixed_size=132,is_fixed='true')
element(element(kz,'zone-style'),'format',attr='margin',value='6')
y+=H(132)
row2_h=H(286)
row=element(container,'zone',h=row2_h,id=4,param='horz',type_v2='layout-flow',w=100000,x=0,y=y)
for i,n in enumerate(names[1:4]):
    z=element(row,'zone',h=row2_h,id=21+i,name=n,w=33333 if i<2 else 33334,x=33333*i,y=y)
    element(element(z,'zone-style'),'format',attr='margin',value='6')
y+=row2_h
z=element(container,'zone',h=100000-y,id=24,name=names[4],w=100000,x=0,y=y)
element(element(z,'zone-style'),'format',attr='margin',value='6')
element(element(element(dashboard,'devicelayouts'),'devicelayout',name='Tablet'),'size',sizing_mode='automatic')
element(dashboard,'simple-id',uuid='{'+str(uuid5(uuid_ns,dashboard_name+'-definition')).upper()+'}')
win=element(window_list,'window',name=dashboard_name,maximized='true',**{'class':'dashboard'})
vps=element(win,'viewpoints')
for n in names: element(element(vps,'viewpoint',name=n),'zoom',type='entire-view')
element(win,'active',id=-1)
element(win,'simple-id',uuid='{'+str(uuid5(uuid_ns,dashboard_name)).upper()+'}')
name='달바_그로스_주간리뷰_v2'
book_bytes=E.tostring(book,encoding='UTF-8',xml_declaration=True,pretty_print=True)
out_dir.mkdir(parents=True,exist_ok=True)
out=out_dir/(name+'.twbx')
with ZipFile(out,'w',ZIP_DEFLATED) as archive:
    archive.writestr(name+'.twb',book_bytes)
    for c in ('01_주간_광고.csv','02_자사몰_퍼널.csv','04_판매조건_분해.csv','05_주간_KPI.csv'):
        archive.write(data_dir/c,'Data/'+c)
print(out)

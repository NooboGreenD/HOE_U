"""Join the established W06 tracks to the new bridges and hamlet lanes."""
from plan_w06_network import *
d=read('way_primary')
survey=read('way_primary_scan')
branches=read('way_beds')
def links():
    new={}
    def add(k,p,w):
        t=smooth(p,225.)
        new[k]=dict(xy=t,width=w,skip=[])
    def extra(k,i,n,p,w):
        a,b=d[str(i)]['xy'][n:n+2]
        add(k,[a,*p],w)
    c=branches['Cross25_37_0']['path'][15][:2]
    add('Cutoff',[c,[-853398,795472],[-853665,796471],[-853246,797872],[-853478,799125],d['28']['xy'][17]],2.16)
    # Pass to the south of the chapel instead of the original straight road.
    a,b=d['25']['xy'][1435],d['25']['xy'][1523]
    add('Parish',[a,[-795361,820320],[-791201,822054],[-787033,824798],[-783872,825414],[-779858,825277],[-776908,825593],b],3.09)
    add('Station',[[-788826,823618],[-789316,821321],[-789047,818474],[-788071,816371],[-787224,815203]],1.37)
    a,b=d['25']['xy'][45],d['25']['xy'][94]
    A1,B1=sites['weigh'][:2]
    p,q=read('moor_span')['cause0'][::len(read('moor_span')['cause0'])-1]
    add('TollA',[a,[-1030557,525023],[A1+p[0]*100,B1+p[1]*100]],2.58)
    add('TollB',[[A1+q[0]*100,B1+q[1]*100],[-1024132,532900],b],2.58)
    write('way_local',new)
def courses():
    out={};length=0
    d.update(read('way_local'));survey.update(read('way_local_scan'))
    for k,data in d.items():
        a=data['xy'];b=survey[k]
        if k=='28':b[:17]=[None]*17
        for i,r in enumerate(b):
            if r and any(p[0] is None or not p[1].startswith(('W06_Bridle','W06_Ridges','Landscape','W06_Ford_Lanes','W06_BaronRuts','W06_SaddleLane','W06_SynodWalk','W06_TollGate','W06_Bridge'))for p in r):
                print(k,i,r)
            if r and max(abs(r[0][0]-t[0])for t in r if t[0]is not None)>113:print('steep',k,i,r)
        cuts=np.where(np.diff(np.r_[False,[bool(r) for r in b],False]))[0]
        for j,(l,r) in enumerate(cuts.reshape(-1,2)):
            if r-l<2:continue
            pts=np.array(a[l:r]);h=np.array([[p[0]for p in row]for row in b[l:r]])
            grade=np.abs(np.diff(h[:,0]))/np.maximum(np.linalg.norm(np.diff(pts,axis=0),axis=1),1)
            ln=g.LineString(pts);length+=ln.length
            # Thin surfaces follow all three live ground heights. These sit on
            # the original terrain collision and preserve its exact grade.
            if grade.max()>.22:print('slope',k,l,r,round(float(grade.max()),2),int(grade.argmax())+l)
            out[k+'_'+str(j)]=dict(path=np.column_stack([pts,h]).round(2).tolist(),width=data['width'])
    write('way_courses',out)
    print('Main roads',len(out),round(length/100))
if __name__=='__main__':
    links()
    if (src/'way_local_scan.json').exists():courses()


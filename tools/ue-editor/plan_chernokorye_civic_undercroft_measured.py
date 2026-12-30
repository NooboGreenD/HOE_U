"""Offline deterministic layout from two measured UE reports. No Unreal import or map operation.
Emits exact C1 local metre source layout; not an assembly script or structural certification.
"""
from pathlib import Path
import hashlib,json,math,sys
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
P=D/'CivicUndercroftSurvey-20261230_025924.json';N=D/'CivicNarrowSurvey-20261230_031027.json'
H=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert H(P)=='7a4e3b0ccc4060c2b1b5fb41e22fd46b8dc32fc8f24b9bea1681a87c14433f2c'
assert H(N)=='e10e1ec0a212f6407eaa9fb1f80d5d5c1d2b84bc2f4ed2667c6e88740bad1ee3'
a,b=(json.loads(f.read_text(encoding='utf-8-sig')) for f in (P,N))
assert a['map_sha256']==b['map_sha256'] and a['actor_count']==b['actor_count']==297
assert a['missing_terrain']==b['missing_terrain']==0
rows={r['name']:r for r in a['rows']+b['rows']};assert all(all(k=='Landscape' for k in r['top_counts']) for r in rows.values())

def pad(r,top):
    # Partition along existing measured X sample lines. Each strip has own buried
    # footing datum, not a single 3m exposed plinth across a sloping footpad.
    xs=sorted(set(p['x'] for p in r['points']));ys=sorted(set(p['y'] for p in r['points']))
    strips=[];j=0;zmax=r['terrain_range'][1];foot_top=min(top,zmax+.12)
    while j<len(xs)-1:
        k=min(j+2,len(xs)-1);lo,hi=xs[j],xs[k]
        v=[p['terrain']['z'] for p in r['points'] if lo-1e-8<=p['x']<=hi+1e-8]
        strips.append({'x':[lo,hi],'y':[ys[0],ys[-1]],'bottom':min(v)-.20,'top':foot_top,'survey_ground':[min(v),max(v)]})
        j=k
    return {'name':r['name'],'bounds_xy':r['bounds'],'pier_center':[(xs[0]+xs[-1])/2,(ys[0]+ys[-1])/2], 'bearing_top':top,'foot_top':foot_top,'ground_range':r['terrain_range'],'foot_step_strips':strips,'pier_height_from_foot':max(0.,top-foot_top)}
pads=[]
for k,r in rows.items():
    if k.startswith(('HallPad','FrontArcadePad','ServicePier','ShellBearingCorner')):
        top=.26 if k.startswith('HallPad') else .30
        pads.append(pad(r,top))
# Preliminary lower piers/arches: use each measured high support row as a
# longitudinal arch line. Distinct from freely exposed walking paths. Final
# arts must use continuous watertight solids, avoid internal visible coplanar
# faces and ensure actual support to beam, not just point collisions.
arches=[]
for x in (56.,62.,65.8):
    seq=[r for r in pads if r['name'].startswith('HallPad_'+str(x)+'_')]
    seq=sorted(seq,key=lambda r:r['pier_center'][1]);assert len(seq)==5
    for p,q in zip(seq,seq[1:]):
        y0=p['bounds_xy'][3];y1=q['bounds_xy'][2];span=y1-y0
        spring=min(p['foot_top'],q['foot_top'])+.25
        spring=min(spring,.26-span/2-.28)
        apex=spring+span/2
        arches.append({'axis':'Y','x_center':x,'y_inner_faces':[y0,y1],'clear_span':span,'stone_ring_depth':.28,'spring_z':spring,'intrados_apex_z':apex,'crown_outer_z':apex+.28,'bearing_beam_top':.26,'classification':'open-volume architectural arch, no undercroft walkability claimed' if spring>=max(p['foot_top'],q['foot_top'])-.6 else 'recess or partial embedded arch, not traversable','adjacent_pad_names':[p['name'],q['name']]})
# Ramp ribs receive footing strips using conservative minimum top of sloping deck.
ribs=[]
for k,r in rows.items():
    if k.startswith('PublicRibPad'):
        top=min(-.30+.60*min(max((p['y']-2)/11.5,0),1) for p in r['points'])
        ribs.append(pad(r,top))
# Hard dimensions and seams. External tread ledges stay .30, imported treads .40,
# floor .50. Ramp/stair profiles are continuous where intended; no thresholds moved.
public={'bounds':[53,57,0,15],'station_y_z':[[0,-.30],[2,-.30],[13.5,.30],[15,.30]],'rise_percent':.6/11.5*100,'uphill_west_tie':{'bounds':[52.5,53,0,2],'station_x_z':[[52.5,-.27],[53,-.30]]},'natural_interface':{'bounds':[52.,52.5,0,2],'status':'STREET NOT PRESENT; exact current natural terrain measured; pending future street tie and collision'},'apron':{'bounds':[43.2,66.8,15.,17.5],'top':.30,'guard_edges':'outer/peripheral where drop, leave x53..57 opening and five existing arcade thresholds'},'rib_footings':ribs,'material':'cut stone, not solid terrain fill'}
service={'bridge_bounds':[43.4,64.8,39.5,42.2],'bridge_top':.30,'guard_top':1.40,'stair_bounds':[43.4,45.2,42.2,48.],'stair_station_y_z':[[42.2,.30],[45.82,.30],[45.82,.165],[46.13,.165],[46.13,.030],[46.44,.030],[46.44,-.105],[46.75,-.105],[46.75,-.240],[48.,-.240]],'last_level_landing_length_m':1.25,'status':'exact riser strips non-buried; final west exit tie and future tower envelope unresolved; no service access approval'}
# Every proposed low service surface passes actual narrow point samples.
for r in b['rows']:
    if r['name'].startswith('ServiceRiser') or r['name'] in ('ServiceUpperLanding','ServiceLowerLanding'):
        assert r['candidate_buried_point_count']==0
result={'scope':'SOURCE LAYOUT ONLY; partial foundation independent concept; no UE mesh generated or assembly authorized; future gate/tower exact geometry unresolved','survey_sha256':[H(P),H(N)],'survey_map_sha256':a['map_sha256'],'survey_actor_count':297,'frame_cm_yaw':a['frame_cm_yaw'],'hall_origin':[55,28.5,.30],'floor_top':.50,'ground_floor_underside':.26,'shell_bearing_top':.30,'shell_bounds_xy':[43.2,66.8,17.5,39.5],'full_trim_bounds_xy':[42.885,67.115,16.845,39.960],'foundation_min_x_exclusion':42.85,'bearing_ring':{'bounds':[43.2,66.8,17.5,39.5],'nominal_band_width':.60,'top':.30,'interior_rib_top':.26,'notes':'interior slab is imported, do not add visible duplicate slab. Connect pad tops via arch/rib beams. Shell bearing ring and threshold supports under source not through floor.'},'measured_supports':pads,'arch_lines':arches,'public_approach':public,'service_approach':service,'blocking_acceptance_guards':['Actual future gate/tower generation and passage envelope; no inferred projection.','Actual current public street not built here; natural tie can be detailed but no connected network claim.','Actual final service west exit tie slopes and tower collision; lock external service door until verified.','Verify all component collision/support, guard, tread seams and no prior actor changes before any save.']}
assert all(p['bounds_xy'][0]>=42.85 for p in pads+ribs)
O=Path(sys.argv[1]);assert O.is_absolute() and O.drive.upper()=='D:' and not O.exists();O.write_text(json.dumps(result,indent=2),encoding='utf-8');print('OFFLINE MEASURED LAYOUT',len(pads),len(arches),len(ribs),str(O))

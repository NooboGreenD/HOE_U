"""Exact additive front flank chain after B055865. No-gate native actors only, no new packages."""
import hashlib,json,os
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1';prev=D/'next_massing_controlled_rebaseline_densepublic_B055_PROPS_V4.json';assert sha(prev)=='654CB013CA22978B46C65EC2865546F3DCEF4B8FA7C4DE9A5B40167F5CA96EFA';p=read(prev);assert p['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and p['current_actor_count']==865 and p['current_map_sha256']=='9DA66D622A9F2A214FC13452B56298EF3429C7FA0216798E9CBF21907815FDBE'
bc=Path(p['current_snapshot_path']);be=Path(p['current_extra_path']);assert sha(bc)==p['current_snapshot_sha256'] and sha(be)==p['current_extra_sha256'];base,extra=read(bc),read(be);assert len(base)==len(extra)==865
source=R/'tools/ue-editor/place_chernokorye_front_flank_verified.py';assert sha(source)=='6AB5B8097798FF6D686742755F359A6CB66865C3999C2C1397DEF02D41682C8D'
cfg={'FrontNorth':('C1_Rebuild_WallSegment_04_FrontNorth_18m',4000.),'FrontSouthReturnCollinear':('C1_Rebuild_WallSegment_05_FrontSouthReturn_18m',4934.179004553806)};stages=os.environ['HOE_C1_FRONT_REBASELINE_STAGES'].split(',');assert stages in (['FrontNorth'],['FrontSouthReturnCollinear'],list(cfg))
H=json.loads(os.environ['HOE_C1_FRONT_REBASELINE_PROOF_FILES']);assert set(H)==set(stages)
mh=p['current_map_sha256'];chain=[];all_labels=set(p['new_actor_labels_since_original'])
for k in stages:
 h=H[k]
 def exact(key):
  q=Path(h[key]['path']);assert q.parent==D and sha(q)==h[key]['sha256'].upper();return q
 SUR=exact('survey');PV=exact('preview');S=exact('save');V=exact('readback');nc=exact('saved_core');ne=exact('saved_extra');rc=exact('readback_core');re=exact('readback_extra');survey,v,s,r=map(read,(SUR,PV,S,V));label,L=cfg[k]
 assert survey['map']=='/Game/HOE/Maps/Chernokorye_RebuildCandidate' and survey['map_sha256'].upper()==mh
 assert v['status']=='PREVIEW_PASS' and s['status']=='SAVED' and r['status']=='READBACK_PASS' and v['mode']=='PREVIEW' and s['mode']=='SAVE' and r['mode']=='READBACK'
 assert v['previous_map_sha256'].upper()==s['previous_map_sha256'].upper()==mh and s['saved_map_sha256'].upper()==r['previous_map_sha256'].upper()==r['saved_map_sha256'].upper();assert v['saved_map_sha256'] is None
 assert all(z['flank_key']==k and z['survey_sha256'].upper()==sha(SUR) and z['baseline_actor_count']==len(base) and 'no-gate flank' in z['scope']for z in(v,s,r));assert v['baseline_sha256']==s['baseline_sha256']==r['baseline_sha256']
 assert v['preflight']==s['preflight']==r['preflight'] and v['stable_states']and s['stable_states']and r['stable_states'];state=v['stable_states'][-1];assert len(state)==1 and all(z==state for q in(v,s,r)for z in q['stable_states']);z=state[0]
 assert z['label']==label and z['flank_key']==k and abs(z['length_cm']-L)<1. and z['treads']==129 and z['deck_probes']>0 and z['max_deck_error_cm']<.1 and z['max_capsule_contact_error_cm']<1. and z['full_scene_short_sweeps']>0 and z['near_ground_face_probes'] and z['actual_generated_bounds_count']>0 and '9 samples'in z['roof'] and '0 redundant tread candidates'in z['roof'] and len(z['generated_geometry_sha256'])==64
 road=z['protected_old_road'];assert road['top_count']>0 and len(road['walking_sweeps'])>0 and len(road['top_sha256'])==64
 if k=='FrontSouthReturnCollinear':assert z['seam_deck_probes']
 n,nx=read(nc),read(ne);assert n==read(rc) and nx==read(re) and len(n)==len(nx)==len(base)+1 and all(n.get(j)==u for j,u in base.items()) and all(nx.get(j)==u for j,u in extra.items()) and {n[j][0]for j in set(n)-set(base)}=={label}
 chain.append(dict(stage=k,prior_map_sha256=mh,current_map_sha256=s['saved_map_sha256'].upper(),survey_sha256=sha(SUR),preview_sha256=sha(PV),save_sha256=sha(S),readback_sha256=sha(V),core_sha256=sha(nc),extra_sha256=sha(ne),readback_core_sha256=sha(rc),readback_extra_sha256=sha(re),actor_count=len(n),new_labels=[label],new_asset_packages=[],all_old_core_and_extra_exact=True,physical_state=z));mh=s['saved_map_sha256'].upper();base,extra=n,nx;bc,be=nc,ne;all_labels.add(label)
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==mh==os.environ['HOE_C1_FRONT_REBASELINE_CURRENT_MAP_SHA'].upper()
out=dict(status='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT',old_map_sha256=p['old_map_sha256'],old_snapshot_sha256=p['old_snapshot_sha256'],old_extra_sha256=p['old_extra_sha256'],prior_rebaseline_sha256=sha(prev),prior_map_sha256=p['current_map_sha256'],prior_snapshot_sha256=p['current_snapshot_sha256'],prior_extra_sha256=p['current_extra_sha256'],prior_actor_count=865,current_map_sha256=mh,current_snapshot_path=str(bc),current_snapshot_sha256=sha(bc),current_extra_path=str(be),current_extra_sha256=sha(be),current_actor_count=len(base),old_actor_count=297,new_actor_labels_since_original=sorted(all_labels),removed_actor_labels_since_original=p['removed_actor_labels_since_original'],verified_front_flank_chain=chain,scope='Actual additive independent no-gate native wall front flanks, exact all old core and extra including old road, no new packages, no closed perimeter/playable gate or placement authorization.')
dest=D/('next_massing_controlled_rebaseline_frontflanks'+str(len(base))+'.json');assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('FRONT FLANK CONTROLLED REBASELINE PASS',sha(dest),dest)

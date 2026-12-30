"""Exact post-DETACHED734 additive RIGHT/props chain. Parent supplies verified actual proof hashes and current map hash."""
import hashlib,json,os
from pathlib import Path
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
prev=D/'next_massing_controlled_rebaseline_detached734.json';assert sha(prev)=='E5349C8C3A8B2314ED19024E9CBF6012FF9EB7AE502BEF78C147304B75681C34';p=read(prev);assert p['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and p['current_actor_count']==734 and p['current_map_sha256']=='8714749B11A47844EE5FA7CC3E31FD67AFA190CD65B0EACAC60A1D7A7DFA054B'
bc=Path(p['current_snapshot_path']);be=Path(p['current_extra_path']);assert sha(bc)==p['current_snapshot_sha256'] and sha(be)==p['current_extra_sha256'];base,extra=read(bc),read(be);assert len(base)==len(extra)==734
AS='/Game/HOE/World/West/Chernokorye/RebuildPilot/'
cfg={'RIGHTCONTOUR':('right_garden_contour_v1','RIGHT_GARDEN_CONTOUR',{'C1RightGarden_ConnectedPedestrianContour'},{AS+'RightGardenContour/SM_W04_RightGardenContourV1_GreyStone'}),'B055_PROPS_V2':('b055_park_props_v2','B055_PROPS',{'C1B055_Park_Bench','C1B055_Park_Tree01','C1B055_Park_Tree02'},set())}
stages=os.environ['HOE_C1_RIGHT_CHAIN_STAGES'].split(',');assert stages==list(cfg)[:len(stages)] and stages
h=json.loads(os.environ['HOE_C1_RIGHT_CHAIN_PROOF_HASHES']);assert set(h)==set(stages)
assert h['RIGHTCONTOUR']=={'save':'C30A2DC501B5D02E98241BF5F245281FBDD3FB3C0159758A15EEC91650E1E49E','readback':'CA3DAC1F77D976A3E6D2BD97F398C98F3D3CCC780CE03F1D223DE12926A3112A','verified':'67946F5646CCF2719855BA8DF6999DECC2064EE853185EA38E58526FCC4F01CA'}
mh=p['current_map_sha256'];chain=[];all_labels=set(p['new_actor_labels_since_original'])
for k in stages:
 stem,status,labels,packages=cfg[k];sp=D/(stem+'_saved.json');rp=D/(stem+'_saved_readback.json');vr=D/(stem+'_verified_reload.json');nc=D/(stem+'_saved_snapshot.json');ne=D/(stem+'_saved_extra.json');source=D/(stem+'_assembled_unsaved.json')
 hh=h[k];assert set(hh)=={'save','readback','verified'} and sha(sp)==hh['save'].upper() and sha(rp)==hh['readback'].upper() and sha(vr)==hh['verified'].upper()
 s,r,v=read(sp),read(rp),read(vr);assert s['status']==status+'_EXPLICIT_SAVE_PASS' and r['status']==status+'_SAVED_READBACK_PASS' and v['status']==status+'_INDEPENDENT_RELOAD_PASS'
 assert s['prior_map_sha256']==mh and s['prior_core_sha256']==sha(bc) and s['prior_extra_sha256']==sha(be) and s['prior_actor_count']==len(base)
 assert s['map_sha256']==r['map_sha256']==v['map_sha256'] and sha(nc)==s['saved_snapshot_sha256']==v['core_sha256'] and sha(ne)==s['saved_extra_sha256']==v['extra_sha256'] and sha(rp)==v['source_readback_sha256'] and sha(source)==s['sourceproof_sha256']
 assert set(s['new_labels'])==set(v['new_labels'])==set(r['new_actor_labels'])==labels and not s['removed_labels'] and not v['removed_labels'] and set(s['saved_assets'])==set(r['new_asset_packages'])==packages
 if k=='RIGHTCONTOUR':
  assert r['cells']==176 and len(r['physical_surface_probes'])==528 and len(r['dual_source_seams'])==2 and len(r['physical_dual_seam_probes'])==20 and len(r['actual_top_rows'])==89 and len(r['walking_capsules'])==90 and all(z['clear']for z in r['walking_capsules']) and r['actual_rail_margin_m'][0]>=15 and r['pedestrian_only'] and not r['traffic_ready'] and r['cliff_transfer_not_built'] and r['upper_stepped_route_not_built'] and r['max_actual_grade_pct']<=18
  assert s['map_sha256']=='1852CAA5BA680932A71D9BBAA056C4EA382252F4CDDE4C4E7069052AC57A90C8' and sha(nc)=='C8A816749A8EF3D99E1A1990E6946EB0752C4EEA0F7E8DE2BB1175C772E60E20' and sha(ne)=='DFE6B5E7B2C53404BF5517EA578F932AD50AD369BF0E9DDA371A57BB6172D27E'
 if k=='B055_PROPS_V2':assert len(r['props'])==3 and all(z['actual_transform_exact']for z in r['props']) and r['negative_bench_blocked'] and r['positive_clear_capsules']>=9 and all(z['passed']for z in r['walking_capsules'])
 n,nx=read(nc),read(ne);assert len(n)==len(nx)==s['total_actor_count']==v['actor_count']==len(base)+len(labels);assert all(n.get(z)==w for z,w in base.items()) and all(nx.get(z)==w for z,w in extra.items()) and {n[z][0]for z in set(n)-set(base)}==labels
 backup=D/(stem+'_SavedBeforeNext.umap')
 if backup.exists():assert sha(backup)==s['map_sha256']
 chain.append(dict(stage=k,prior_map_sha256=mh,current_map_sha256=s['map_sha256'],save_sha256=sha(sp),readback_sha256=sha(rp),verified_reload_sha256=sha(vr),core_sha256=sha(nc),extra_sha256=sha(ne),actor_count=len(n),new_labels=sorted(labels),all_old_core_and_extra_exact=True,immutable_saved_backup_sha256=sha(backup)if backup.exists()else None));mh=s['map_sha256'];base,extra=n,nx;bc,be=nc,ne;all_labels|=labels
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==mh==os.environ['HOE_C1_RIGHT_CHAIN_CURRENT_MAP_SHA'].upper()
out=dict(status='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT',old_map_sha256=p['old_map_sha256'],old_snapshot_sha256=p['old_snapshot_sha256'],old_extra_sha256=p['old_extra_sha256'],prior_rebaseline_sha256=sha(prev),prior_map_sha256=p['current_map_sha256'],prior_snapshot_sha256=p['current_snapshot_sha256'],prior_extra_sha256=p['current_extra_sha256'],prior_actor_count=734,current_map_sha256=mh,current_snapshot_path=str(bc),current_snapshot_sha256=sha(bc),current_extra_path=str(be),current_extra_sha256=sha(be),current_actor_count=len(base),old_actor_count=297,new_actor_labels_since_original=sorted(all_labels),removed_actor_labels_since_original=p['removed_actor_labels_since_original'],verified_right_chain=chain,scope='Actual additive RIGHT contour and optional B055 props only, all 734 old core and extra exact; no placement authorization.')
dest=D/('next_massing_controlled_rebaseline_right_'+stages[-1]+'.json');assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('RIGHT CHAIN CONTROLLED REBASELINE PASS',sha(dest),dest)

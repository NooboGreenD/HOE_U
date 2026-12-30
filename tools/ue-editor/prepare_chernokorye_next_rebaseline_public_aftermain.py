"""Exact incremental/offline public stage chain after MAIN635. Only MIDSPINE, GARDEN named gate replacement, B055_PROPS."""
import hashlib,json,os
from pathlib import Path
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
prev=D/'next_massing_controlled_rebaseline_main635.json';assert sha(prev)=='01045D6E50834022104FE800904FFFB6FA969CB4E7FEC3A0970248E107AC6FD4';p=read(prev);assert p['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and p['current_actor_count']==635 and p['current_map_sha256']=='C173E6CF5EC0794B4B9E46F18AB1DD4CF246FBDDF9DBBF209258068B5BA45910'
bc=Path(p['current_snapshot_path']);be=Path(p['current_extra_path']);assert sha(bc)==p['current_snapshot_sha256'] and sha(be)==p['current_extra_sha256'];base,extra=read(bc),read(be);assert len(base)==len(extra)==635
AS='/Game/HOE/World/West/Chernokorye/RebuildPilot/'
GATE='C1LowerStreetSkeleton_TemporaryGardenGate'
cfg={'MIDSPINE':('intermediate_public_spine_v1','INTERMEDIATE_PUBLIC_SPINE',{'C1Intermediate_PublicPedestrianSpine'},set(),{AS+'IntermediatePublicSpine/SM_W04_IntermediatePublicSpineV1_GreyStone'},338),
'GARDEN':('lower_garden_arrival_v2','LOWER_GARDEN_ARRIVAL',{'C1LowerGardenArrival_Terraces'},{GATE},{AS+'LowerGardenArrival/SM_W04_LowerGardenArrivalV1_Terraces'},96),
'B055_PROPS':('b055_park_props','B055_PROPS',{'C1B055_Park_Bench','C1B055_Park_Tree01','C1B055_Park_Tree02'},set(),set(),0)}
stages=os.environ['HOE_C1_PUBLIC_CHAIN_STAGES'].split(',');assert stages==list(cfg)[:len(stages)] and stages
# Explicit trusted actual report SHA mapping supplied by parent after actual successful save/readback; no self-selected hash/latest file.
hashes=json.loads(os.environ['HOE_C1_PUBLIC_CHAIN_PROOF_HASHES']);assert set(hashes)==set(stages)
mh=p['current_map_sha256'];chain=[];all_labels=set(p['new_actor_labels_since_original']);removed=set()
for k in stages:
 stem,status,labels,gone,packages,cells=cfg[k];sp=D/(stem+'_saved.json');rp=D/(stem+'_saved_readback.json');vr=D/(stem+'_verified_reload.json');nc=D/(stem+'_saved_snapshot.json');ne=D/(stem+'_saved_extra.json');source=D/(stem+'_assembled_unsaved.json')
 h=hashes[k];assert set(h)>={'save','readback','verified'} and sha(sp)==h['save'].upper() and sha(rp)==h['readback'].upper() and sha(vr)==h['verified'].upper()
 s,r,v=read(sp),read(rp),read(vr);assert s['status']==status+'_EXPLICIT_SAVE_PASS' and r['status']==status+'_SAVED_READBACK_PASS' and v['status']==status+'_INDEPENDENT_RELOAD_PASS'
 assert s['prior_map_sha256']==mh and s['prior_core_sha256']==sha(bc) and s['prior_extra_sha256']==sha(be) and s['prior_actor_count']==len(base)
 assert s['map_sha256']==r['map_sha256']==v['map_sha256'] and sha(nc)==s['saved_snapshot_sha256']==v['core_sha256'] and sha(ne)==s['saved_extra_sha256']==v['extra_sha256'] and sha(rp)==v['source_readback_sha256'] and sha(source)==s['sourceproof_sha256']
 assert set(s['new_labels'])==set(v['new_labels'])==set(r['new_actor_labels'])==labels and set(s['removed_labels'])==set(v['removed_labels'])==gone and set(s['saved_assets'])==set(r['new_asset_packages'])==packages
 if k=='B055_PROPS':assert len(r['props'])==3 and all(x['actual_transform_exact']for x in r['props']) and r['negative_bench_blocked'] and r['positive_clear_capsules']>=9 and all(x['passed']for x in r['walking_capsules'])
 else:
  assert r['cells']==cells and len(r['physical_surface_probes'])==cells*3 and r['walking_capsules'] and all(x['clear']for x in r['walking_capsules']) and r['actual_rail_margin_m'][0]>=15.
  if k=='MIDSPINE':assert len(r['market_source_seams'])==3 and len(r['actual_top_rows'])==170 and len(r['walking_capsules'])==170 and r['pedestrian_only'] and r['cliff_transfer_not_built']
  if k=='GARDEN':
   assert r['temporary_gate_removed_after_supported_clear_route'] and r['expected_removed_actor_label']==GATE and len(r['source_seam_records'])==5
   gate=R/'HOE/Content/HOE/World/West/Chernokorye/RebuildPilot/LowerStreetSkeleton/SM_W04_LowerStreetSkeletonV4_TemporaryGardenGate.uasset';backup=D/'LowerStreetSkeletonV4_SavedAssets/SM_W04_LowerStreetSkeletonV4_TemporaryGardenGate.uasset';assert sha(gate)==sha(backup)
 n,nx=read(nc),read(ne);assert len(n)==len(nx)==s['total_actor_count']==v['actor_count']==len(base)+len(labels)-len(gone)
 keys=set(base)-set(n);assert {base[z][0]for z in keys}==gone and set(extra)-set(nx)==keys and {n[z][0]for z in set(n)-set(base)}==labels
 assert all(n[z]==base[z]and nx[z]==extra[z]for z in set(base)&set(n))
 backup=D/(stem+'_SavedBeforeNext.umap')
 if backup.exists():assert sha(backup)==s['map_sha256']
 chain.append({'stage':k,'prior_map_sha256':mh,'current_map_sha256':s['map_sha256'],'save_sha256':sha(sp),'readback_sha256':sha(rp),'verified_reload_sha256':sha(vr),'core_sha256':sha(nc),'extra_sha256':sha(ne),'actor_count':len(n),'new_labels':sorted(labels),'removed_labels':sorted(gone),'previous_actors_exact_except_named_removal':True,'immutable_saved_backup_sha256':sha(backup)if backup.exists()else None})
 mh=s['map_sha256'];base,extra=n,nx;bc,be=nc,ne;all_labels|=labels;all_labels-=gone;removed|=gone
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==mh==os.environ['HOE_C1_PUBLIC_CHAIN_CURRENT_MAP_SHA'].upper()
out={'status':'CONTROLLED_REBASELINE_PASS_NO_PLACEMENT','old_map_sha256':p['old_map_sha256'],'old_snapshot_sha256':p['old_snapshot_sha256'],'old_extra_sha256':p['old_extra_sha256'],'prior_rebaseline_sha256':sha(prev),'prior_map_sha256':p['current_map_sha256'],'prior_snapshot_sha256':p['current_snapshot_sha256'],'prior_extra_sha256':p['current_extra_sha256'],'prior_actor_count':635,'current_map_sha256':mh,'current_snapshot_path':str(bc),'current_snapshot_sha256':sha(bc),'current_extra_path':str(be),'current_extra_sha256':sha(be),'current_actor_count':len(base),'old_actor_count':297,'new_actor_labels_since_original':sorted(all_labels),'removed_actor_labels_since_original':sorted(removed),'verified_public_chain':chain,'scope':'Chained actual public stages after MAIN635, only exact named new actors and Garden temporary gate removal; no placement authorization.'}
dest=D/('next_massing_controlled_rebaseline_public_'+stages[-1]+'.json');assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('PUBLIC CHAIN CONTROLLED REBASELINE PASS',sha(dest),dest)
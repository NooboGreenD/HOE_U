"""Offline controlled rebaseline ONLY after explicit rear-infill V5c save plus independent reload PASS.
Reads exact old/new snapshots and existing source assets; no UE, no map writes. Requires root explicit approval.
"""
import json,hashlib,copy,os
from pathlib import Path
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
oldmap=D/'WestMassing_SavedBeforeNext.umap';oldc=D/'west_massing_saved_snapshot.json';olde=D/'west_massing_saved_extra.json'
assert sha(oldmap)=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326'
assert sha(oldc)=='64470CAF2C49ADA2A84EE90DB281ECC6CDF2C33E3E4D76561ECCF49F2F03E513' and sha(olde)=='941F2EBDE067164B8F8D7A1B7928144A3AC971C609C96148C1CF5AFFCBFA0521'
savedfile=D/'rear_infill_v5_saved.json';reloadfile=D/'rear_infill_v5c_saved_readback.json';newc=D/'rear_infill_v5_saved_snapshot.json';newe=D/'rear_infill_v5_saved_extra.json';mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap'
saved=read(savedfile);r=read(reloadfile);assert saved['status']=='REAR_INFILL_V5_EXPLICIT_SAVE_PASS' and r['status']=='REAR_INFILL_V5_SAVED_READBACK_PASS'
assert sha(mapfile)==saved['map_sha256']=='B823184186B362D4F764C462AFF1DFAAFBE2045ED93C433FF7D7C0B30E67F4C6' and sha(newc)==saved['saved_snapshot_sha256']=='46AE25E914A6C8CEE35D8058D5FE70F700739F220FEFEB58E038EE8A55C9B1CC' and sha(newe)==saved['saved_extra_sha256']=='8B98110710457085FCC4F648276C28D82A99059C724BF1A3D64E6B105925590A'
old=read(oldc);oldex=read(olde);new=read(newc);newex=read(newe);assert len(old)==len(oldex)==297 and len(new)==len(newex)==300 and set(old)<=set(new) and set(oldex)<=set(newex)
allowed={'C1RearInfill_FittedCourtyard','C1RearInfill_Tree','C1RearInfill_Bench'};assert set(saved['new_labels'])==allowed and {new[k][0]for k in set(new)-set(old)}==allowed
base='/Game/HOE/World/West/Chernokorye/RebuildPilot/RearCourt/';oldpath=base+'SM_W04_ManualRearCourtV4_MainOnly';newpath=oldpath+'_InfillGuard18'
oldasset=R/'HOE/Content/HOE/World/West/Chernokorye/RebuildPilot/RearCourt/SM_W04_ManualRearCourtV4_MainOnly.uasset';oldhash='3BA4882BD58431D46AFC79CC275647B8C6E96FC40D975C1B9D5A817A9DE82AA0'
assert sha(oldasset)==oldhash and saved['old_asset_sha256']==oldhash and set(saved['saved_assets'])=={newpath,base+'SM_W04_RearInfillV5_FittedCourtyard'}
expected=copy.deepcopy(old);guardkey=next(k for k,v in old.items()if v[0]=='C1RearCourt_WalkwayAndGuards');changes=0
for row in expected[guardkey][3]:
 if len(row)>4 and isinstance(row[3],str)and row[3].split('.')[0]==oldpath:row[3]=newpath+'.'+newpath.rsplit('/',1)[1];changes+=1
assert changes==1 and saved['only_changed_existing_actor']=='C1RearCourt_WalkwayAndGuards'
assert all(new[k]==expected[k]for k in old) and all(newex[k]==oldex[k]for k in oldex),'Unauthorized old actor/component diff; stop.'
assert r['guard_revision']['removed_exact_guard_triangles']==36 and r['guard_revision']['remaining_exact_triangles']==4020 and r['F5_guard_closed_actual'] and len(r['physical_surface_probes'])==165 and len(r['prop_checks'])==2 and r['positive_capsules_clear']==70 and r['negative_capsules_blocked_as_expected']==6 and r['walking_capsule_failure_count']==0 and r['retained_main_surface_probes']==225 and len(r['seams'])==2
out={'status':'CONTROLLED_REBASELINE_PASS_NO_PLACEMENT','old_map_sha256':sha(oldmap),'old_snapshot_sha256':sha(oldc),'old_extra_sha256':sha(olde),'current_map_sha256':sha(mapfile),'current_snapshot_path':str(newc),'current_snapshot_sha256':sha(newc),'current_extra_path':str(newe),'current_extra_sha256':sha(newe),'current_actor_count':300,'old_actor_count':297,'only_changed_existing_actor':'C1RearCourt_WalkwayAndGuards','only_existing_component_change':{'old_mesh':oldpath,'new_mesh':newpath},'new_actor_labels':sorted(allowed),'save_report_sha256':sha(savedfile),'independent_reload_report_sha256':sha(reloadfile),'old_guard_asset_immutable_sha256':oldhash,'all_other_existing_actor_and_extra_states_exact':True,'scope':'New baseline only after saved + independently reloaded rear-infill V5c; no layout or placement authorization.'}
dest=D/'next_massing_controlled_rebaseline_v5c.json';assert not dest.exists(),'Refuse overwrite existing baseline proof'
dest.write_text(json.dumps(out,indent=2),encoding='utf-8');print('CONTROLLED REBASELINE PASS',sha(dest),dest)

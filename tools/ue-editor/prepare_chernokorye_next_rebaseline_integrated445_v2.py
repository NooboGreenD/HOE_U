"""Offline verified chain wall317 → exact ALL16 445; never generic baseline bypass, no UE/map writes."""
import hashlib,json,os
from pathlib import Path
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
prev=D/'next_massing_controlled_rebaseline_wall317.json';assert sha(prev)==os.environ['HOE_C1_WALL317_REBASELINE_SHA'].upper();p=read(prev)
assert p['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and p['old_map_sha256']=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and p['prior_rebaseline_sha256']=='CD6E9E57456AE801B4C9BF5B606A51E94F009CD4A0F603BA9927F3F3A18685C1' and p['current_map_sha256']=='B7B62345E8CC1F0A680AD844BF77D26D196C848784097B0A44C6792E9FE99C9B' and p['current_actor_count']==317 and p['all_prior_315_actor_and_extra_states_exact']
bc=Path(p['current_snapshot_path']);be=Path(p['current_extra_path'])
assert sha(bc)==p['current_snapshot_sha256']=='AEFB0858B68346E0A59F9262B26C6A3317EF45B6803E2F9AB6872F692AAE8819' and sha(be)==p['current_extra_sha256']=='F11DDA2A734225B52477F1420F301F14BA1857F03EAEED57C4A71B98075DD16D'
source=D/'lower_integrated_actual_prefit.json';assert sha(source)=='00BC250E32B45117ECF94584578DB91685FC6C9A0C622B450FAC95EEF332B840';fit=read(source);lots=[q for q in fit['lots']if q['status']=='SUPPORTED_COARSE_MASSING_PREFIT_CONDITIONAL'];assert len(lots)==16
assetbase='/Game/HOE/World/West/Chernokorye/RebuildPilot/IntegratedMassing/';asset_packages={assetbase+'SM_W04_IntegratedMass_'+q['id']+'_Basement'for q in lots};partlabels={'C1IntegratedMass_'+q['id']+'_'+v['name'].split('_')[-1]for q in lots for v in q['source_manifest_parts']};labels=partlabels|{'C1IntegratedMass_'+q['id']+'_Foundation'for q in lots};assert len(labels)==128 and len(partlabels)==112 and len(asset_packages)==16
saved=D/'lower_integrated_mass_ALL16_saved.json';reload=D/'lower_integrated_mass_ALL16_v2_saved_readback.json';pre=Path(os.environ['HOE_C1_INTEGRATED_PREFLIGHT_PATH'])
assert pre.parent==D and sha(pre)==os.environ['HOE_C1_INTEGRATED_PREFLIGHT_SHA'].upper()
assert sha(saved)==os.environ['HOE_C1_INTEGRATED_SAVE_SHA'].upper() and sha(reload)==os.environ['HOE_C1_INTEGRATED_READBACK_SHA'].upper()
s,r,f=read(saved),read(reload),read(pre);assert s['status']=='INTEGRATED_MASS_ALL16_EXPLICIT_SAVE_PASS' and r['status']=='INTEGRATED_MASS_SAVED_READBACK_PASS' and f['status']=='INTEGRATED_MASS_PREFLIGHT_PASS_NO_PLACEMENT'
assert s['prior_map_sha256']==p['current_map_sha256']==f['map_sha256'] and f['baseline_sha256']==sha(bc) and set(f['new_actor_labels'])==labels and set(f['new_asset_packages'])==asset_packages
proof=s['proof'];assert proof['status']=='INTEGRATED_MASS_PHYSICAL_PASS_UNSAVED' and proof['map_sha256']==p['current_map_sha256'] and proof['baseline_sha256']==sha(bc)
def proof_ok(q):
 return q['batch']=='ALL16' and len(q['lot_ids'])==16 and set(q['lot_ids'])=={v['id']for v in lots} and q['asset_part_count']==112 and len(q['part_proof'])==112 and q['all_parts_unit_scale'] and all(v['unit_scale']for v in q['part_proof']) and {v['label']for v in q['part_proof']}==partlabels and set(q['new_actor_labels'])==labels and set(q['new_asset_packages'])==asset_packages and len(q['physical_slab_probes'])==400 and len(q['physical_wall_probes'])>=790 and q['placeholder_only'] and not q['playable_entries_certified']
assert proof_ok(proof) and proof_ok(r) and len(r['physical_wall_probes'])==len(proof['physical_wall_probes'])
assert s['total_actor_count']==445 and set(s['new_labels'])==labels and set(s['saved_assets'])==asset_packages
nc=D/'lower_integrated_mass_ALL16_saved_snapshot.json';ne=D/'lower_integrated_mass_ALL16_saved_extra.json';mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap'
assert sha(mapfile)==s['map_sha256']==r['map_sha256']==os.environ['HOE_C1_INTEGRATED_CURRENT_MAP_SHA'].upper()
assert sha(nc)==s['saved_snapshot_sha256']==r['baseline_sha256']==os.environ['HOE_C1_INTEGRATED_CURRENT_CORE_SHA'].upper() and sha(ne)==s['saved_extra_sha256']==os.environ['HOE_C1_INTEGRATED_CURRENT_EXTRA_SHA'].upper()
b,bx,n,nx=read(bc),read(be),read(nc),read(ne);assert len(b)==len(bx)==317 and len(n)==len(nx)==445 and set(b)<=set(n) and set(bx)<=set(nx)
assert all(n[k]==b[k]for k in b) and all(nx[k]==bx[k]for k in bx),'Existing 317 actor/core/extra changed; stop.'
assert {n[k][0]for k in set(n)-set(b)}==labels
out={'status':'CONTROLLED_REBASELINE_PASS_NO_PLACEMENT','old_map_sha256':p['old_map_sha256'],'old_snapshot_sha256':p['old_snapshot_sha256'],'old_extra_sha256':p['old_extra_sha256'],'prior_rebaseline_sha256':sha(prev),'prior_map_sha256':p['current_map_sha256'],'prior_snapshot_sha256':sha(bc),'prior_extra_sha256':sha(be),'prior_actor_count':317,'current_map_sha256':sha(mapfile),'current_snapshot_path':str(nc),'current_snapshot_sha256':sha(nc),'current_extra_path':str(ne),'current_extra_sha256':sha(ne),'current_actor_count':445,'old_actor_count':297,'new_actor_labels_since_prior':sorted(labels),'new_actor_labels_since_original':sorted(labels|set(p['new_actor_labels_since_original'])),'prefit_report_sha256':sha(source),'actual_preflight_report_sha256':sha(pre),'save_report_sha256':sha(saved),'independent_reload_report_sha256':sha(reload),'all_prior_317_actor_and_extra_states_exact':True,'scope':'Chained ALL16 445 baseline after saved + independent reload. Placeholder massing only; no playable entries certified and no new layout/placement authorization.'}
dest=D/'next_massing_controlled_rebaseline_integrated445.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('INTEGRATED445 CONTROLLED REBASELINE PASS',sha(dest),dest)

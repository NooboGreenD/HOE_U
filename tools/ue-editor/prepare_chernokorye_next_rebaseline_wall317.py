"""Offline verified chain D3E → courtyard → East315 → backwall317; no UE/map writes."""
import hashlib,json,os
from pathlib import Path
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
prev=D/'next_massing_controlled_rebaseline_east_two_v3.json';assert sha(prev)=='CD6E9E57456AE801B4C9BF5B606A51E94F009CD4A0F603BA9927F3F3A18685C1';p=read(prev)
assert p['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and p['old_map_sha256']=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and p['current_map_sha256']=='74047D075C23C6C8BBBBBD7B015EF7F54F843B4E66FF85B958597124F4B15884' and p['current_actor_count']==315
bc=Path(p['current_snapshot_path']);be=Path(p['current_extra_path'])
assert sha(bc)==p['current_snapshot_sha256']=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515' and sha(be)==p['current_extra_sha256']=='57117D45BDF1CD24F5E613296D6C9A0470E283833BEAEEA93D9B37A05CD2AD3F'
saved=D/'Backwall-save-20261230_035013.json';reload=D/'Backwall-readback-20261230_035136.json';backup=D/'BeforeBackwallPair-20261230_035013.umap'
assert sha(saved)=='9D4F62B2C99BCB1BBE85911079A06F81981402EB9D5713C6A4FE3A16CA5DE336' and sha(reload)=='567631655D1DB758A7FAF2E790A0ADE3EB7F2A294C54C77975A3AB2505E8F093' and sha(backup)==p['current_map_sha256']
s,r=read(saved),read(reload);assert s['status']=='SAVED' and r['status']=='READBACK_PASS' and s['mode']=='SAVE' and r['mode']=='READBACK' and s['previous_map_sha256'].upper()==p['current_map_sha256']
expected='B7B62345E8CC1F0A680AD844BF77D26D196C848784097B0A44C6792E9FE99C9B'
assert s['saved_map_sha256'].upper()==r['previous_map_sha256'].upper()==r['saved_map_sha256'].upper()==expected and s['baseline_actor_count']==r['baseline_actor_count']==315 and s['baseline_sha256']==r['baseline_sha256'] and s['survey_sha256']==r['survey_sha256']
assert s['preflight']==r['preflight'] and s['stable_states'][-1]==r['stable_states'][0]
walllabels={'C1_Rebuild_WallSegment_02_BackWest_18m','C1_Rebuild_WallSegment_03_Northwest_18m'}
proof=r['stable_states'][0];assert {v['label']for v in proof}==walllabels and sum(v['treads']for v in proof)==258 and sum(v['deck_probes']for v in proof)==123 and sum(v['full_scene_short_sweeps']for v in proof)==117 and all(v['max_deck_error_cm']==0 and v['max_capsule_contact_error_cm']<.01 and v['generated_geometry_sha256']for v in proof)
nc=D/'lower_integrated_mass_ALL16_prior_core.json';ne=D/'lower_integrated_mass_ALL16_prior_extra.json';meta=D/'lower_integrated_mass_ALL16_prior_meta.json'
assert sha(nc)=='AEFB0858B68346E0A59F9262B26C6A3317EF45B6803E2F9AB6872F692AAE8819' and sha(ne)=='F11DDA2A734225B52477F1420F301F14BA1857F03EAEED57C4A71B98075DD16D' and sha(meta)=='74518B92E52F254A0EC139A7541538F501F345CAD7224EB191155B70E2DBB13D'
m=read(meta);assert m['map_sha256']==expected and m['core_sha256']==sha(nc) and m['extra_sha256']==sha(ne) and m['actor_count']==317 and set(m['wall_labels'])==walllabels
b,bx,n,nx=read(bc),read(be),read(nc),read(ne);assert len(b)==len(bx)==315 and len(n)==len(nx)==317 and set(b)<=set(n) and set(bx)<=set(nx)
assert all(n[k]==b[k]for k in b) and all(nx[k]==bx[k]for k in bx),'Existing 315 actor/core/extra changed; stop.'
assert {n[k][0]for k in set(n)-set(b)}==walllabels
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==expected,'Run wall chain while verified wall317 map is current.'
out={'status':'CONTROLLED_REBASELINE_PASS_NO_PLACEMENT','old_map_sha256':p['old_map_sha256'],'old_snapshot_sha256':p['old_snapshot_sha256'],'old_extra_sha256':p['old_extra_sha256'],'prior_rebaseline_sha256':sha(prev),'prior_map_sha256':p['current_map_sha256'],'prior_snapshot_sha256':sha(bc),'prior_extra_sha256':sha(be),'prior_actor_count':315,'current_map_sha256':sha(mapfile),'current_snapshot_path':str(nc),'current_snapshot_sha256':sha(nc),'current_extra_path':str(ne),'current_extra_sha256':sha(ne),'current_actor_count':317,'old_actor_count':297,'new_actor_labels_since_prior':sorted(walllabels),'new_actor_labels_since_original':sorted(walllabels|set(p['new_actor_labels_since_original'])),'save_report_sha256':sha(saved),'independent_reload_report_sha256':sha(reload),'all_prior_315_actor_and_extra_states_exact':True,'scope':'Chained wall317 baseline only after saved + independent reload + exact 315 live old core/extra; no layout or placement authorization.'}
dest=D/'next_massing_controlled_rebaseline_wall317.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('WALL317 CONTROLLED REBASELINE PASS',sha(dest),dest)
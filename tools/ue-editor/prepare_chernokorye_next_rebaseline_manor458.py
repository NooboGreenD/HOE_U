"""Offline verified chain 445 → Hauliers450 → street452 → R1 453 → B055454 → Manor458. No map changes."""
import hashlib,json,os
from pathlib import Path
assert os.environ.get('HOE_C1_NEXT_REBASELINE_APPROVED')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
prev=D/'next_massing_controlled_rebaseline_integrated445.json';assert sha(prev)=='CCFD2D7432BE550F33820BA852E6BBBD4ED73604B22038C2946069AA8E521CCC';p=read(prev)
assert p['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and p['old_map_sha256']=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and p['current_map_sha256']=='B9BCC701473A0A1A13C0A27810FAF9C038D6E25B621DAD52C379B2DB2E0C99A8' and p['current_actor_count']==445
bc=Path(p['current_snapshot_path']);be=Path(p['current_extra_path']);assert sha(bc)==p['current_snapshot_sha256'] and sha(be)==p['current_extra_sha256'];base,extra=read(bc),read(be);assert len(base)==len(extra)==445
mh=p['current_map_sha256'];stages=[];all_labels=set(p['new_actor_labels_since_original'])
records=[
('hauliers_native_v5','8CAC5FEAB89448C8847328A80E57AA5E90B13272F01F5B20F10FCC2E81678219','3C13E57E0257290A4BCAE3388E76C0B89D1CCD0D83F106DC18A706715E8634EE','HAULIERS_NATIVE_V5_EXPLICIT_SAVE_PASS','NATIVE_HAULIERS_V5_SAVED_READBACK_PASS',450,{'C1HauliersStage1_'+n for n in ('NativeSource','RoadBed','Pavers','Curbs','TemporaryBarrier')}),
('lower_street_skeleton_v4','24C5595A519EB578A1920DA5484DA576A2A614DE0F30E3F5892CEB5FA96EE4D2','6D6F73FE4A49CEA126BF90EFEEF202127446447B95185C85DB61EFA4A496FB1B','LOWER_STREET_SKELETON_EXPLICIT_SAVE_PASS','LOWER_STREET_SKELETON_SAVED_READBACK_PASS',452,{'C1LowerStreetSkeleton_ConnectedPedestrian','C1LowerStreetSkeleton_TemporaryGardenGate'}),
('r1_hauliers_connector','27F861A7949AAB8A95B8A2B01C8E4D90F24D498D77FC2FA4749B342A5C8E5C6B','D998858B2F6A50978D4FDF7E1FAA1C5884DAAF8F609307E971932ED9EF1C59EE','R1_HAULIERS_CONNECTOR_EXPLICIT_SAVE_PASS','R1_HAULIERS_CONNECTOR_SAVED_READBACK_PASS',453,{'C1R1_HauliersPedestrianConnector'}),
('b055_open_forecourt_v4','C2A364813FB1331790F83A86F8BFDE37058FBDE0F6C3A6819492D4D406AE5B7C','D15DD4C1FA1A84118DEA5E7F854BF54803337D887D2B3F07079D5212D43103D5','B055_OPEN_FORECOURT_EXPLICIT_SAVE_PASS','B055_OPEN_FORECOURT_SAVED_READBACK_PASS',454,{'C1B055_OpenForecourt'})]
for stem,sh,rh,ss,rs,count,labels in records:
 sp=D/(stem+'_saved.json');rp=D/(stem+'_saved_readback.json');nc=D/(stem+'_saved_snapshot.json');ne=D/(stem+'_saved_extra.json');assert sha(sp)==sh and sha(rp)==rh
 s,r=read(sp),read(rp);assert s['status']==ss and r['status']==rs and s['prior_map_sha256']==mh and s['total_actor_count']==count and set(s['new_labels'])==labels
 assert sha(nc)==s['saved_snapshot_sha256'] and sha(ne)==s['saved_extra_sha256']
 if 'map_sha256'in r:assert r['map_sha256']==s['map_sha256']
 n,nx=read(nc),read(ne);assert len(n)==len(nx)==count and all(n.get(k)==v for k,v in base.items()) and all(nx.get(k)==v for k,v in extra.items()) and {n[k][0]for k in set(n)-set(base)}==labels
 stages.append({'stage':stem,'prior_map_sha256':mh,'current_map_sha256':s['map_sha256'],'save_sha256':sh,'readback_sha256':rh,'actor_count':count,'new_labels':sorted(labels),'snapshot_sha256':sha(nc),'extra_sha256':sha(ne)});mh=s['map_sha256'];base,extra=n,nx;all_labels|=labels
assert mh=='6867071EEFBCA033169AD42BEB330348E8316F7410A1AED095AE832608400800'
sp=D/'ManorActual-SAVE-20261230_043138.json';rp=D/'ManorActual-READBACK-20261230_043308.json';nc=D/'ManorRootCore-20261230_043308.json';ne=D/'ManorRootExtra-20261230_043308.json'
assert sha(sp)=='5622D6AC3B238ADFAA89A4CBC429A2FA2F730DC6A0B8A0F76BED7D579CE667AC' and sha(rp)=='3E65CE370E33FEE614A14D8B10A9139171B1D172694C11C5B9FAB9E75E85563A' and sha(nc)=='5F9975E40E36FF9021C7763EC6651041574E6B558C098CB2D320AA4C26B67528' and sha(ne)=='65DB1A504B629040FABFCD423F43E642EDD0469C804C302C61E21E37F501ACF4'
s,r=read(sp),read(rp);newhash='40014C950ACE2486A626FC5D8653E4CD76131E67601B7A2E66299E616A167E15';assert s['status']=='SAVED_TEMP_VISUAL_ONLY' and r['status']=='READBACK_PASS' and s['old_map_sha256'].upper()==mh and s['saved_map_sha256'].upper()==r['old_map_sha256'].upper()==r['saved_map_sha256'].upper()==newhash and s['baseline_actor_count']==r['baseline_actor_count']==454 and s['baseline_sha256']==r['baseline_sha256']
n,nx=read(nc),read(ne);labels={'C1_TemporaryManorBlockout_'+v for v in ('GreatHall','CentralPavilion','LeftWing','RightWing')};assert len(n)==len(nx)==458 and all(n.get(k)==v for k,v in base.items()) and all(nx.get(k)==v for k,v in extra.items()) and {n[k][0]for k in set(n)-set(base)}==labels
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==newhash,'Use only while exact Manor458 map remains current'
all_labels|=labels
out={'status':'CONTROLLED_REBASELINE_PASS_NO_PLACEMENT','old_map_sha256':p['old_map_sha256'],'old_snapshot_sha256':p['old_snapshot_sha256'],'old_extra_sha256':p['old_extra_sha256'],'prior_rebaseline_sha256':sha(prev),'prior_map_sha256':p['current_map_sha256'],'prior_snapshot_sha256':sha(bc),'prior_extra_sha256':sha(be),'prior_actor_count':445,'current_map_sha256':newhash,'current_snapshot_path':str(nc),'current_snapshot_sha256':sha(nc),'current_extra_path':str(ne),'current_extra_sha256':sha(ne),'current_actor_count':458,'old_actor_count':297,'new_actor_labels_since_original':sorted(all_labels),'verified_intermediate_chain':stages,'manor_save_sha256':sha(sp),'manor_readback_sha256':sha(rp),'all_prior_454_actor_and_extra_states_exact':True,'scope':'Chained verified exact saved phases through Manor458; no placement authorization, manor temporary visual only.'}
dest=D/'next_massing_controlled_rebaseline_manor458.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('MANOR458 CONTROLLED REBASELINE PASS',sha(dest),dest)
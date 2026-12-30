"""Pure geometry helpers, staged only. Input actual transformed LOD0 triangles; caller supplies Landscape/channel vertical trace.
Never moves actors or edits terrain. Units cm, tuple xyz.
"""
import math
def lower_envelope(triangles,resolution=7):
    points=[p for tri in triangles for p in tri]
    if not points or resolution<3:raise ValueError("Missing or inadequate actual mesh geometry")
    xmin,xmax=min(p[0] for p in points),max(p[0] for p in points)
    ymin,ymax=min(p[1] for p in points),max(p[1] for p in points)
    zmin,zmax=min(p[2] for p in points),max(p[2] for p in points)
    height=zmax-zmin
    if xmax-xmin<1 or ymax-ymin<1 or height<1:raise ValueError("Degenerate mesh")
    samples=[]
    for i in range(resolution):
        x=xmin+(xmax-xmin)*(i+.5)/resolution
        for j in range(resolution):
            y=ymin+(ymax-ymin)*(j+.5)/resolution
            zs=[]
            for a,b,c in triangles:
                dx,dy=b[0]-a[0],b[1]-a[1];ex,ey=c[0]-a[0],c[1]-a[1];det=dx*ey-dy*ex
                if abs(det)<1.e-9:continue
                qx,qy=x-a[0],y-a[1]
                u=(qx*ey-qy*ex)/det;v=(dx*qy-dy*qx)/det
                if u>=-1.e-7 and v>=-1.e-7 and u+v<=1.0000001:zs.append(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))
            if zs:samples.append((x,y,min(zs)))
    if len(samples)<5:raise ValueError("Too few occupied lower-envelope cells")
    # Rounded-rock skirt isn't automatically a bearing base; choose lowest physically occupied support core.
    core=[p for p in samples if p[2]<=zmin+height*.16]
    if len(core)<3:
        core=sorted(samples,key=lambda p:p[2])[:max(3,len(samples)//5)]
    return samples,core,height
def solve_vertical(samples,core,height,trace_ground):
    """Triangles already yaw/pitch/roll transformed. Return admissible Z translation and metrics or None.
    trace_ground(x,y,z) must hit actual designated Landscape/channel, ignore props; no fallback height."""
    measured={}
    for p in samples:
        hit=trace_ground(*p)
        if hit is None or not math.isfinite(hit):return None
        measured[p]=hit-p[2]
    base=sorted(measured[p] for p in core)
    embed=max(1.,min(10.,height*.035))
    # Keep highest bearing points in contact; reject inconsistent steep-support residual rather than sink deeply.
    z=base[-1]-embed
    gap_limit=max(2.,height*.03);hard_gap=max(3.,height*.05);max_bury=max(2.,height*.15)
    residual=[z-v for v in base]
    coverage=sum(-max_bury<=r<=gap_limit for r in residual)/len(residual)
    if coverage<1. or max(residual)>hard_gap or min(residual)<-max_bury:return None
    all_residual=[z-v for v in measured.values()]
    # Natural outer round skirt may be above surface; reject excessive buried outer geometry, not rounded silhouette.
    if min(all_residual)<-max_bury:return None
    return {"translation_z_cm":z,"embed_target_cm":embed,"core_contact_fraction":coverage,
            "core_worst_gap_cm":max(0.,max(residual)),"worst_burial_cm":max(0.,-min(all_residual)),
            "occupied_samples":len(samples),"core_samples":len(core)}

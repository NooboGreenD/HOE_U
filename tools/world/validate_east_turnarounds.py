"""Independently validate the turnaround plan without changing it or Unreal."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
old = json.loads((ROOT / "HOE/Saved/HoeEastStationAlignedPlan.json").read_text(encoding="utf-8"))
new = json.loads((ROOT / "HOE/Saved/HoeEastTurnaroundPlan.json").read_text(encoding="utf-8"))
issues = []
if len(old["lines"]) != 122 or len(new["lines"]) != 133:
    issues.append("record counts")
old_by_key = {(line["section"], line["role"], line["title"]): line for line in old["lines"]}
loops = [line for line in new["lines"] if line["role"] == "turnaround"]
if len(loops) != 11:
    issues.append("loop count")
changed_next = []
for line in new["lines"]:
    if line["role"] == "turnaround":
        continue
    source = old_by_key.get((line["section"], line["role"], line["title"]))
    if source is None:
        issues.append("missing original %s" % line["section"])
        continue
    if line["points"] != source["points"]:
        issues.append("original points changed %s" % line["section"])
    if line["next_section"] != source["next_section"]:
        changed_next.append(line["section"])
        loop = next((candidate for candidate in loops if candidate["section"] == line["next_section"]), None)
        if loop is None:
            issues.append("arrival does not enter loop %s" % line["section"])
        elif math.dist(line["points"][-1], loop["points"][0]) > 0.01:
            issues.append("arrival join %s" % line["section"])
if len(changed_next) != 11:
    issues.append("changed arrival count")

def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def intersects(a, b, c, d):
    return cross(a,b,c)*cross(a,b,d)<-1e-5 and cross(c,d,a)*cross(c,d,b)<-1e-5

for loop in loops:
    departure = next((line for line in new["lines"] if line["section"] == loop["next_section"]), None)
    if departure is None or math.dist(loop["points"][-1], departure["points"][0]) > 0.01:
        issues.append("departure join %s" % loop["section"])
        continue
    if loop["points"][0] != loop["points"][-1]:
        issues.append("loop not closed at terminal %s" % loop["section"])
    incoming_h = [loop["points"][1][k]-loop["points"][0][k] for k in (0,1)]
    outgoing_h = [loop["points"][-1][k]-loop["points"][-2][k] for k in (0,1)]
    departure_h = [departure["points"][1][k]-departure["points"][0][k] for k in (0,1)]
    def unit(v):
        length = math.hypot(*v)
        return [x/length for x in v]
    tangent_dot = sum(a*b for a,b in zip(unit(outgoing_h), unit(departure_h)))
    if tangent_dot < 0.9999:  # final chord of the 192-sample analytic cubic
        issues.append("departure tangent %s dot %.8f" % (loop["section"], tangent_dot))
    if sum(a*b for a,b in zip(unit(incoming_h), unit(outgoing_h))) > -0.999:
        issues.append("not a reversal %s" % loop["section"])
    radii = []
    for a,b,c in zip(loop["points"], loop["points"][1:], loop["points"][2:]):
        ab,bc,ca=math.dist(a[:2],b[:2]),math.dist(b[:2],c[:2]),math.dist(c[:2],a[:2])
        area2=abs(cross(a,b,c))
        if area2>1e-6:
            radii.append(ab*bc*ca/area2)
    if not radii or min(radii)<14000:
        issues.append("radius %s" % loop["section"])
    points=loop["points"]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        for j in range(i+2,len(points)-1):
            if i==0 and j==len(points)-2:
                continue
            if intersects(a,b,points[j],points[j+1]):
                issues.append("self intersection %s" % loop["section"])
                break
        if issues and issues[-1]=="self intersection %s"%loop["section"]:
            break
    if loop.get("profile_status") != "ground_sampling_required":
        issues.append("profile gate %s" % loop["section"])
report={"status":"passed_plan_only" if not issues else "failed","original_records":len(old["lines"]),
        "loop_records":len(loops),"network_records_after_install":len(new["lines"])+66,
        "changed_arrivals":changed_next,"issues":issues,
        "ground_profile_status":"required_before_unreal_write"}
out=ROOT/"HOE/Saved/HoeEastTurnaroundIndependentValidation.json"
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if issues:
    raise SystemExit(1)

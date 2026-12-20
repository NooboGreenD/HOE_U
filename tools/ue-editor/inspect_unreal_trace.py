import json
from pathlib import Path
import unreal as u
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
hit = u.SystemLibrary.line_trace_single(world, u.Vector(0,0,100000), u.Vector(0,0,-100000), u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, True)
report = {"hit_type": type(hit).__name__ if hit else None,
          "hit_members": [x for x in dir(hit) if not x.startswith("_")] if hit else [],
          "system_break": [x for x in dir(u.SystemLibrary) if "hit" in x.lower()],
          "gameplay_break": [x for x in dir(u.GameplayStatics) if "hit" in x.lower()],
          "hit_dict": hit.to_dict() if hit else None}
Path("E:/HOE_5/HOE_U/HOE/Saved/HoeTraceAPI.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
print(json.dumps(report))

#include "HOEForgeboxFortressGateSeamAuthoring.h"
#include "HOEForgeboxFortressRoofPrune.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNode.h"
#include "EdGraph/EdGraphPin.h"
#include "Engine/Blueprint.h"
#include "GameFramework/Actor.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/SCS_Node.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "Engine/World.h"
#include "Editor.h"
#include "Materials/MaterialInterface.h"
#include "StaticMeshResources.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "ScopedTransaction.h"
#include "UObject/Package.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxFortressGateSeam"
namespace
{
const TCHAR* SourcePath = TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneCandidate.BP_HOE_FortressWallSpline_Detailed_StairStoneCandidate");
const TCHAR* VariantPath = TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate.BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate");
const TCHAR* KitRoot = TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/StairStoneSeamCandidate/Meshes/");
const TCHAR* ActiveKitRoot = TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/StairStoneCandidate/Meshes/");
const TCHAR* Keys[] = { TEXT("SM_Fortress_GatehouseFinalLanding_StairStoneCandidate") };
constexpr int32 KeyCount = UE_ARRAY_COUNT(Keys);
const TCHAR* CandidateKeys[] = { TEXT("SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate") };
static_assert(UE_ARRAY_COUNT(CandidateKeys)==KeyCount);
struct FRef
{
    int32 Index = INDEX_NONE;
    bool bDetailed = false;
    UEdGraphPin* Pin = nullptr;
    UStaticMeshComponent* Template = nullptr;
};
struct FRefs
{
    TArray<FRef> Edits;
    int32 Prototype[KeyCount] = {};
    int32 Detailed[KeyCount] = {};
    bool bForeignOuter = false;
    bool bUnsupportedDefault = false;
};

UStaticMesh* PrototypeMesh(int32 I)
{
    const FString Name = Keys[I];
    return LoadObject<UStaticMesh>(nullptr, *(FString(ActiveKitRoot) + Name + TEXT(".") + Name));
}

// UV changes can split render vertices; compare every triangle's world-free position
// signature, not vertex count. 0.05 cm grid is far below the art contract tolerance.
struct FTriKey { int32 Material=INDEX_NONE; FIntVector P[3]; };
bool LessPoint(const FIntVector& A,const FIntVector& B)
{ return A.X!=B.X?A.X<B.X:A.Y!=B.Y?A.Y<B.Y:A.Z<B.Z; }
bool LessTri(const FTriKey& A,const FTriKey& B)
{
    if(A.Material!=B.Material)return A.Material<B.Material;
    for(int32 I=0;I<3;++I){if(A.P[I]==B.P[I])continue;return LessPoint(A.P[I],B.P[I]);}return false;
}
bool GetTriKeys(UStaticMesh* Mesh,TArray<FTriKey>& Out,bool bExpectedTrim,int32& TargetCount,int32& ChangedCount,FString& Report)
{
    const FStaticMeshRenderData* R=Mesh?Mesh->GetRenderData():nullptr;
    if(!R||R->LODResources.IsEmpty()){Report=TEXT("Missing LOD0 render data");return false;}
    const FStaticMeshLODResources& L=R->LODResources[0];
    const auto& P=L.VertexBuffers.PositionVertexBuffer;const FIndexArrayView IX=L.IndexBuffer.GetArrayView();
    const auto& Materials=Mesh->GetStaticMaterials();
    if(!P.GetVertexData()||IX.Num()<=0||IX.Num()%3||Materials.Num()!=7){Report=TEXT("Missing render geometry or exact seven material slots");return false;}
    int32 Ashlar=INDEX_NONE;for(int32 I=0;I<Materials.Num();++I)if(Materials[I].MaterialSlotName==FName(TEXT("Ashlar"))){if(Ashlar!=INDEX_NONE){Report=TEXT("Duplicate Ashlar material slot");return false;}Ashlar=I;}
    if(Ashlar==INDEX_NONE){Report=TEXT("Missing exact Ashlar slot");return false;}
    // Every render triangle must be claimed exactly once by an actual LOD0 section.
    // No geometry-script conversion (which welds/drops 34 of these triangles).
    TArray<int32> SlotByTri;SlotByTri.Init(INDEX_NONE,IX.Num()/3);int32 Counts[7]={},BoxCounts[7]={};
    for(const FStaticMeshSection& Section:L.Sections)
    {
        if(Section.MaterialIndex<0||Section.MaterialIndex>=Materials.Num()||Section.FirstIndex%3||uint64(Section.FirstIndex)+uint64(Section.NumTriangles)*3>uint64(IX.Num())){Report=TEXT("Invalid LOD0 section/material range");return false;}
        const int32 First=int32(Section.FirstIndex/3);for(uint32 J=0;J<Section.NumTriangles;++J){int32& S=SlotByTri[First+J];if(S!=INDEX_NONE){Report=TEXT("Overlapping LOD0 render section ranges");return false;}S=Section.MaterialIndex;++Counts[S];}
    }
    Out.Reserve(IX.Num()/3);TargetCount=ChangedCount=0;
    constexpr float SY=3500.f/1880.f;
    for(int32 I=0;I<IX.Num();I+=3)
    {
        const int32 Slot=SlotByTri[I/3];if(Slot==INDEX_NONE){Report=TEXT("Unclaimed render triangle");return false;}
        FVector3f V[3];
        for(int32 J=0;J<3;++J){const uint32 K=IX[I+J];if(K>=P.GetNumVertices())return false;V[J]=P.VertexPosition(K);if(V[J].ContainsNaN())return false;}
        bool bBoxRegion=false;
        if(bExpectedTrim)
        {
            for(const float Side:{-1.f,1.f})for(const float Rim:{-1.f,1.f})
            {
                bool bBox=true;
                for(const FVector3f& Q:V)
                {
                    const float X=Rim*Q.X*3.f,Y=Side*Q.Y*SY,Z=Q.Z*(2500.f/1200.f);
                    if(X<315.f-.02f||X>384.f+.02f||Y<1750.f-.02f||Y>1873.f+.02f||Z<2300.f-.02f||Z>2500.f+.02f){bBox=false;break;}
                }
                bBoxRegion|=bBox;
            }
        }
        if(bBoxRegion)++BoxCounts[Slot];
        // Match the source Blender selection EXACTLY: bounds AND named Ashlar.
        if(bBoxRegion&&Slot==Ashlar)
        {
            ++TargetCount;
            for(FVector3f& Q:V)if(FMath::IsNearlyEqual(FMath::Abs(Q.Y*SY),1873.f,.02f)){Q.Y=FMath::Sign(Q.Y)*1870.f/SY;++ChangedCount;}
        }
        FTriKey K;K.Material=Slot;
        for(int32 J=0;J<3;++J)K.P[J]=FIntVector(FMath::RoundToInt(V[J].X*20.f),FMath::RoundToInt(V[J].Y*20.f),FMath::RoundToInt(V[J].Z*20.f));
        if(LessPoint(K.P[1],K.P[0]))Swap(K.P[1],K.P[0]);
        if(LessPoint(K.P[2],K.P[1]))Swap(K.P[2],K.P[1]);
        if(LessPoint(K.P[1],K.P[0]))Swap(K.P[1],K.P[0]);
        Out.Add(K);
    }
    Out.Sort([](const FTriKey& A,const FTriKey& B){return LessTri(A,B);});
    Report=FString::Printf(TEXT("LOD0 render tris %d, Ashlar slot %d, trim targets %d, terminal corner references %d;"),Out.Num(),Ashlar,TargetCount,ChangedCount);
    for(int32 I=0;I<7;++I)Report+=FString::Printf(TEXT(" %s=%d/box=%d"),*Materials[I].MaterialSlotName.ToString(),Counts[I],BoxCounts[I]);
    return true;
}
bool ExactGateTrim(UStaticMesh* A,UStaticMesh* B,FString& Report)
{
    TArray<FTriKey> X,Y;int32 Targets=0,Changed=0,Dummy=0,Dummy2=0;FString SourceReport,NewReport;
    const bool bOld=GetTriKeys(A,X,true,Targets,Changed,SourceReport),bNew=GetTriKeys(B,Y,false,Dummy,Dummy2,NewReport);
    Report=TEXT("source: ")+SourceReport+TEXT("; candidate: ")+NewReport;
    UE_LOG(LogTemp,Display,TEXT("HOE FORTRESS GATE EXACT RENDER DIAGNOSTIC %s"),*Report);
    if(!bOld||!bNew||X.Num()!=47724||Y.Num()!=X.Num()||Targets!=96||Changed<=0)return false;
    int32 Different=0;
    for(int32 I=0;I<X.Num();++I)
    {
        if(!LessTri(X[I],Y[I])&&!LessTri(Y[I],X[I]))continue;
        if(Different<3)UE_LOG(LogTemp,Warning,TEXT("HOE FORTRESS GATE first mismatch %d slot %d/%d point %s/%s %s/%s %s/%s"),I,X[I].Material,Y[I].Material,*X[I].P[0].ToString(),*Y[I].P[0].ToString(),*X[I].P[1].ToString(),*Y[I].P[1].ToString(),*X[I].P[2].ToString(),*Y[I].P[2].ToString());
        ++Different;
    }
    Report+=FString::Printf(TEXT("; sorted material+position signature differences %d"),Different);
    UE_LOG(LogTemp,Display,TEXT("HOE FORTRESS GATE EXACT RENDER SIGNATURE %s"),*Report);
    return Different==0;
}
bool ExactMaterialRoles(UStaticMesh* Old,UStaticMesh* New)
{
    const auto& O=Old->GetStaticMaterials();const auto& N=New->GetStaticMaterials();if(O.Num()!=7||N.Num()!=7)return false;
    for(int32 I=0;I<O.Num();++I)if(O[I].MaterialSlotName!=N[I].MaterialSlotName||O[I].MaterialInterface!=N[I].MaterialInterface)return false;
    return true;
}
int32 FindKey(UObject* Value, UStaticMesh* const* Meshes)
{
    if (!Value) return INDEX_NONE;
    for (int32 I=0; I<KeyCount; ++I)
        if (Value == Meshes[I]) return I;
    return INDEX_NONE;
}

// The existing BP uses literal object defaults for AddSplineMesh and static mesh
// component templates for the rigid mode. Fail closed if an object path occurs in
// an unsupported string default rather than altering arbitrary graph text.
FRefs Collect(UBlueprint* BP, UStaticMesh* const* Old, UStaticMesh* const* New)
{
    FRefs R;
    auto Record = [&](UObject* Value, UEdGraphPin* Pin, UStaticMeshComponent* C)
    {
        int32 I = FindKey(Value,Old);
        bool bDetail = false;
        if (I == INDEX_NONE) { I = FindKey(Value,New); bDetail = true; }
        if (I == INDEX_NONE) return;
        ++(bDetail ? R.Detailed[I] : R.Prototype[I]);
        R.Edits.Add({I,bDetail,Pin,C});
        UObject* Owner = Pin ? static_cast<UObject*>(Pin->GetOwningNode()) : static_cast<UObject*>(C);
        if (!Owner || Owner->GetOutermost()!=BP->GetOutermost()) R.bForeignOuter=true;
    };
    TArray<UEdGraph*> Graphs;
    BP->GetAllGraphs(Graphs);
    for (UEdGraph* Graph : Graphs)
    {
        if (!Graph) continue;
        for (UEdGraphNode* Node : Graph->Nodes)
        {
            if (!Node) continue;
            for (UEdGraphPin* Pin : Node->Pins)
            {
                if (!Pin) continue;
                Record(Pin->DefaultObject.Get(),Pin,nullptr);
                for (int32 I=0; I<KeyCount; ++I)
                {
                    if (Pin->DefaultObject==Old[I] || Pin->DefaultObject==New[I]) continue;
                    if (Pin->DefaultValue.Contains(Old[I]->GetPathName()) ||
                        Pin->AutogeneratedDefaultValue.Contains(Old[I]->GetPathName()) ||
                        Pin->DefaultValue.Contains(New[I]->GetPathName()) ||
                        Pin->AutogeneratedDefaultValue.Contains(New[I]->GetPathName()))
                        R.bUnsupportedDefault=true;
                }
            }
        }
    }
    TSet<UStaticMeshComponent*> Seen;
    auto VisitTemplate = [&](UActorComponent* Value)
    {
        if (auto* C=Cast<UStaticMeshComponent>(Value); C && !Seen.Contains(C))
        {
            Seen.Add(C); Record(C->GetStaticMesh().Get(),nullptr,C);
        }
    };
    for (UActorComponent* C : BP->ComponentTemplates) VisitTemplate(C);
    if (BP->SimpleConstructionScript)
        for (USCS_Node* Node : BP->SimpleConstructionScript->GetAllNodes())
            if (Node) VisitTemplate(Node->ComponentTemplate);
    for (const FBPVariableDescription& Variable : BP->NewVariables)
        for (int32 I=0; I<KeyCount; ++I)
            if (Variable.DefaultValue.Contains(Old[I]->GetPathName()) ||
                Variable.DefaultValue.Contains(New[I]->GetPathName()))
                R.bUnsupportedDefault=true;
    return R;
}

bool SameReferenceCounts(const FRefs& Source, const FRefs& Variant, bool bDetailed)
{
    if (Source.bForeignOuter || Source.bUnsupportedDefault ||
        Variant.bForeignOuter || Variant.bUnsupportedDefault) return false;
    for (int32 I=0; I<KeyCount; ++I)
        if (Source.Prototype[I]<=0 || Source.Detailed[I]!=0 ||
            (bDetailed ? Variant.Detailed[I] : Variant.Prototype[I])!=Source.Prototype[I] ||
            (bDetailed ? Variant.Prototype[I] : Variant.Detailed[I])!=0) return false;
    return true;
}

bool SetRefs(const FRefs& Refs, UStaticMesh* const* From, UStaticMesh* const* To, bool bFromDetailed)
{
    for (const FRef& Ref : Refs.Edits)
    {
        if (Ref.bDetailed!=bFromDetailed) continue;
        UStaticMesh* Old=From[Ref.Index]; UStaticMesh* New=To[Ref.Index];
        if (Ref.Pin)
        {
            UEdGraphNode* Node=Ref.Pin->GetOwningNode();
            if (!Node || Ref.Pin->DefaultObject!=Old) return false;
            Node->Modify();
            Ref.Pin->Modify();
            Ref.Pin->DefaultObject=New;
            // Literal path duplicates only; do not change unrelated input defaults.
            Ref.Pin->DefaultValue.ReplaceInline(*Old->GetPathName(),*New->GetPathName(),ESearchCase::CaseSensitive);
            Ref.Pin->AutogeneratedDefaultValue.ReplaceInline(*Old->GetPathName(),*New->GetPathName(),ESearchCase::CaseSensitive);
        }
        else if (Ref.Template)
        {
            if (Ref.Template->GetStaticMesh()!=Old) return false;
            Ref.Template->Modify();
            Ref.Template->SetStaticMesh(New);
            if (Ref.Template->GetStaticMesh()!=New) return false;
        }
        else return false;
    }
    return true;
}

FString Counts(const FRefs& R)
{return FString::Printf(TEXT("gate %d/%d (untrimmed/trim candidate)"),R.Prototype[0],R.Detailed[0]);}
}
bool UHOEForgeboxFortressGateSeamAuthoring::ConfigureGateSeamVariant(UBlueprint* Variant,
    
    UStaticMesh* Gate,bool bRestoreOriginal,FString& Report)
{
    Report.Reset();
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if (!W || !IsValid(Variant) || Variant->GetPathName()!=VariantPath)
    {
        Report=TEXT("Use only the independent StairStoneSeamCandidate duplicate, outside PIE.");
        return false;
    }
    UBlueprint* Source=LoadObject<UBlueprint>(nullptr,SourcePath);
    if (!IsValid(Source) || Source==Variant || Source->ParentClass!=Variant->ParentClass ||
        !Source->IsUpToDate() || !Variant->IsUpToDate())
    {
        Report=TEXT("Source or duplicated fortress blueprint is missing, incompatible or not compiled.");return false;
    }
    UStaticMesh* Old[KeyCount]={}; UStaticMesh* New[KeyCount]={Gate};
    TSet<UStaticMesh*> Distinct;
    for (int32 I=0; I<KeyCount; ++I)
    {
        Old[I]=PrototypeMesh(I);
        if (!IsValid(Old[I]) || !IsValid(New[I]) || Old[I]==New[I] ||
            New[I]->GetPathName()!=(FString(KitRoot)+CandidateKeys[I]+TEXT(".")+CandidateKeys[I]) || Distinct.Contains(New[I]))
        {
            Report=FString::Printf(TEXT("Missing, non-kit or duplicate tower/gate mesh for %s."),Keys[I]);return false;
        }
        Distinct.Add(New[I]);
        const FBox A=Old[I]->GetBoundingBox(), B=New[I]->GetBoundingBox();
        if (!A.IsValid || !B.IsValid || !A.Min.Equals(B.Min,.25) || !A.Max.Equals(B.Max,.25))
        {
            Report=FString::Printf(TEXT("Local bounds/pivot mismatch for %s: source %s .. %s, detail %s .. %s (tolerance 0.25cm)."),
                Keys[I],*A.Min.ToString(),*A.Max.ToString(),*B.Min.ToString(),*B.Max.ToString());
            return false;
        }
        FString TrimReport; if (!ExactGateTrim(Old[I],New[I],TrimReport) || !ExactMaterialRoles(Old[I],New[I]))
        { Report=FString::Printf(TEXT("LOD0 exact 3cm-only trim or material-role contract differs for %s; no edits. %s"),Keys[I],*TrimReport);UE_LOG(LogTemp,Warning,TEXT("HOE FORTRESS GATE REFUSED %s"),*Report);return false; }
        if (!New[I]->GetBodySetup() || New[I]->GetStaticMaterials().IsEmpty())
        {
            Report=FString::Printf(TEXT("Collision setup or material slots missing for %s."),Keys[I]);return false;
        }
        // Gate and tower access geometry is critical. Require the exact role-matched
        // previous collision mesh, not a convex surrogate or unrelated art mesh.
        UStaticMesh* Proxy=Old[I]->ComplexCollisionMesh?Old[I]->ComplexCollisionMesh.Get():Old[I];
        if (!Old[I]->GetBodySetup() || Old[I]->GetBodySetup()->CollisionTraceFlag != CTF_UseComplexAsSimple || New[I]->ComplexCollisionMesh != Proxy ||
            New[I]->GetBodySetup()->CollisionTraceFlag != CTF_UseComplexAsSimple)
        {
            Report=FString::Printf(TEXT("Exact original effective collision proxy required for %s."),Keys[I]);return false;
        }
        for (const FStaticMaterial& Slot:New[I]->GetStaticMaterials())
            if (!Slot.MaterialInterface)
            { Report=FString::Printf(TEXT("Unassigned material slot for %s."),Keys[I]);return false; }
    }
    const FRefs SourceRefs=Collect(Source,Old,New), Before=Collect(Variant,Old,New);
    const bool bTargetDetailed=!bRestoreOriginal;
    if (SameReferenceCounts(SourceRefs,Before,bTargetDetailed))
    { Report=TEXT("Already in requested state: ")+Counts(Before);return true; }
    if (!SameReferenceCounts(SourceRefs,Before,!bTargetDetailed))
    {
        Report=TEXT("Reference contract differs from source; no edits. Source: ")+Counts(SourceRefs)+TEXT("; variant: ")+Counts(Before);
        return false;
    }
    for (const FRef& R:Before.Edits)
        if (R.Template && R.Template->GetNumOverrideMaterials()>0)
        { Report=TEXT("Template material overrides require separate review; no edits.");return false; }
    for (const FRef& R:Before.Edits)
        if (R.Pin && (R.Pin->Direction!=EGPD_Input || !R.Pin->LinkedTo.IsEmpty()))
        { Report=TEXT("Non-literal graph mesh input requires review; no edits.");return false; }

    UPackage* Package=Variant->GetOutermost();
    const bool bWasDirty=Package->IsDirty();
    FScopedTransaction Tx(LOCTEXT("FortressGateSeamVariantSwap","HOE: Independent fortress GateSeam variant"));
    Variant->Modify();
    const bool bSet=SetRefs(Before,bTargetDetailed?Old:New,bTargetDetailed?New:Old,!bTargetDetailed);
    FBlueprintEditorUtils::MarkBlueprintAsModified(Variant);
    FKismetEditorUtilities::CompileBlueprint(Variant);
    const FRefs After=Collect(Variant,Old,New);
    // Source is not changed; verify its authoring references have the same counts
    // and test the compiled variant separately in a fresh map.
    if (!bSet || !Variant->IsUpToDate() || !SameReferenceCounts(SourceRefs,After,bTargetDetailed) ||
        !SameReferenceCounts(SourceRefs,Collect(Source,Old,New),false))
    {
        const FRefs Current=Collect(Variant,Old,New);
        const bool bRollback=SetRefs(Current,bTargetDetailed?New:Old,bTargetDetailed?Old:New,bTargetDetailed);
        FBlueprintEditorUtils::MarkBlueprintAsModified(Variant);
        FKismetEditorUtilities::CompileBlueprint(Variant);
        const FRefs Restored=Collect(Variant,Old,New);
        const bool bSafe=bRollback&&Variant->IsUpToDate()&&SameReferenceCounts(SourceRefs,Restored,!bTargetDetailed);
        Tx.Cancel();
        if (bSafe) Package->SetDirtyFlag(bWasDirty);
        Report=(bSafe?TEXT("Variant validation failed; original variant state restored. "):
                       TEXT("Variant validation failed and rollback could not be proven; DO NOT SAVE variant. "))+Counts(Restored);
        return false;
    }
    Variant->MarkPackageDirty();
    Report=TEXT("Candidate compiled; source and all non-target references untouched. ")+Counts(After);
    return true;
}

bool UHOEForgeboxFortressGateSeamAuthoring::InspectGateSeamVariant(UBlueprint* Variant,
    
    UStaticMesh* Gate,bool bExpectCandidate,FString& Report)
{
    Report.Reset();
    UBlueprint* Source=LoadObject<UBlueprint>(nullptr,SourcePath);
    if (!IsValid(Source) || !IsValid(Variant) || Source==Variant || Variant->GetPathName()!=VariantPath)
    {Report=TEXT("Invalid fortress variant.");return false;}
    UStaticMesh* Old[KeyCount]={}; UStaticMesh* New[KeyCount]={Gate};
    TSet<UStaticMesh*> Seen;
    for(int32 I=0;I<KeyCount;++I)
    {
        Old[I]=PrototypeMesh(I);
        if(!IsValid(Old[I])||!IsValid(New[I])||New[I]->GetPathName()!=(FString(KitRoot)+CandidateKeys[I]+TEXT(".")+CandidateKeys[I])||
            Old[I]==New[I]||Seen.Contains(New[I]))
        {Report=TEXT("Invalid source/detail mesh set.");return false;}
        Seen.Add(New[I]);
    }
    const FRefs Orig=Collect(Source,Old,New), Copy=Collect(Variant,Old,New);
    Report=TEXT("Source: ")+Counts(Orig)+TEXT("; variant: ")+Counts(Copy);
    return SameReferenceCounts(Orig,Copy,bExpectCandidate);
}

bool UHOEForgeboxFortressGateSeamAuthoring::InspectConstructionGraph(UBlueprint* Variant,FString& Report)
{
    Report.Reset();if(!IsValid(Variant)||Variant->GetPathName()!=VariantPath)return false;
    TArray<UEdGraph*> Graphs;Variant->GetAllGraphs(Graphs);
    for(UEdGraph* Graph:Graphs)
    {
        if(!Graph||Graph->GetName()!=TEXT("UserConstructionScript"))continue;
        Report+=TEXT("Graph ")+Graph->GetName()+TEXT("\n");
        for(UEdGraphNode* Node:Graph->Nodes)
        {
            if(!Node)continue;
            Report+=Node->GetName()+TEXT(" [")+Node->GetClass()->GetName()+TEXT("] ")+Node->GetNodeTitle(ENodeTitleType::ListView).ToString()+TEXT("\n");
            for(UEdGraphPin* Pin:Node->Pins)
            {
                if(!Pin||Pin->Direction!=EGPD_Output||Pin->PinType.PinCategory.ToString()!=TEXT("exec"))continue;
                Report+=TEXT("  ")+Pin->PinName.ToString()+TEXT(" -> ");
                for(UEdGraphPin* Link:Pin->LinkedTo)if(Link&&Link->GetOwningNode())Report+=Link->GetOwningNode()->GetName()+TEXT(":")+Link->PinName.ToString()+TEXT(" ");
                Report+=TEXT("\n");
            }
        }
        return true;
    }
    return false;
}
bool UHOEForgeboxFortressGateSeamAuthoring::ApplyRoofPruneTransaction(AActor* Wall,bool bApply,FString& Report)
{
    Report.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||W->GetOutermost()->GetName()!=TEXT("/Game/HOE/Maps/Forgebox_FortressVariationSeamQA")||!IsValid(Wall)||Wall->GetWorld()!=W||Wall->GetClass()->GetPathName()!=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate.BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate_C"))
    {Report=TEXT("Manual proof only on exact seam candidate map/class outside PIE.");return false;}
    if(!bApply)return UHOEForgeboxFortressRoofPrune::PruneVerifiedRoofTreads(Wall,false,Report);
    UInstancedStaticMeshComponent* Treads=nullptr;TInlineComponentArray<UInstancedStaticMeshComponent*> Components(Wall);
    for(auto* C:Components)if(C&&C->GetName()==TEXT("ModularTreads")){if(Treads)return false;Treads=C;}
    if(!Treads)return false;const int32 Before=Treads->GetInstanceCount();const bool bDirty=Wall->GetOutermost()->IsDirty();
    FScopedTransaction Tx(LOCTEXT("RoofDuplicatePrune","HOE: Candidate roof duplicate tread prune"));Wall->Modify();Treads->Modify();
    const bool bOk=UHOEForgeboxFortressRoofPrune::PruneVerifiedRoofTreads(Wall,true,Report);
    if(!bOk||Treads->GetInstanceCount()==Before){Tx.Cancel();if(bOk)Wall->GetOutermost()->SetDirtyFlag(bDirty);return bOk;}
    Wall->MarkPackageDirty();return true;
}
#undef LOCTEXT_NAMESPACE





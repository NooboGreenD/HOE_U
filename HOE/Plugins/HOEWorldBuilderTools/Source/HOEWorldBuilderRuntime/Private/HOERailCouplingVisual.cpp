#include "HOERailVehiclePrototype.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Math/RotationMatrix.h"

namespace
{
constexpr TCHAR LinkBase[]=TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Meshes/StandardCouplingLink/");
}
void AHOERailVehiclePrototype::UpdateCouplingVisuals()
{
    if(!GetWorld()||GetNetMode()==NM_DedicatedServer)return;
    if(!bCouplingArtLoaded)
    {
        bCouplingArtLoaded=true;
        if(bStandardGaugeVehicle)
        {
            const FString Eye=FString(LinkBase)+TEXT("SM_StdCoupling_LinkEye.SM_StdCoupling_LinkEye");
            const FString Stem=FString(LinkBase)+TEXT("SM_StdCoupling_LinkStem.SM_StdCoupling_LinkStem");
            StandardLinkEye=LoadObject<UStaticMesh>(nullptr,*Eye);StandardLinkStem=LoadObject<UStaticMesh>(nullptr,*Stem);
        }
        else NarrowLinkMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/WagonPreview/SM_Forgebox_R479_CouplingLink.SM_Forgebox_R479_CouplingLink"));
    }
    if(bStandardGaugeVehicle&&StandardLinkEye&&StandardLinkStem)
    {
        while(CouplingVisualParts.Num()<3*ConsistWagons.Num())
        {
            auto* C=NewObject<UStaticMeshComponent>(this,NAME_None,RF_Transient);C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Movable);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetStaticMesh(CouplingVisualParts.Num()%3==2?StandardLinkStem.Get():StandardLinkEye.Get());C->RegisterComponent();CouplingVisualParts.Add(C);
        }
        for(int32 I=0;I<CouplingVisualParts.Num()/3;++I)
        {
            auto* W=ConsistWagons.IsValidIndex(I)?ConsistWagons[I].Get():nullptr;
            const bool bValid=Motion.bReady&&IsValid(W)&&W->State.bReady&&W->Visual;FVector A=FVector::ZeroVector,B=FVector::ZeroVector,D=FVector::ZeroVector;double Gap=0;
            if(bValid){A=TailCouplerWorld(W);B=W->Visual->GetComponentTransform().TransformPosition(W->FrontLinkPivot);D=B-A;Gap=D.Size();}
            const bool bShow=bValid&&FMath::IsFinite(Gap)&&Gap>=25.&&Gap<=75.;
            for(int32 J=0;J<3;++J)if(CouplingVisualParts[3*I+J])CouplingVisualParts[3*I+J]->SetVisibility(bShow);
            if(!bShow)continue;
            const FQuat Q=FRotationMatrix::MakeFromXZ(D.GetSafeNormal(),FVector::UpVector).ToQuat();
            CouplingVisualParts[3*I]->SetWorldLocationAndRotation(A,Q);CouplingVisualParts[3*I+1]->SetWorldLocationAndRotation(B,FRotationMatrix::MakeFromXZ(-D.GetSafeNormal(),FVector::UpVector).ToQuat());
            auto* Stem=CouplingVisualParts[3*I+2].Get();Stem->SetWorldLocationAndRotation((A+B)*.5,Q);Stem->SetWorldScale3D(FVector((Gap-24.)/26.,1,1));
        }
    }
    else if(!bStandardGaugeVehicle&&NarrowLinkMesh)
    {
        while(NarrowCouplingRings.Num()<ConsistWagons.Num())
        {
            auto* C=NewObject<UStaticMeshComponent>(this,NAME_None,RF_Transient);C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Movable);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetStaticMesh(NarrowLinkMesh);C->RegisterComponent();NarrowCouplingRings.Add(C);
        }
        for(int32 I=0;I<NarrowCouplingRings.Num();++I)
        {
            auto* C=NarrowCouplingRings[I].Get();auto* W=ConsistWagons.IsValidIndex(I)?ConsistWagons[I].Get():nullptr;
            const auto* Previous=I>0&&ConsistWagons.IsValidIndex(I-1)?ConsistWagons[I-1].Get():nullptr;
            const bool bValid=Motion.bReady&&IsValid(W)&&W->State.bReady&&W->Visual&&(I==0?IsValid(Visual):IsValid(Previous)&&Previous->Visual&&Previous->State.bReady);
            FVector A=FVector::ZeroVector,B=FVector::ZeroVector,D=FVector::ZeroVector;double Gap=0.;
            if(bValid)
            {
                // Actual existing hanging U bottom bars (offset outward 6.1cm and down 26.1cm).
                A=Previous?Previous->Visual->GetComponentTransform().TransformPosition(Previous->RearLinkPivot+FVector(6.1,0,-26.1)):
                    Visual->GetComponentTransform().TransformPosition(FVector(RearCouplerOffsetCm+6.1,0,58.4));
                B=W->Visual->GetComponentTransform().TransformPosition(W->FrontLinkPivot+FVector(-6.1,0,-26.1));D=B-A;Gap=D.Size();
            }
            const bool bShow=bValid&&FMath::IsFinite(Gap)&&Gap>=12.5&&Gap<=33.;C->SetVisibility(bShow);if(!bShow)continue;
            const FQuat Q=FRotationMatrix::MakeFromXZ(D.GetSafeNormal(),FVector::UpVector).ToQuat();
            C->SetWorldLocationAndRotation((A+B)*.5+Q.RotateVector(FVector(0,0,26.1)),Q);C->SetWorldScale3D(FVector(Gap/17.8,1,1));
        }
    }
}
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"
#include "Engine/World.h"
#include "LandscapeProxy.h"

bool FHOESplineTerrainMath::CountIntervals(double L,float Step,int32& Count)
{
    Count=0;
    if(!FMath::IsFinite(L)||!FMath::IsFinite(Step)||L<=.1||Step<25.f||Step>5000.f)return false;
    const double N=FHOESplineLayer::CountIntervals(L,Step);
    if(!FMath::IsFinite(N)||N>2000.)return false;
    Count=int32(N);return Count>0;
}
bool FHOESplineTerrainMath::Grade(const FVector& A,const FVector& B,float& Percent)
{
    Percent=0.f;const FVector D=B-A;const double H=FVector2D(D.X,D.Y).Size();
    if(D.ContainsNaN()||H<.01)return false;
    const double G=100.*D.Z/H;if(!FMath::IsFinite(G)||FMath::Abs(G)>1.e8)return false;
    Percent=float(G);return true;
}
void FHOESplineTerrainMath::Summarize(FHOESplineTerrainSurvey& S,float GradeLimit,float CutFillLimit)
{
    S.Issues.Reset();S.LandscapeHits=S.MissingSamples=S.UndefinedGradeIntervals=0;
    S.MaxCutCm=S.MaxFillCm=S.MaxAbsGradePercent=0.f;
    for(int32 I=0;I<S.Stations.Num();++I)
    {
        auto& A=S.Stations[I];A.IssueMask=0;
        if(!A.bHasLandscape){++S.MissingSamples;A.IssueMask|=8;}
        else
        {
            ++S.LandscapeHits;S.MaxCutCm=FMath::Max(S.MaxCutCm,-A.ClearanceCm);S.MaxFillCm=FMath::Max(S.MaxFillCm,A.ClearanceCm);
            if(A.ClearanceCm<-CutFillLimit)A.IssueMask|=1;
            if(A.ClearanceCm>CutFillLimit)A.IssueMask|=2;
        }
        A.GradePercent=0.f;A.bGradeDefined=false;
        if(I>0)
        {
            A.bGradeDefined=Grade(S.Stations[I-1].RoutePosition,A.RoutePosition,A.GradePercent);
            if(!A.bGradeDefined){++S.UndefinedGradeIntervals;A.IssueMask|=4;}
            else{S.MaxAbsGradePercent=FMath::Max(S.MaxAbsGradePercent,FMath::Abs(A.GradePercent));if(FMath::Abs(A.GradePercent)>GradeLimit)A.IssueMask|=4;}
        }
        if(A.IssueMask)
        {
            // Grade flag applies to preceding interval; terrain flags sampled at station.
            const float Start=I>0?S.Stations[I-1].DistanceCm:A.DistanceCm;
            const float End=A.DistanceCm;
            if(!S.Issues.IsEmpty()&&S.Issues.Last().IssueMask==A.IssueMask&&FMath::IsNearlyEqual(S.Issues.Last().EndCm,Start,.05f))
                S.Issues.Last().EndCm=End;
            else{auto& Issue=S.Issues.AddDefaulted_GetRef();Issue.StartCm=Start;Issue.EndCm=End;Issue.IssueMask=A.IssueMask;}
        }
    }
}
FHOESplineTerrainSurvey AHOEWorldSplineActor::SurveyTerrain(float Step,float Reach,float GradeLimit,float CutFillLimit,float Offset)const
{
    FHOESplineTerrainSurvey S;
    if(!GetWorld()||!IsValid(PathSpline)||!FMath::IsFinite(Reach)||Reach<10.f||Reach>100000.f||
       !FMath::IsFinite(GradeLimit)||GradeLimit<=0.f||GradeLimit>100.f||
       !FMath::IsFinite(CutFillLimit)||CutFillLimit<0.f||CutFillLimit>100000.f||
       !FMath::IsFinite(Offset)||FMath::Abs(Offset)>100000.f)
    {S.Status=TEXT("Invalid survey parameters.");return S;}
    int32 N=0;S.LengthCm=PathSpline->GetSplineLength();
    if(!FHOESplineTerrainMath::CountIntervals(S.LengthCm,Step,N))
    {S.Status=TEXT("Invalid route/sample spacing or >2000 intervals: increase spacing or survey separate sections.");return S;}
    S.ActualStepCm=S.LengthCm/N;S.Stations.Reserve(N+1);
    FCollisionQueryParams Base(SCENE_QUERY_STAT(HOESplineReadOnlySurvey),false,this);
    for(int32 I=0;I<=N;++I)
    {
        auto& A=S.Stations.AddDefaulted_GetRef();A.DistanceCm=I==N?S.LengthCm:S.ActualStepCm*I;
        A.RoutePosition=PathSpline->GetLocationAtDistanceAlongSpline(A.DistanceCm,ESplineCoordinateSpace::World)+FVector(0,0,Offset);
        const FVector From=A.RoutePosition+FVector(0,0,Reach),To=A.RoutePosition-FVector(0,0,Reach);
        FCollisionQueryParams Params=Base;FHitResult Hit;
        for(int32 Try=0;Try<32;++Try)
        {
            if(!GetWorld()->LineTraceSingleByChannel(Hit,From,To,ECC_Visibility,Params)||!Hit.bBlockingHit)break;
            AActor* Actor=Hit.GetActor();if(!IsValid(Actor))break;
            if(Actor->IsA<ALandscapeProxy>())
            {
                A.bHasLandscape=true;A.LandscapeZ=float(Hit.ImpactPoint.Z);A.ClearanceCm=float(A.RoutePosition.Z-Hit.ImpactPoint.Z);break;
            }
            Params.AddIgnoredActor(Actor);
        }
    }
    FHOESplineTerrainMath::Summarize(S,GradeLimit,CutFillLimit);S.bValid=true;
    S.Status=FString::Printf(TEXT("Survey %.1fm, step %.1fm: Landscape %d / %d, missing %d; grade max %.2f%% (undefined %d); cut %.1fcm, fill %.1fcm; %d flagged intervals. Centerline only, no landscape edits."),
        S.LengthCm*.01f,S.ActualStepCm*.01f,S.LandscapeHits,S.Stations.Num(),S.MissingSamples,S.MaxAbsGradePercent,S.UndefinedGradeIntervals,S.MaxCutCm,S.MaxFillCm,S.Issues.Num());
    return S;
}
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"

bool AHOEWorldSplineActor::ValidateNarrowGauge(FString& Error,float& WorstRadiusCm,float& WorstGradePercent)const
{
    Error.Reset();WorstRadiusCm=0.f;WorstGradePercent=0.f;
    if(Family!=EHOEWorldSplineFamily::NarrowGauge)return true;
    if(!PathSpline){Error=TEXT("Missing rail path.");return false;}
    return ValidateRailSpline(*PathSpline,MinimumRailBendRadiusCm,MaximumRailGradePercent,MaximumRailJoinAngleDegrees,Error,WorstRadiusCm,WorstGradePercent);
}
bool AHOEWorldSplineActor::ValidateRailGeometry(FString& Error,float& WorstRadiusCm,float& WorstGradePercent)const
{
    if(Family!=EHOEWorldSplineFamily::StandardRail)return ValidateNarrowGauge(Error,WorstRadiusCm,WorstGradePercent);
    Error.Reset();WorstRadiusCm=0.f;WorstGradePercent=0.f;
    if(!PathSpline||!GetActorScale3D().Equals(FVector::OneVector,.001)||!PathSpline->GetComponentTransform().GetScale3D().Equals(FVector::OneVector,.001)||!FMath::IsFinite(StandardGaugeCm)||StandardGaugeCm<100.f||StandardGaugeCm>200.f||
       !FMath::IsFinite(StandardRailHeadWidthCm)||StandardRailHeadWidthCm<4.f||StandardRailHeadWidthCm>12.f||
       !FMath::IsFinite(StandardAxleLoadTonnes)||StandardAxleLoadTonnes<10.f||StandardAxleLoadTonnes>35.f||
       !FMath::IsFinite(RailHeadOffsetCm)||RailHeadOffsetCm<18.f||RailHeadOffsetCm>100.f)
    {Error=TEXT("Invalid standard rail profile: gauge, head width, elevation or axle-load class.");return false;}
    return ValidateRailSpline(*PathSpline,MinimumRailBendRadiusCm,MaximumRailGradePercent,MaximumRailJoinAngleDegrees,Error,WorstRadiusCm,WorstGradePercent);
}
bool AHOEWorldSplineActor::ValidateRailSpline(const USplineComponent& S,float RadiusLimit,float GradeLimit,float JoinLimit,FString& Error,float& Radius,float& Grade)
{
    Error.Reset();Radius=0.f;Grade=0.f;
    const float Length=S.GetSplineLength();const int32 Num=S.GetNumberOfSplinePoints();
    if(Num<2||!FMath::IsFinite(Length)||Length<1.f||!FMath::IsFinite(RadiusLimit)||RadiusLimit<300.f||
      !FMath::IsFinite(GradeLimit)||GradeLimit<=0.f||!FMath::IsFinite(JoinLimit)||JoinLimit<=0.f)
    {Error=TEXT("Rail geometry: invalid path or limits.");return false;}
    const int32 Count=FMath::CeilToInt(Length/25.f);
    if(Length>500000.f||Count<1||Count>20000){Error=TEXT("Rail geometry: split validation into sections (5km max).");return false;}
    for(int32 I=S.IsClosedLoop()?0:1;I<Num-(S.IsClosedLoop()?0:1);++I)
    {
        const FVector A=S.GetArriveTangentAtSplinePoint(I,ESplineCoordinateSpace::World).GetSafeNormal();
        const FVector B=S.GetLeaveTangentAtSplinePoint(I,ESplineCoordinateSpace::World).GetSafeNormal();
        if(!A.IsNearlyZero()&&!B.IsNearlyZero())
        {
            const float Deg=float(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(A,B),-1.,1.))));
            if(Deg>JoinLimit+.02f){Error=FString::Printf(TEXT("Rail control point %d: join %.2f deg exceeds %.2f; match incoming/outgoing tangents."),I,Deg,JoinLimit);return false;}
        }
    }
    FVector LastP=FVector::ZeroVector,LastT=FVector::ZeroVector;
    Radius=TNumericLimits<float>::Max();
    for(int32 I=0;I<=Count;++I)
    {
        const float Dist=Length*float(I)/Count;
        const FVector P=S.GetLocationAtDistanceAlongSpline(Dist,ESplineCoordinateSpace::World);
        const FVector T=S.GetTangentAtDistanceAlongSpline(Dist,ESplineCoordinateSpace::World).GetSafeNormal2D();
        const int32 Point=FMath::FloorToInt(S.GetInputKeyValueAtDistanceAlongSpline(Dist));
        if(P.ContainsNaN()||T.ContainsNaN()||T.IsNearlyZero())
        {Error=FString::Printf(TEXT("Rail near point %d / %.1fm: degenerate tangent."),Point,Dist*.01f);return false;}
        if(I>0)
        {
            const double Chord=FVector::Dist2D(P,LastP);
            if(Chord<.01){Error=FString::Printf(TEXT("Rail near point %d / %.1fm: duplicate or vertical sample."),Point,Dist*.01f);return false;}
            const float G=float(100.*FMath::Abs(P.Z-LastP.Z)/Chord);Grade=FMath::Max(Grade,G);
            if(G>GradeLimit+.02f){Error=FString::Printf(TEXT("Rail near point %d / %.1fm: grade %.2f%% exceeds %.2f%%."),Point,Dist*.01f,G,GradeLimit);return false;}
            const double Dot=FMath::Clamp(FVector::DotProduct(T,LastT),-1.,1.);
            if(Dot<.999999995)
            {
                const double R=Chord/FMath::Sqrt(2.*(1.-Dot));Radius=FMath::Min(Radius,float(R));
                if(R<RadiusLimit-1.)
                {Error=FString::Printf(TEXT("Rail near point %d / %.1fm: radius %.2fm below %.2fm."),Point,Dist*.01f,R*.01,RadiusLimit*.01f);return false;}
            }
        }
        LastP=P;LastT=T;
    }
    if(Radius==TNumericLimits<float>::Max())Radius=0.f; // straight; infinite radius
    return true;
}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOENarrowRailGeometryTest,"HOE.Forgebox.RailGeometry.Limits",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOENarrowRailGeometryTest::RunTest(const FString& Parameters)
{
    auto* S=NewObject<USplineComponent>();
    FString E;float R,G;
    auto Linear=[&](const TArray<FVector>& P)
    {
        S->SetSplinePoints(P,ESplineCoordinateSpace::Local,false);
        for(int32 I=0;I<P.Num();++I)S->SetSplinePointType(I,ESplinePointType::Linear,false);
        S->UpdateSpline();
    };
    Linear({FVector(0,0,0),FVector(4000,0,0)});
    TestTrue(TEXT("Straight route valid"),AHOEWorldSplineActor::ValidateRailSpline(*S,1600.f,4.f,2.f,E,R,G));
    Linear({FVector(0,0,0),FVector(1000,0,0),FVector(1000,1000,0)});
    TestFalse(TEXT("Reject unsmoothed right angle"),AHOEWorldSplineActor::ValidateRailSpline(*S,1600.f,4.f,2.f,E,R,G));
    Linear({FVector(0,0,0),FVector(1000,0,100)});
    TestFalse(TEXT("Reject 10% grade"),AHOEWorldSplineActor::ValidateRailSpline(*S,1600.f,4.f,2.f,E,R,G));
    return true;
}
#endif

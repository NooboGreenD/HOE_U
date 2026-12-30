#include "HOEDistrictBlockActor.h"
#include "Components/SplineComponent.h"
namespace
{
FVector2D Axis(double Yaw){const double R=FMath::DegreesToRadians(Yaw);return FVector2D(FMath::Cos(R),FMath::Sin(R));}
FVector2D Normal(const FVector2D& X){return FVector2D(-X.Y,X.X);}
FHOEDistrictFootprint MakeDistrictFootprint(FVector2D P,FVector2D Half,double Yaw){FHOEDistrictFootprint R;R.Center=P;R.HalfSize=Half;R.YawDegrees=Yaw;return R;}
bool ValidMakeDistrictFootprint(const FHOEDistrictFootprint& R){return !R.Center.ContainsNaN()&&!R.HalfSize.ContainsNaN()&&R.HalfSize.X>0.&&R.HalfSize.Y>0.&&FMath::IsFinite(R.YawDegrees);}
}
AHOEDistrictBlockActor::AHOEDistrictBlockActor()
{
    PrimaryActorTick.bCanEverTick=false;Frontage=CreateDefaultSubobject<USplineComponent>(TEXT("Frontage"));SetRootComponent(Frontage);
    Frontage->ClearSplinePoints(false);Frontage->AddSplinePoint(FVector::ZeroVector,ESplineCoordinateSpace::Local,false);Frontage->AddSplinePoint(FVector(10000,0,0),ESplineCoordinateSpace::Local,false);
    Frontage->SetSplinePointType(0,ESplinePointType::Linear,false);Frontage->SetSplinePointType(1,ESplinePointType::Linear,false);Frontage->UpdateSpline();
}
bool FHOEDistrictMath::Overlap(const FHOEDistrictFootprint& A,const FHOEDistrictFootprint& B,double Clearance)
{
    const FVector2D AX=Axis(A.YawDegrees),AY=Normal(AX),BX=Axis(B.YawDegrees),BY=Normal(BX),D=B.Center-A.Center;
    for(const FVector2D& T:{AX,AY,BX,BY})
    {
        double RA=FMath::Abs(FVector2D::DotProduct(T,AX))*A.HalfSize.X+FMath::Abs(FVector2D::DotProduct(T,AY))*A.HalfSize.Y;
        double RB=FMath::Abs(FVector2D::DotProduct(T,BX))*B.HalfSize.X+FMath::Abs(FVector2D::DotProduct(T,BY))*B.HalfSize.Y;
        if(FMath::Abs(FVector2D::DotProduct(D,T))>=RA+RB+Clearance-0.01)return false;
    }return true;
}
bool FHOEDistrictMath::Pack(const TArray<FVector>& Frontage,const TArray<FHOEDistrictHouse>& Catalog,const FHOEDistrictSettings& S,const TArray<FHOEDistrictFootprint>& Protected,TArray<FHOEDistrictLot>& Out,FString& Status)
{
    Out.Reset();
    for(double X:{S.StreetHalfWidthCm,S.FrontSetbackCm,S.SideClearanceCm,S.RearCourtyardCm,S.CornerBreakCm,S.PassageIntervalCm,S.PassageWidthCm,S.MaxGroundVariationCm})if(!FMath::IsFinite(X)||X<0.||X>100000.){Status=TEXT("Invalid bounded settings.");return false;}
    if(Frontage.Num()<2||Frontage.Num()>256||Catalog.IsEmpty()||Catalog.Num()>64||(!S.bLeft&&!S.bRight)||S.StreetHalfWidthCm<100.||S.FrontSetbackCm<100.||S.SideClearanceCm<30.||S.RearCourtyardCm<150.||S.CornerBreakCm<300.||S.PassageWidthCm<310.||S.PassageIntervalCm<=S.PassageWidthCm+500.){Status=TEXT("Require valid frontage, measured catalog, setbacks and accessible passages.");return false;}
    for(const auto& H:Catalog){const FVector D=H.LocalMax-H.LocalMin;if(H.LocalMin.ContainsNaN()||H.LocalMax.ContainsNaN()||D.X<200.||D.Y<200.||D.Z<200.||D.X>4000.||D.Y>4000.||D.Z>5000.||!FMath::IsFinite(H.EntryLocalX)||!FMath::IsFinite(H.EntryWidthCm)||H.EntryWidthCm<100.||H.EntryLocalX-H.EntryWidthCm*.5<H.LocalMin.X||H.EntryLocalX+H.EntryWidthCm*.5>H.LocalMax.X){Status=TEXT("Invalid measured whole-house bounds or entrance.");return false;}}
    for(const auto& P:Protected)if(!ValidMakeDistrictFootprint(P)){Status=TEXT("Invalid protected footprint.");return false;}
    TArray<FHOEDistrictFootprint> Roads,Passages;double Total=0.;
    for(int32 I=0;I+1<Frontage.Num();++I){const FVector A=Frontage[I],B=Frontage[I+1];const FVector2D D(B.X-A.X,B.Y-A.Y);const double L=D.Size();if(A.ContainsNaN()||B.ContainsNaN()||L<100.||FMath::Abs(B.Z-A.Z)>L*.12){Status=TEXT("Degenerate or excessively steep frontage segment.");return false;}Total+=L;if(Total>1000000.){Status=TEXT("Bounded district length exceeded.");return false;}Roads.Add(MakeDistrictFootprint(FVector2D(A.X,A.Y)+D*.5,FVector2D(L*.5,S.StreetHalfWidthCm),FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X))));}
    double MaxDepth=0.;for(const auto& H:Catalog)MaxDepth=FMath::Max(MaxDepth,H.LocalMax.Y-H.LocalMin.Y);
    // Reserve opposing breaks before packing, not simply gaps in a decorative row.
    for(const auto& R:Roads){const FVector2D U=Axis(R.YawDegrees);const double L=R.HalfSize.X*2.;for(double P=S.CornerBreakCm+S.PassageIntervalCm;P+S.PassageWidthCm*.5<L-S.CornerBreakCm;P+=S.PassageIntervalCm)Passages.Add(MakeDistrictFootprint(R.Center+U*(P-L*.5),FVector2D(S.PassageWidthCm*.5,S.StreetHalfWidthCm+S.FrontSetbackCm+MaxDepth+S.RearCourtyardCm),R.YawDegrees));}
    FRandomStream RNG(S.Seed);int32 Attempts=0;
    for(int32 I=0;I<Roads.Num();++I)
    {
        const auto& R=Roads[I];const double L=R.HalfSize.X*2.;const FVector2D U=Axis(R.YawDegrees),N=Normal(U),A=R.Center-U*L*.5;
        for(int32 Side:{-1,1})
        {
            if((Side==-1&&!S.bLeft)||(Side==1&&!S.bRight))continue;
            double At=S.CornerBreakCm;while(At<L-S.CornerBreakCm)
            {
                if(++Attempts>30000){Out.Reset();Status=TEXT("Bounded attempt limit exceeded.");return false;}
                bool Added=false;const int32 First=RNG.RandRange(0,Catalog.Num()-1);
                for(int32 K=0;K<Catalog.Num();++K)
                {
                    const int32 HId=(First+K)%Catalog.Num();const auto& H=Catalog[HId];const FVector D=H.LocalMax-H.LocalMin;const double Width=D.X,Depth=D.Y;
                    if(At+Width>L-S.CornerBreakCm)continue;
                    const double Station=At+Width*.5;const FVector2D Face=A+U*Station+N*(Side*(S.StreetHalfWidthCm+S.FrontSetbackCm));
                    const FVector2D Center=Face+N*(Side*Depth*.5);const bool Flip=(Side==-1)!=H.bFrontPositiveY;const double Yaw=R.YawDegrees+(Flip?180.:0.);const FVector2D X=Axis(Yaw),Y=Normal(X);const FVector Local=(H.LocalMin+H.LocalMax)*.5;
                    const FVector2D Pivot=Center-X*Local.X-Y*Local.Y;FHOEDistrictLot Lot;Lot.CatalogIndex=HId;Lot.SegmentIndex=I;Lot.Side=Side;
                    Lot.Transform=FTransform(FRotator(0.,Yaw,0.),FVector(Pivot.X,Pivot.Y,FMath::Lerp(Frontage[I].Z,Frontage[I+1].Z,Station/L)-H.LocalMin.Z));
                    Lot.House=MakeDistrictFootprint(Center,FVector2D(Width*.5,Depth*.5),R.YawDegrees);
                    Lot.Courtyard=MakeDistrictFootprint(Face+N*(Side*(Depth+S.RearCourtyardCm*.5)),FVector2D(Width*.5,S.RearCourtyardCm*.5),R.YawDegrees);
                    const FVector2D EntryFace=Face+X*(H.EntryLocalX-Local.X);Lot.Entry=MakeDistrictFootprint(EntryFace-N*(Side*S.FrontSetbackCm*.5),FVector2D(H.EntryWidthCm*.5,S.FrontSetbackCm*.5),R.YawDegrees);
                    auto Conflicts=[&](const FHOEDistrictFootprint& New){for(const auto& P:Protected)if(Overlap(New,P,S.SideClearanceCm*.5))return true;for(const auto& P:Passages)if(Overlap(New,P))return true;for(const auto& Old:Out)for(const auto& P:{Old.House,Old.Courtyard,Old.Entry})if(Overlap(New,P,S.SideClearanceCm))return true;for(int32 J=0;J<Roads.Num();++J)if(J!=I&&Overlap(New,Roads[J],S.SideClearanceCm))return true;return false;};
                    if(Conflicts(Lot.House)||Conflicts(Lot.Courtyard)||Conflicts(Lot.Entry))continue;
                    Out.Add(Lot);At+=Width+S.SideClearanceCm;Added=true;break;
                }
                if(!Added)At+=100.;if(Out.Num()>512){Out.Reset();Status=TEXT("District output exceeds 512 whole houses.");return false;}
            }
        }
    }
    if(Out.IsEmpty()){Status=TEXT("No safe whole-house lots; no mutation.");return false;}Status=FString::Printf(TEXT("%d deterministic whole-house lots with explicit street/corner/passage and courtyard clearances."),Out.Num());return true;
}


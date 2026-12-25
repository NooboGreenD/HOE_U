#include "World/HoeSeaVolume.h"
#include "Components/BrushComponent.h"

namespace
{
    int32 SeaStrip(double Y) { return FMath::FloorToInt32(Y / 10000.); }
}

void AHoeSeaVolume::IndexCoast()
{
    Strips.Reset();
    for (int32 I=0; I+1<Edges.Num(); I+=2)
    {
        const double A=Edges[I].Y, B=Edges[I+1].Y;
        const int32 Last=SeaStrip(FMath::Max(A,B));
        for (int32 S=SeaStrip(FMath::Min(A,B)); S<=Last; ++S)
            Strips.FindOrAdd(S).Add(I);
    }
}

void AHoeSeaVolume::PostLoad()
{
    Super::PostLoad();
    IndexCoast();
}

void AHoeSeaVolume::PostInitializeComponents()
{
    Super::PostInitializeComponents();
    // PIE duplicates the serialized edges but not their transient index.
    if (Strips.IsEmpty()) IndexCoast();
}

#if WITH_EDITOR
bool AHoeSeaVolume::SetCoastlines(const TArray<FVector2D>& Pairs)
{
    if (Pairs.Num()<6 || Pairs.Num()%2) return false;
    for (const FVector2D& P : Pairs)
        if (P.ContainsNaN() || P.GetAbsMax()>5.e7) return false;
    Modify();
    Edges=Pairs;
    IndexCoast();
    return !Strips.IsEmpty();
}
#endif

double AHoeSeaVolume::SurfaceZ() const
{
    return GetBrushComponent()->Bounds.GetBox().Max.Z;
}

bool AHoeSeaVolume::ContainsWater(FVector Point) const
{
    if (Strips.IsEmpty() || !GetBrushComponent()->Bounds.GetBox().IsInsideOrOn(Point)) return false;
    // The sea starts at the outer boundary. Half-open intervals count a vertex once.
    bool Wet=true;
    if (const auto* Row=Strips.Find(SeaStrip(Point.Y)))
    {
        for (int32 I : *Row)
        {
            const FVector2D& A=Edges[I];
            const FVector2D& B=Edges[I+1];
            if ((A.Y>Point.Y)!=(B.Y>Point.Y) &&
                Point.X < A.X+(Point.Y-A.Y)*(B.X-A.X)/(B.Y-A.Y))
                Wet=!Wet;
        }
    }
    return Wet;
}

bool AHoeSeaVolume::IsOverlapInVolume(const USceneComponent& TestComponent) const
{
    return ContainsWater(TestComponent.GetComponentLocation());
}

bool AHoeSeaVolume::FitsHull(const FVector& Center, const FVector& Forward, double HalfLength, double HalfBeam) const
{
    const FVector P(Center.X,Center.Y,SurfaceZ()-1.);
    if (!ContainsWater(P)) return false;
    const FVector2D X(Forward.X,Forward.Y), Y(-X.Y,X.X);
    const double Dx=FMath::Abs(X.X)*HalfLength+FMath::Abs(Y.X)*HalfBeam;
    const double Dy=FMath::Abs(X.Y)*HalfLength+FMath::Abs(Y.Y)*HalfBeam;
    const FBox Bounds=GetBrushComponent()->Bounds.GetBox();
    if (P.X-Dx<Bounds.Min.X || P.X+Dx>Bounds.Max.X || P.Y-Dy<Bounds.Min.Y || P.Y+Dy>Bounds.Max.Y) return false;
    // Test the whole oriented hull against shore segments, even in unloaded cells.
    const FVector2D C(P.X,P.Y);
    for (int32 S=SeaStrip(P.Y-Dy); S<=SeaStrip(P.Y+Dy); ++S)
    {
        const auto* Row=Strips.Find(S);
        if (!Row) continue;
        for (int32 I : *Row)
        {
            const FVector2D A=Edges[I]-C,B=Edges[I+1]-C;
            const FVector2D M=(A+B)*.5,D=(B-A)*.5;
            if (FMath::Abs(M.X)>Dx+FMath::Abs(D.X) || FMath::Abs(M.Y)>Dy+FMath::Abs(D.Y)) continue;
            const double U=M|X,V=M|Y,DU=D|X,DV=D|Y;
            if (FMath::Abs(U)>HalfLength+FMath::Abs(DU) || FMath::Abs(V)>HalfBeam+FMath::Abs(DV)) continue;
            if (FMath::Abs(U*DV-V*DU)<=HalfLength*FMath::Abs(DV)+HalfBeam*FMath::Abs(DU)) return false;
        }
    }
    return true;
}

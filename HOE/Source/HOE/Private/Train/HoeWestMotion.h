#pragma once
#include "CoreMinimal.h"

namespace HoeWestMotion
{
    constexpr int32 Count = 8;
    constexpr double DoorX = 2290.;
    constexpr double DeckZ = 108.;
    constexpr double FoldEnd = .76;
    constexpr double HalfWidth = 245.; // includes the rolled rim
    constexpr double Rise = 440.;
    constexpr double Seal = FoldEnd*2.;
    struct FFold
    {
        FTransform Pose;
        double Stretch = 1.;
    };
    // Only motion normal to the joint can open a seam. A horizontal bend
    // displaces the side jambs, a grade change displaces the crown.
    inline double Opening(const FQuat& L,const FQuat& R)
    {
        auto Project=[](const FQuat& From,const FQuat& To)
        {
            const FVector X=To.UnrotateVector(From.GetAxisX());
            return HalfWidth*FMath::Abs(X.Y)+Rise*FMath::Abs(X.Z);
        };
        return FMath::Max(Project(L,R),Project(R,L));
    }

    // Solve the crosshead constrained to a straight slide. The driving pin is in
    // the wheel frame, not the car frame, so lateral throw on bends also counts.
    inline FVector Crosshead(const FVector& Pin,double AxisY,double AxisZ,double Length,double Side)
    {
        const double Off2=FMath::Square(Pin.Y-AxisY)+FMath::Square(Pin.Z-AxisZ);
        return FVector(Pin.X-Side*FMath::Sqrt(FMath::Max(0.,Length*Length-Off2)),AxisY,AxisZ);
    }
    inline FTransform Beam(const FVector& A,const FVector& B,double Length)
    {
        const FVector D=B-A;
        return FTransform(D.Rotation(),A,FVector(D.Size()/Length,1.,1.));
    }

    struct FSpan
    {
        FVector A, B, In, Out;
        FQuat Start;
        explicit FSpan(const FTransform& RearInFront)
        {
            Start=RearInFront.GetRotation();
            A=RearInFront.TransformPosition(FVector(DoorX,0,DeckZ));
            B=FVector(-DoorX,0,DeckZ);
            const double Gap=(B-A).Size();
            In=RearInFront.GetUnitAxis(EAxis::X)*Gap;
            Out=FVector::ForwardVector*Gap;
        }
        FVector Knot(int32 I) const
        {
            return FMath::CubicInterp(A,In,B,Out,double(I)/Count);
        }
        FTransform Slice(int32 I) const
        {
            const FVector P=Knot(I), Q=Knot(I+1);
            return FTransform((Q-P).Rotation(),(P+Q)*.5,FVector((Q-P).Size()/100.,1.,1.));
        }
        void Fit(FFold (&Folds)[Count]) const
        {
            for (int32 I=0;I<Count;++I) Folds[I].Pose=Slice(I);
            for (int32 I=0;I<=Count;++I)
            {
                const FQuat L=I ? Folds[I-1].Pose.GetRotation() : Start;
                const FQuat R=I<Count ? Folds[I].Pose.GetRotation() : FQuat::Identity;
                const double Cos=FMath::Max(.5,L.GetAxisX().Dot(R.GetAxisX()));
                const double Lap=(Opening(L,R)+7.)/(Cos*(I==0 || I==Count ? 1. : 2.));
                // Extend the skirts about their centres only at tight bends.
                for (int32 J=FMath::Max(0,I-1); J<FMath::Min(Count,I+1); ++J)
                {
                    FFold& Part=Folds[J];
                    const double Length=FMath::Max(1.,100.*Part.Pose.GetScale3D().X);
                    Part.Stretch=FMath::Max(Part.Stretch,(.5+Lap/Length)/FoldEnd);
                }
            }
        }
    };
}

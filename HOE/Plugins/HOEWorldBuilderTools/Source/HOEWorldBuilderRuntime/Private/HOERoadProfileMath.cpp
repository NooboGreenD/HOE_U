#include "HOERoadProfileActor.h"
#include "HOEWorldSplineActor.h" // shared stable grade convention only, not legacy actor modifications

namespace
{
bool Range(double V,double Min,double Max){return FMath::IsFinite(V)&&V>=Min&&V<=Max;}
double CrossXY(const FVector& A,const FVector& B,const FVector& C){return (B.X-A.X)*(C.Y-A.Y)-(B.Y-A.Y)*(C.X-A.X);}
double LengthXY(const FVector& V){return FMath::Sqrt(V.X*V.X+V.Y*V.Y);}
struct FEdge
{
    FVector A,B;double MinX,MaxX,MinY,MaxY;
    FEdge(FVector P,FVector Q):A(P),B(Q),MinX(FMath::Min(P.X,Q.X)),MaxX(FMath::Max(P.X,Q.X)),MinY(FMath::Min(P.Y,Q.Y)),MaxY(FMath::Max(P.Y,Q.Y)){}
};
bool Intersects(const FEdge& L,const FEdge& R)
{
    constexpr double Eps=.01;
    if(L.MinX>R.MaxX+Eps||R.MinX>L.MaxX+Eps||L.MinY>R.MaxY+Eps||R.MinY>L.MaxY+Eps)return false;
    auto Sign=[](double V){return V>1.e-5?1:V<-1.e-5?-1:0;};
    const int32 A=Sign(CrossXY(L.A,L.B,R.A)),B=Sign(CrossXY(L.A,L.B,R.B)),C=Sign(CrossXY(R.A,R.B,L.A)),D=Sign(CrossXY(R.A,R.B,L.B));
    auto On=[](const FEdge& E,const FVector& P){return P.X>=E.MinX-.01&&P.X<=E.MaxX+.01&&P.Y>=E.MinY-.01&&P.Y<=E.MaxY+.01;};
    if(A*B<0&&C*D<0)return true;
    return (A==0&&On(L,R.A))||(B==0&&On(L,R.B))||(C==0&&On(R,L.A))||(D==0&&On(R,L.B));
}
bool Boundary(const FHOERoadPlan& P,FString& Error)
{
    TArray<FVector> Loop=P.LeftOuterEdges;for(int32 I=P.RightOuterEdges.Num()-1;I>=0;--I)Loop.Add(P.RightOuterEdges[I]);
    TArray<FEdge> Edges;Edges.Reserve(Loop.Num());for(int32 I=0;I<Loop.Num();++I)Edges.Emplace(Loop[I],Loop[(I+1)%Loop.Num()]);
    for(int32 I=0;I<Edges.Num();++I)for(int32 J=I+2;J<Edges.Num();++J)
    {
        if(I==0&&J==Edges.Num()-1)continue;
        if(Intersects(Edges[I],Edges[J])){Error=FString::Printf(TEXT("Road boundary overlap at edges %d/%d. Widen bend or reduce road/shoulder width."),I,J);return false;}
    }
    return true;
}
struct FGrid
{
    int32 Rows,Cols;TArray<FVector> V,N,T;TArray<FVector2D> UV0,UV1;TArray<FLinearColor> Colors;
    FGrid(int32 R,int32 C):Rows(R),Cols(C){const int32 Count=Rows*Cols;V.Reserve(Count);UV0.Reserve(Count);UV1.Reserve(Count);Colors.Reserve(Count);}
    int32 At(int32 R,int32 C)const{return R*Cols+C;}
    void Add(FVector P,double U,double Across,double Half,float Shoulder,const FHOERoadProfile& Profile)
    {
        V.Add(P);UV0.Emplace(U,Across/Profile.UVAcrossTileCm);UV1.Emplace(Across/Half,Shoulder);
        Colors.Emplace(float(FMath::Clamp(FMath::Abs(Across)/Half,0.,1.)),Shoulder,0.f,1.f);
    }
    bool Finish(FString& Error)
    {
        for(int32 R=1;R<Rows;++R)for(int32 C=1;C<Cols;++C)
        {
            const FVector& A=V[At(R-1,C-1)],&B=V[At(R-1,C)],&D=V[At(R,C-1)],&E=V[At(R,C)];
            if(CrossXY(A,D,B)<=.0001||CrossXY(D,E,B)<=.0001){Error=FString::Printf(TEXT("Folded road at station %d/column %d."),R,C);return false;}
        }
        N.SetNumUninitialized(V.Num());T.SetNumUninitialized(V.Num());
        for(int32 R=0;R<Rows;++R)for(int32 C=0;C<Cols;++C)
        {
            const FVector U=(V[At(FMath::Min(R+1,Rows-1),C)]-V[At(FMath::Max(R-1,0),C)]).GetSafeNormal();
            const FVector Side=(V[At(R,FMath::Min(C+1,Cols-1))]-V[At(R,FMath::Max(C-1,0))]).GetSafeNormal();
            const FVector Normal=FVector::CrossProduct(U,Side).GetSafeNormal();
            if(U.IsNearlyZero()||Normal.IsNearlyZero()||Normal.Z<=0.){Error=TEXT("Degenerate road surface frame.");return false;}
            N[At(R,C)]=Normal;T[At(R,C)]=U;
        }
        return true;
    }
    FHOERoadMeshSection Extract(int32 First,int32 Last)const
    {
        FHOERoadMeshSection S;const int32 Cn=Last-First+1;
        for(int32 R=0;R<Rows;++R)for(int32 C=First;C<=Last;++C)
        {
            const int32 I=At(R,C);S.Vertices.Add(V[I]);S.Normals.Add(N[I]);S.Tangents.Add(T[I]);S.UV0.Add(UV0[I]);S.UV1.Add(UV1[I]);S.Colors.Add(Colors[I]);
        }
        for(int32 R=0;R<Rows-1;++R)for(int32 C=0;C<Cn-1;++C)
        {const int32 A=R*Cn+C,B=A+1,D=A+Cn,E=D+1;S.Triangles.Append({A,B,D,D,B,E});}
        return S;
    }
};
FVector InterpAtDistance(const TArray<double>& D,const TArray<FVector>& V,double X)
{
    int32 A=0,B=D.Num()-1;while(B-A>1){int32 M=A+(B-A)/2;if(D[M]<=X)A=M;else B=M;}
    return FMath::Lerp(V[A],V[B],FMath::Clamp((X-D[A])/(D[B]-D[A]),0.,1.));
}
bool RoadsideGaps(const FHOERoadProfile& P,int32 Side,double Origin,double Length,bool Periodic,TArray<FVector2D>& Out,FString& Error)
{
    TArray<FVector2D> Gaps;
    auto Add=[&](double A,double B){A=FMath::Clamp(A,0.,Length);B=FMath::Clamp(B,0.,Length);if(B>A+.0001)Gaps.Emplace(A,B);};
    for(const auto& X:P.RoadsideExclusions)
        if(X.Side==0||X.Side==Side)Add(X.StartCm,X.EndCm);
    if(Periodic&&P.bInterruptedFenceRuns)
    {
        const double Stride=P.FenceRunLengthCm+P.FenceRunGapCm;
        const double First=FMath::FloorToDouble(Origin/Stride)-1.,Last=FMath::CeilToDouble((Origin+Length)/Stride)+1.;
        if(Last-First>6000.){Error=TEXT("Too many roadside gap windows.");return false;}
        for(double K=First;K<=Last;++K)Add(K*Stride+P.FenceRunLengthCm-Origin,(K+1.)*Stride-Origin);
    }
    Gaps.Sort([](const FVector2D& A,const FVector2D& B){return A.X<B.X;});
    Out.Reset();
    for(const auto& W:Gaps)
        if(!Out.IsEmpty()&&W.X<=Out.Last().Y+.0001)Out.Last().Y=FMath::Max(Out.Last().Y,W.Y);
        else Out.Add(W);
    return true;
}
bool InterruptedFence(const FHOERoadProfile& P,const TArray<FVector>& Directions,double Origin,FHOERoadPlan& Plan,FString& Error)
{
    for(int32 Side:{-1,1})
    {
        if((Side<0&&!P.bLeftFence)||(Side>0&&!P.bRightFence))continue;
        TArray<FVector2D> Gaps,Runs;if(!RoadsideGaps(P,Side,Origin,Plan.LengthCm,true,Gaps,Error))return false;
        double Start=0.;for(const auto& G:Gaps){if(G.X-Start>=P.FenceSpacingCm*.5)Runs.Emplace(Start,G.X);Start=FMath::Max(Start,G.Y);}
        if(Plan.LengthCm-Start>=P.FenceSpacingCm*.5)Runs.Emplace(Start,Plan.LengthCm);
        const auto& Edge=Side<0?Plan.LeftOuterEdges:Plan.RightOuterEdges;
        for(const auto& Run:Runs)
        {
            const int32 Count=int32(FMath::CeilToInt((Run.Y-Run.X)/P.FenceSpacingCm));
            if(Count<1||Plan.Posts.Num()+Plan.Panels.Num()+2*Count+1>FHOERoadProfileMath::MaxFenceInstances)
            {Error=TEXT("Interrupted fence exceeds bounded instance budget.");return false;}
            FVector Prev=FVector::ZeroVector;double PrevD=0.;
            for(int32 I=0;I<=Count;++I)
            {
                const double D=FMath::Lerp(Run.X,Run.Y,double(I)/Count);
                const FVector Direction=InterpAtDistance(Plan.DistancesCm,Directions,D).GetSafeNormal();
                if(Direction.IsNearlyZero()){Error=TEXT("Invalid interrupted fence tangent.");return false;}
                const FVector Right=FVector::CrossProduct(FVector::UpVector,Direction);
                const FVector Base=InterpAtDistance(Plan.DistancesCm,Edge,D)+Side*P.FenceOutsetCm*Right;
                auto& Post=Plan.Posts.AddDefaulted_GetRef();Post.DistanceCm=D;Post.Side=Side;
                Post.Transform=FTransform(FRotator(0.,Direction.Rotation().Yaw,0.),Base,FVector::OneVector);
                if(I>0)
                {
                    const FVector Delta=Base-Prev;const double Span=Delta.Length();
                    if(!Range(Span,.05,P.FenceSpacingCm*4.)){Error=TEXT("Invalid interrupted fence panel span.");return false;}
                    auto& Panel=Plan.Panels.AddDefaulted_GetRef();Panel.DistanceCm=(PrevD+D)*.5;Panel.StartDistanceCm=PrevD;Panel.EndDistanceCm=D;Panel.Side=Side;
                    Panel.Transform=FTransform(Delta.Rotation(),Prev,FVector(Span/P.FencePanelNativeLengthCm,1.,1.));
                }
                Prev=Base;PrevD=D;
            }
        }
    }
    return true;
}
bool PlanLamps(const FHOERoadProfile& P,const TArray<FVector>& Directions,double Origin,FHOERoadPlan& Plan,FString& Error)
{
    if(!P.bRoadLamps)return true;
    const double Step=P.LampIntervalCm,First=FMath::CeilToDouble((Origin-.00001)/Step)*Step-Origin;
    const double Count=FMath::Max(0.,FMath::FloorToDouble((Plan.LengthCm-First+.00001)/Step)+1.);
    if(!Range(Count,0.,FHOERoadProfileMath::MaxLampInstances)){Error=TEXT("Lamp instance budget exceeded.");return false;}
    for(int32 Side:{-1,1})
    {
        if((P.LampSideMode==2&&Side>0)||(P.LampSideMode==3&&Side<0))continue;
        TArray<FVector2D> Gaps;if(!RoadsideGaps(P,Side,Origin,Plan.LengthCm,true,Gaps,Error))return false;
        const auto& Edge=Side<0?Plan.LeftOuterEdges:Plan.RightOuterEdges;
        for(int32 I=0;I<int32(Count);++I)
        {
            const double D=FMath::Clamp(First+I*Step,0.,Plan.LengthCm);
            const int64 Lattice=FMath::RoundToInt64((Origin+D)/Step);
            if(P.LampSideMode==0&&Side!=(Lattice%2==0?-1:1))continue;
            if(Gaps.ContainsByPredicate([D](const FVector2D& G){return D>=G.X-.001&&D<=G.Y+.001;}))continue;
            if(Plan.Lamps.Num()>=FHOERoadProfileMath::MaxLampInstances){Error=TEXT("Lamp instance budget exceeded.");return false;}
            const FVector Direction=InterpAtDistance(Plan.DistancesCm,Directions,D).GetSafeNormal();
            if(Direction.IsNearlyZero()){Error=TEXT("Invalid lamp frame.");return false;}
            const FVector Right=FVector::CrossProduct(FVector::UpVector,Direction);
            const FVector Base=InterpAtDistance(Plan.DistancesCm,Edge,D)+Side*P.LampOutsetCm*Right;
            const bool Flip=(Side>0)==P.bLampArmPositiveY;
            auto& Lamp=Plan.Lamps.AddDefaulted_GetRef();Lamp.DistanceCm=D;Lamp.Side=Side;
            Lamp.Transform=FTransform(FRotator(0.,Direction.Rotation().Yaw+(Flip?180.:0.),0.),Base,FVector::OneVector);
        }
    }
    if(P.bLampLights&&Plan.Lamps.Num()>FHOERoadProfileMath::MaxLampLights)
    {Error=TEXT("Optional actual light component budget exceeded; increase lamp interval or split source.");return false;}
    return true;
}
bool Fence(const FHOERoadProfile& P,const TArray<FVector>& Directions,double Origin,FHOERoadPlan& Plan,FString& Error)
{
    const int32 Sides=int32(P.bLeftFence)+int32(P.bRightFence);if(!Sides)return true;
    if(P.bInterruptedFenceRuns||!P.RoadsideExclusions.IsEmpty())return InterruptedFence(P,Directions,Origin,Plan,Error);
    const double Step=P.FenceSpacingCm;
    const double First=FMath::CeilToDouble((Origin-.00001)/Step)*Step-Origin;
    const double Estimate=FMath::Max(0.,FMath::FloorToDouble((Plan.LengthCm-First+.00001)/Step)+1.);
    if(!Range(Estimate,0.,FHOERoadProfileMath::MaxFenceInstances)||Estimate*Sides*2>FHOERoadProfileMath::MaxFenceInstances)
    {Error=TEXT("Fence count exceeds 6000 bounded instances; use larger spacing or shorter source.");return false;}
    for(int32 Side:{-1,1})
    {
        if((Side<0&&!P.bLeftFence)||(Side>0&&!P.bRightFence))continue;
        const TArray<FVector>& Edge=Side<0?Plan.LeftOuterEdges:Plan.RightOuterEdges;
        FVector Previous=FVector::ZeroVector;double PreviousD=0.;bool bPrevious=false;
        for(int32 I=0;I<int32(Estimate);++I)
        {
            const double D=FMath::Clamp(First+I*Step,0.,Plan.LengthCm);
            const FVector Direction=InterpAtDistance(Plan.DistancesCm,Directions,D).GetSafeNormal();
            if(Direction.IsNearlyZero()){Error=TEXT("Invalid fence frame.");return false;}
            const FVector Right=FVector::CrossProduct(FVector::UpVector,Direction);
            const FVector Base=InterpAtDistance(Plan.DistancesCm,Edge,D)+Side*P.FenceOutsetCm*Right;
            auto& Post=Plan.Posts.AddDefaulted_GetRef();Post.DistanceCm=D;Post.Side=Side;
            Post.Transform=FTransform(FRotator(0.,Direction.Rotation().Yaw,0.),Base,FVector::OneVector);
            if(bPrevious)
            {
                const FVector Delta=Base-Previous;const double Span=Delta.Length();
                if(!Range(Span,.05,Step*4.)){Error=TEXT("Collapsed or excessive fence panel span; check offsets and bends.");return false;}
                auto& Panel=Plan.Panels.AddDefaulted_GetRef();Panel.DistanceCm=(PreviousD+D)*.5;Panel.StartDistanceCm=PreviousD;Panel.EndDistanceCm=D;Panel.Side=Side;
                Panel.Transform=FTransform(Delta.Rotation(),Previous,FVector(Span/P.FencePanelNativeLengthCm,1.,1.));
            }
            bPrevious=true;Previous=Base;PreviousD=D;
        }
    }
    return true;
}
bool SliceStrip(const FHOERoadMeshSection& Src,int32 Rows,int32 A,int32 B,const FVector& Origin,FHOERoadMeshSection& Dst)
{
    const int32 Count=Src.Vertices.Num();if(!Count)return !Src.Triangles.Num()&&!Src.Normals.Num()&&!Src.Tangents.Num()&&!Src.UV0.Num()&&!Src.UV1.Num()&&!Src.Colors.Num();
    const int32 Cols=Count/Rows;
    if(Cols<2||Count!=Cols*Rows||Src.Normals.Num()!=Count||Src.Tangents.Num()!=Count||Src.UV0.Num()!=Count||Src.UV1.Num()!=Count||Src.Colors.Num()!=Count||Src.Triangles.Num()!=(Rows-1)*(Cols-1)*6)return false;
    for(int32 I=A*Cols;I<(B+1)*Cols;++I)
    {Dst.Vertices.Add(Src.Vertices[I]-Origin);Dst.Normals.Add(Src.Normals[I]);Dst.Tangents.Add(Src.Tangents[I]);Dst.UV0.Add(Src.UV0[I]);Dst.UV1.Add(Src.UV1[I]);Dst.Colors.Add(Src.Colors[I]);}
    const int32 First=A*Cols,Limit=(B+1)*Cols,Stride=(Cols-1)*6;
    for(int32 I=A*Stride;I<B*Stride;++I){const int32 V=Src.Triangles[I];if(V<First||V>=Limit)return false;Dst.Triangles.Add(V-First);}
    return true;
}
}

FHOERoadProfile FHOERoadProfile::ForKind(EHOERoadProfileKind Kind)
{
    FHOERoadProfile P;
    if(Kind==EHOERoadProfileKind::RuralGravel){P.CarriagewayWidthCm=450.;P.LeftShoulderCm=P.RightShoulderCm=50.;P.CrownCrossfallPct=3.;P.ShoulderFallPct=5.;P.MinBendRadiusCm=750.;P.MaxGradePct=15.;P.UVAlongTileCm=P.UVAcrossTileCm=150.;}
    else if(Kind==EHOERoadProfileKind::DirtCartRoad){P.CarriagewayWidthCm=320.;P.LeftShoulderCm=P.RightShoulderCm=35.;P.CrownCrossfallPct=3.5;P.ShoulderFallPct=6.;P.MinBendRadiusCm=500.;P.MaxGradePct=18.;P.UVAlongTileCm=P.UVAcrossTileCm=200.;}
    else if(Kind==EHOERoadProfileKind::Footpath){P.CarriagewayWidthCm=120.;P.LeftShoulderCm=P.RightShoulderCm=20.;P.CrownCrossfallPct=2.;P.ShoulderFallPct=6.;P.SampleStepCm=75.;P.MinBendRadiusCm=200.;P.MaxGradePct=30.;P.UVAlongTileCm=P.UVAcrossTileCm=150.;}
    return P;
}
void FHOERoadProfileMath::NaturalOffsets(const FHOERoadProfile& P,float WidthScale,TArray<double>& Offsets)
{
    Offsets.Reset();const double H=.5*P.CarriagewayWidthCm*WidthScale,L=P.LeftShoulderCm*WidthScale,R=P.RightShoulderCm*WidthScale;
    if(L>0.){Offsets.Add(-H-L);Offsets.Add(-H-.5*L);}
    for(int32 I=-3;I<=3;++I)Offsets.Add(H*double(I)/3.);
    if(R>0.){Offsets.Add(H+.5*R);Offsets.Add(H+R);}
}
double FHOERoadProfileMath::NaturalRelief(const FHOERoadProfile& P,double Across,double Half)
{
    const double U=FMath::Abs(Across)/Half;
    if(U>=1.)return 0.;
    const double Crown=Half*P.NaturalCrownPct*.01*(1.-U*U);
    // Broad cart tracks at +/- 2/3 carriage width; never cut below surveyed Landscape.
    const double R=FMath::Clamp(1.-FMath::Abs(U-2./3.)*5.,0.,1.);
    return FMath::Max(0.,Crown-P.NaturalRutDepthCm*R*R);
}
bool FHOERoadProfileMath::InterpolateExplicitCrossSection(const FHOERoadAuthoredCrossSection& A,const FHOERoadAuthoredCrossSection& B,
    int32 ExpectedColumns,double Alpha,TArray<double>& Out,FString& Error)
{
    if((ExpectedColumns!=7&&ExpectedColumns!=9&&ExpectedColumns!=11)||A.TopZCm.Num()!=ExpectedColumns||B.TopZCm.Num()!=ExpectedColumns||
        !FMath::IsFinite(Alpha)||Alpha<0.||Alpha>1.)
    {Error=TEXT("Explicit road row requires 7/9/11 finite top datums and interpolation in [0,1].");return false;}
    TArray<double> Result;Result.Reserve(ExpectedColumns);
    for(int32 I=0;I<ExpectedColumns;++I)
    {
        const double X=A.TopZCm[I],Y=B.TopZCm[I];
        if(!FMath::IsFinite(X)||!FMath::IsFinite(Y))
        {Error=TEXT("Nonfinite explicit road row height.");return false;}
        const double Z=(Alpha==0.)?X:((Alpha==1.)?Y:FMath::Lerp(X,Y,Alpha));
        if(!FMath::IsFinite(Z)){Error=TEXT("Nonfinite interpolated road row height.");return false;}
        Result.Add(Z);
    }
    Out=MoveTemp(Result);Error.Reset();return true;
}
bool FHOERoadProfileMath::ValidateProfile(const FHOERoadProfile& P,FString& Error)
{
    Error.Reset();
    if(P.bNaturalSurface&&(!Range(P.NaturalClearanceCm,.099,3.)||!Range(P.NaturalCrownPct,0.,4.)||!Range(P.NaturalRutDepthCm,0.,4.)||!Range(P.NaturalMaxCrossfallPct,5.,35.)))
    {Error=TEXT("Invalid bounded natural road fit settings.");return false;}
    if((P.bInterruptedFenceRuns&&(!Range(P.FenceRunLengthCm,500.,50000.)||!Range(P.FenceRunGapCm,100.,5000.)))||P.RoadsideExclusions.Num()>512||
       (P.bRoadLamps&&(!Range(P.LampIntervalCm,1000.,10000.)||!Range(P.LampOutsetCm,15.,300.)||!Range(P.LampBaseHalfWidthCm,1.,50.)||P.LampOutsetCm<P.LampBaseHalfWidthCm||P.LampSideMode<0||P.LampSideMode>3||P.LampEmitterLocalCm.ContainsNaN()||!Range(P.LampIntensity,0.,10000.))))
    {Error=TEXT("Invalid roadside runs, exclusions or lamp settings.");return false;}
    for(const auto& X:P.RoadsideExclusions)if(!Range(X.StartCm,0.,1.e7)||!Range(X.EndCm,X.StartCm+.001,1.e7)||X.Side< -1||X.Side>1){Error=TEXT("Invalid explicit roadside exclusion.");return false;}
    if(!Range(P.CarriagewayWidthCm,80.,2000.)||!Range(P.LeftShoulderCm,0.,500.)||!Range(P.RightShoulderCm,0.,500.)||
       !Range(P.CrownCrossfallPct,0.,10.)||!Range(P.ShoulderFallPct,0.,20.)||!Range(P.MaxShoulderFitPct,5.,100.)||
       !Range(P.SampleStepCm,25.,500.)||!Range(P.UVAlongTileCm,25.,2000.)||!Range(P.UVAcrossTileCm,25.,2000.)||
       !Range(P.MinBendRadiusCm,100.,100000.)||!Range(P.MaxGradePct,1.,60.)||!Range(P.FenceSpacingCm,100.,500.)||
       !Range(P.FenceOutsetCm,0.,150.)||!Range(P.FencePanelNativeLengthCm,100.,500.))
    {Error=TEXT("Invalid road profile dimensions, slopes, sampling, radius, UV or fence limits.");return false;}
    return true;
}
bool FHOERoadProfileMath::Build(const TArray<FHOERoadStation>& S,const FHOERoadProfile& P,EHOERoadTerrainFit Fit,double Origin,FHOERoadPlan& Out,FString& Error)
{
    if(!ValidateProfile(P,Error))return false;
    const bool bExplicit=Fit==EHOERoadTerrainFit::ExplicitAuthoredCrossSections;
    if(bExplicit&&!P.bNaturalSurface){Error=TEXT("Explicit authored cross sections require the dense natural-surface mesh layout.");return false;}
    if(S.Num()<2||S.Num()>MaxStations||!Range(Origin,-1.e8,1.e8)||!FMath::IsNearlyZero(S[0].DistanceCm,.001)||!Range(S.Last().DistanceCm,100.,1.e7))
    {Error=TEXT("Road requires 2-2001 stations, at least one meter, finite cumulative datum; use shorter source or larger valid sampling step.");return false;}
    FHOERoadPlan Plan;Plan.LengthCm=S.Last().DistanceCm;Plan.SampleCount=S.Num();Plan.MinWidthCm=MAX_flt;Plan.WorstBendRadiusCm=MAX_flt;
    TArray<FVector> Directions;Directions.Reserve(S.Num());
    const bool bL=P.LeftShoulderCm>0.f,bR=P.RightShoulderCm>0.f;const int32 First=bL?(P.bNaturalSurface?2:1):0,Last=First+(P.bNaturalSurface?6:2);
    FGrid Grid(S.Num(),P.bNaturalSurface?7+2*int32(bL)+2*int32(bR):3+int32(bL)+int32(bR));
    for(int32 I=0;I<S.Num();++I)
    {
        const auto& A=S[I];const double Width=P.CarriagewayWidthCm*A.WidthScale,Half=Width*.5;
        const double LW=P.LeftShoulderCm*A.WidthScale,RW=P.RightShoulderCm*A.WidthScale;
        if(A.Center.ContainsNaN()||A.Forward.ContainsNaN()||!Range(A.DistanceCm,0.,Plan.LengthCm)||!Range(A.WidthScale,.25,4.)||!Range(Width,50.,4000.)||!Range(LW,0.,1200.)||!Range(RW,0.,1200.))
        {Error=FString::Printf(TEXT("Invalid road station or point width scale %d."),I);return false;}
        const double Horiz=LengthXY(A.Forward);if(Horiz<.0001){Error=TEXT("Vertical/zero road tangent.");return false;}
        const FVector Dir(A.Forward.X/Horiz,A.Forward.Y/Horiz,0.);Directions.Add(Dir);
        if(Fit==EHOERoadTerrainFit::AuthoredDatum||bExplicit)
        {
            const double Grade=100.*FMath::Abs(A.Forward.Z)/Horiz;
            if(!Range(Grade,0.,P.MaxGradePct+.0001)){Error=FString::Printf(TEXT("Authored road tangent grade %.2f%% above %.2f%%."),Grade,P.MaxGradePct);return false;}
            Plan.MaxAbsGradePct=FMath::Max(Plan.MaxAbsGradePct,float(Grade));
        }
        if(I>0)
        {
            const FVector Delta=A.Center-S[I-1].Center;const double Run=LengthXY(Delta);float Grade=0.f;
            if(Run<.01||A.DistanceCm<=S[I-1].DistanceCm+.0001||!FHOESplineTerrainMath::Grade(S[I-1].Center,A.Center,Grade)||FMath::Abs(Grade)>P.MaxGradePct+.0001f)
            {Error=FString::Printf(TEXT("Coincident/over-grade road interval %d/%d (%.2f%%)."),I-1,I,Grade);return false;}
            const FVector Chord(Delta.X/Run,Delta.Y/Run,0.);
            if(FVector::DotProduct(Chord,Dir)<=.05||FVector::DotProduct(Chord,Directions[I-1])<=.05){Error=TEXT("Cusp or reversed tangent in road route.");return false;}
            Plan.MaxAbsGradePct=FMath::Max(Plan.MaxAbsGradePct,FMath::Abs(Grade));
        }
        if(I>1)
        {
            const FVector& B=S[I-1].Center,&C=S[I-2].Center;const double Cross=FMath::Abs(CrossXY(C,B,A.Center));
            if(Cross>1.e-5)
            {
                const double R=LengthXY(B-C)*LengthXY(A.Center-B)*LengthXY(A.Center-C)/(2.*Cross);
                if(!FMath::IsFinite(R)||R<P.MinBendRadiusCm-.05){Error=FString::Printf(TEXT("Road bend radius %.1fcm below %.1fcm at station %d."),R,P.MinBendRadiusCm,I);return false;}
                Plan.WorstBendRadiusCm=FMath::Min(Plan.WorstBendRadiusCm,float(R));
            }
        }
        Plan.MinWidthCm=FMath::Min(Plan.MinWidthCm,float(Width));Plan.MaxWidthCm=FMath::Max(Plan.MaxWidthCm,float(Width));
        const FVector Right=FVector::CrossProduct(FVector::UpVector,Dir);const double U=(Origin+A.DistanceCm)/P.UVAlongTileCm;
        if(P.bNaturalSurface)
        {
            TArray<double> Offsets;NaturalOffsets(P,A.WidthScale,Offsets);
            const bool Fitted=Fit!=EHOERoadTerrainFit::AuthoredDatum&&!bExplicit;
            if(Fitted&&A.NaturalGroundZ.Num()!=Offsets.Num()){Error=FString::Printf(TEXT("Missing full natural Landscape cross section at row %d."),I);return false;}
            if(bExplicit&&(A.AuthoredTopZ.Num()!=Offsets.Num()||!FMath::IsFinite(A.AuthoredTopZ[First+3])||
                !FMath::IsNearlyEqual(A.AuthoredTopZ[First+3],A.Center.Z,.001)))
            {Error=FString::Printf(TEXT("Missing explicit road top row or mismatched centre at row %d."),I);return false;}
            TArray<FVector> Cross;Cross.Reserve(Offsets.Num());
            const double CenterRelief=NaturalRelief(P,0.,Half);
            for(int32 C=0;C<Offsets.Num();++C)
            {
                const double Across=Offsets[C],Relief=NaturalRelief(P,Across,Half);
                const double Z=bExplicit?A.AuthoredTopZ[C]:(Fitted?A.NaturalGroundZ[C]+P.NaturalClearanceCm+Relief:A.Center.Z-CenterRelief+Relief);
                if(!FMath::IsFinite(Z)){Error=TEXT("Nonfinite natural road cross datum.");return false;}
                FVector Pos=A.Center+Across*Right;Pos.Z=Z;Cross.Add(Pos);
                if(C>0)
                {
                    const double Limit=(C<=First||C>Last)?P.MaxShoulderFitPct:P.NaturalMaxCrossfallPct;
                    if(FMath::Abs(Z-Cross[C-1].Z)*100.>Limit*(Across-Offsets[C-1])+.001)
                    {Error=FString::Printf(TEXT("Natural crossfall exceeds %.2f%% at row %d column %d; terrain unchanged."),Limit,I,C);return false;}
                }
                if(I>0)
                {
                    const FVector Prev=Grid.V[Grid.At(I-1,C)];
                    const double Run=LengthXY(Pos-Prev);
                    if(Run<.01||FMath::Abs(Pos.Z-Prev.Z)*100.>P.MaxGradePct*Run+.001)
                    {Error=FString::Printf(TEXT("Natural lane/shoulder grade above limit at row %d column %d."),I,C);return false;}
                    if(bExplicit)Plan.MaxAbsGradePct=FMath::Max(Plan.MaxAbsGradePct,float(FMath::Abs(Pos.Z-Prev.Z)*100./Run));
                }
                const float Shoulder=float(FMath::Clamp(Across<0.?(-Across-Half)/FMath::Max(LW,1.):(Across-Half)/FMath::Max(RW,1.),0.,1.));
                Grid.Add(Pos,U,Across,Half,Shoulder,P);
            }
            Plan.CrownCenters.Add(Cross[First+3]);Plan.LeftOuterEdges.Add(Cross[0]);Plan.RightOuterEdges.Add(Cross.Last());Plan.DistancesCm.Add(A.DistanceCm);
            continue;
        }
        const double LaneDrop=-Half*P.CrownCrossfallPct*.01;
        double LeftZ=A.Center.Z+LaneDrop-LW*P.ShoulderFallPct*.01,RightZ=A.Center.Z+LaneDrop-RW*P.ShoulderFallPct*.01;
        if(Fit==EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges)
        {
            if(bL){if(!A.bHasLeftShoulderDatum||!FMath::IsFinite(A.LeftShoulderDatumZ)||FMath::Abs(A.LeftShoulderDatumZ-(A.Center.Z+LaneDrop))>LW*P.MaxShoulderFitPct*.01+.001)
                {Error=FString::Printf(TEXT("Missing/over-steep left Landscape shoulder fit at %d."),I);return false;}LeftZ=A.LeftShoulderDatumZ;}
            if(bR){if(!A.bHasRightShoulderDatum||!FMath::IsFinite(A.RightShoulderDatumZ)||FMath::Abs(A.RightShoulderDatumZ-(A.Center.Z+LaneDrop))>RW*P.MaxShoulderFitPct*.01+.001)
                {Error=FString::Printf(TEXT("Missing/over-steep right Landscape shoulder fit at %d."),I);return false;}RightZ=A.RightShoulderDatumZ;}
        }
        auto At=[&](double Across,double Z){FVector V=A.Center+Across*Right;V.Z=Z;return V;};
        const FVector LeftLane=At(-Half,A.Center.Z+LaneDrop),RightLane=At(Half,A.Center.Z+LaneDrop);
        const FVector LeftOuter=At(-Half-LW,LeftZ),RightOuter=At(Half+RW,RightZ);
        if(bL)Grid.Add(LeftOuter,U,-Half-LW,Half,1.f,P);
        Grid.Add(LeftLane,U,-Half,Half,0.f,P);Grid.Add(A.Center,U,0.,Half,0.f,P);Grid.Add(RightLane,U,Half,Half,0.f,P);
        if(bR)Grid.Add(RightOuter,U,Half+RW,Half,1.f,P);
        Plan.CrownCenters.Add(A.Center);Plan.LeftOuterEdges.Add(LeftOuter);Plan.RightOuterEdges.Add(RightOuter);Plan.DistancesCm.Add(A.DistanceCm);
    }
    if(!Grid.Finish(Error)||!Boundary(Plan,Error))return false;
    Plan.Strips.Add(Grid.Extract(First,Last));Plan.Strips.Add(bL?Grid.Extract(0,First):FHOERoadMeshSection{});Plan.Strips.Add(bR?Grid.Extract(Last,Last+(P.bNaturalSurface?2:1)):FHOERoadMeshSection{});
    if(!Fence(P,Directions,Origin,Plan,Error)||!PlanLamps(P,Directions,Origin,Plan,Error))return false;
    if(Plan.WorstBendRadiusCm==MAX_flt)Plan.WorstBendRadiusCm=0.f;
    Out=MoveTemp(Plan);Error=FString::Printf(TEXT("Road %.1fm, %d stations, width %.2f-%.2fm, grade %.2f%%; %d posts/%d panels. No terrain changed."),Out.LengthCm*.01,Out.SampleCount,Out.MinWidthCm*.01,Out.MaxWidthCm*.01,Out.MaxAbsGradePct,Out.Posts.Num(),Out.Panels.Num());return true;
}
bool FHOERoadProfileMath::Slice(const FHOERoadPlan& Full,double MaxLengthCm,TArray<FHOERoadSectionPlan>& Out,FString& Error)
{
    Error.Reset();const int32 Rows=Full.DistancesCm.Num();
    if(Rows<2||Rows!=Full.SampleCount||Full.CrownCenters.Num()!=Rows||Full.Strips.Num()!=3||!Range(MaxLengthCm,1000.,100000.))
    {Error=TEXT("Expected validated road rows and section size 10-1000m.");return false;}
    for(int32 I=1;I<Rows;++I)if(!Range(Full.DistancesCm[I]-Full.DistancesCm[I-1],.0001,MaxLengthCm))
    {Error=TEXT("Invalid road station spacing; adjust sampling.");return false;}
    TArray<FHOERoadSectionPlan> Result;int32 Posts=0,Panels=0,Lamps=0;
    for(int32 A=0;A<Rows-1;)
    {
        int32 B=A+1;while(B+1<Rows&&Full.DistancesCm[B+1]-Full.DistancesCm[A]<=MaxLengthCm)++B;
        auto& P=Result.AddDefaulted_GetRef();P.SourceLocalOrigin=Full.CrownCenters[A+(B-A)/2];P.FirstRow=A;P.LastRow=B;P.StartCm=Full.DistancesCm[A];P.EndCm=Full.DistancesCm[B];
        for(const auto& S:Full.Strips)if(!SliceStrip(S,Rows,A,B,P.SourceLocalOrigin,P.Strips.AddDefaulted_GetRef()))
        {Error=TEXT("Unexpected road strip topology during section slicing.");return false;}
        const bool bFinal=B==Rows-1;
        auto Own=[&](const TArray<FHOERoadFenceInstance>& Src,TArray<FHOERoadFenceInstance>& Dst)
        {
            for(const auto& Piece:Src)if(Piece.DistanceCm>=P.StartCm&&(Piece.DistanceCm<P.EndCm||(bFinal&&Piece.DistanceCm<=P.EndCm)))
            {auto Copy=Piece;Copy.Transform.AddToTranslation(-P.SourceLocalOrigin);Dst.Add(Copy);}
        };
        Own(Full.Posts,P.Posts);Own(Full.Panels,P.Panels);Own(Full.Lamps,P.Lamps);Posts+=P.Posts.Num();Panels+=P.Panels.Num();Lamps+=P.Lamps.Num();A=B;
    }
    if(Posts!=Full.Posts.Num()||Panels!=Full.Panels.Num()||Lamps!=Full.Lamps.Num()){Error=TEXT("Road fence section ownership mismatch.");return false;}
    Out=MoveTemp(Result);Error=FString::Printf(TEXT("%d exact road sections, shared seam rows and unique fence ownership."),Out.Num());return true;
}

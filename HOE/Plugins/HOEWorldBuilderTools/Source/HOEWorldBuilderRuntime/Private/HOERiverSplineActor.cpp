#include "HOERiverSplineActor.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/World.h"
#include "LandscapeProxy.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"

namespace
{
constexpr int32 WaterColumns=5;
constexpr int32 ChannelColumns=11;

bool Finite(double V,double Min,double Max)
{
    return FMath::IsFinite(V)&&V>=Min&&V<=Max;
}
double CrossXY(const FVector& A,const FVector& B,const FVector& C)
{
    const FVector AB=B-A,AC=C-A;
    return AB.X*AC.Y-AB.Y*AC.X;
}
struct FBoundaryEdge
{
    FVector A,B;
    double MinX,MaxX,MinY,MaxY;
    FBoundaryEdge(const FVector& InA,const FVector& InB):A(InA),B(InB),
        MinX(FMath::Min(A.X,B.X)),MaxX(FMath::Max(A.X,B.X)),MinY(FMath::Min(A.Y,B.Y)),MaxY(FMath::Max(A.Y,B.Y)){}
};
bool EdgeIntersects(const FBoundaryEdge& L,const FBoundaryEdge& R)
{
    constexpr double Eps=.01;
    if(L.MinX>R.MaxX+Eps||R.MinX>L.MaxX+Eps||L.MinY>R.MaxY+Eps||R.MinY>L.MaxY+Eps)return false;
    const auto Sign=[](double V){return V>1.e-5?1:V<-1.e-5?-1:0;};
    const int32 A=Sign(CrossXY(L.A,L.B,R.A)),B=Sign(CrossXY(L.A,L.B,R.B));
    const int32 C=Sign(CrossXY(R.A,R.B,L.A)),D=Sign(CrossXY(R.A,R.B,L.B));
    const auto On=[](const FBoundaryEdge& E,const FVector& P){return P.X>=E.MinX-.01&&P.X<=E.MaxX+.01&&P.Y>=E.MinY-.01&&P.Y<=E.MaxY+.01;};
    if(A*B<0&&C*D<0)return true;
    return (A==0&&On(L,R.A))||(B==0&&On(L,R.B))||(C==0&&On(R,L.A))||(D==0&&On(R,L.B));
}
bool ValidateBoundary(const TArray<FVector>& Left,const TArray<FVector>& Right,FString& Error)
{
    // One polygon: left downstream, last cap, right upstream, first cap.
    TArray<FVector> Loop=Left;
    for(int32 I=Right.Num()-1;I>=0;--I)Loop.Add(Right[I]);
    TArray<FBoundaryEdge> Edges;Edges.Reserve(Loop.Num());
    for(int32 I=0;I<Loop.Num();++I)Edges.Emplace(Loop[I],Loop[(I+1)%Loop.Num()]);
    for(int32 I=0;I<Edges.Num();++I)
        for(int32 J=I+2;J<Edges.Num();++J)
        {
            if(I==0&&J==Edges.Num()-1)continue; // shared corner
            if(EdgeIntersects(Edges[I],Edges[J]))
            {
                Error=FString::Printf(TEXT("Channel boundary self-overlap at edges %d/%d; widen the bend or narrow the channel."),I,J);
                return false;
            }
        }
    return true;
}
struct FRiverGrid
{
    int32 Rows=0,Cols=0;
    TArray<FVector> Vertices,Normals,Tangents;
    TArray<FVector2D> UV0,UV1;
    TArray<FLinearColor> Colors;
    int32 At(int32 R,int32 C)const{return R*Cols+C;}
    void Reserve(int32 R,int32 C)
    {
        Rows=R;Cols=C;const int32 Count=R*C;
        Vertices.Reserve(Count);UV0.Reserve(Count);UV1.Reserve(Count);Colors.Reserve(Count);
    }
    void Add(const FVector& V,double U,double Across,const FLinearColor& Color,float SpeedUV,float Depth)
    {
        Vertices.Add(V);UV0.Emplace(U,Across);UV1.Emplace(SpeedUV,Depth);Colors.Add(Color);
    }
    bool Finish(bool bReverse,FString& Error)
    {
        for(int32 R=1;R<Rows;++R)
            for(int32 C=1;C<Cols;++C)
            {
                const FVector& A=Vertices[At(R-1,C-1)],&B=Vertices[At(R-1,C)];
                const FVector& D=Vertices[At(R,C-1)],&E=Vertices[At(R,C)];
                // The horizontal quad must retain orientation on both triangles, including inner bend.
                if(CrossXY(A,D,B)<=.0001||CrossXY(D,E,B)<=.0001)
                {
                    Error=FString::Printf(TEXT("Folded channel at station %d / column %d; increase bend radius."),R,C);
                    return false;
                }
            }
        Normals.SetNumUninitialized(Vertices.Num());Tangents.SetNumUninitialized(Vertices.Num());
        for(int32 R=0;R<Rows;++R)
            for(int32 C=0;C<Cols;++C)
            {
                const FVector U=(Vertices[At(FMath::Min(R+1,Rows-1),C)]-Vertices[At(FMath::Max(R-1,0),C)]).GetSafeNormal();
                const FVector V=(Vertices[At(R,FMath::Min(C+1,Cols-1))]-Vertices[At(R,FMath::Max(C-1,0))]).GetSafeNormal();
                const FVector N=FVector::CrossProduct(U,V).GetSafeNormal();
                if(N.IsNearlyZero()||N.Z<=0.||U.IsNearlyZero())
                {
                    Error=FString::Printf(TEXT("Invalid surface frame at station %d / column %d."),R,C);
                    return false;
                }
                Normals[At(R,C)]=N;Tangents[At(R,C)]=(bReverse?-1.:1.)*U;
            }
        return true;
    }
    FHOERiverMeshSection Extract(int32 First,int32 Last)const
    {
        FHOERiverMeshSection Out;const int32 N=Last-First+1;
        const int32 Count=N*Rows;
        Out.Vertices.Reserve(Count);Out.Normals.Reserve(Count);Out.Tangents.Reserve(Count);
        Out.UV0.Reserve(Count);Out.UV1.Reserve(Count);Out.Colors.Reserve(Count);
        Out.Triangles.Reserve((Rows-1)*(N-1)*6);
        for(int32 R=0;R<Rows;++R)
            for(int32 C=First;C<=Last;++C)
            {
                const int32 I=At(R,C);Out.Vertices.Add(Vertices[I]);Out.Normals.Add(Normals[I]);Out.Tangents.Add(Tangents[I]);
                Out.UV0.Add(UV0[I]);Out.UV1.Add(UV1[I]);Out.Colors.Add(Colors[I]);
            }
        for(int32 R=0;R+1<Rows;++R)
            for(int32 C=0;C+1<N;++C)
            {
                const int32 A=R*N+C,B=A+1,D=A+N,E=D+1;
                // UE's front side is clockwise as seen from the supplied upward normal.
                Out.Triangles.Append({A,B,D,D,B,E});
            }
        return Out;
    }
};
UMaterialInterface* MaterialOr(UMaterialInterface* Assigned,const TCHAR* Preferred,const TCHAR* Fallback)
{
    if(IsValid(Assigned))return Assigned;
    if(Preferred)if(auto* M=LoadObject<UMaterialInterface>(nullptr,Preferred,nullptr,LOAD_NoWarn|LOAD_Quiet))return M;
    if(Fallback)if(auto* M=LoadObject<UMaterialInterface>(nullptr,Fallback,nullptr,LOAD_NoWarn|LOAD_Quiet))return M;
    return UMaterial::GetDefaultMaterial(MD_Surface);
}
void InstallSections(UProceduralMeshComponent* Component,const TArray<FHOERiverMeshSection>& Sections,
    const TArray<UMaterialInterface*>& Materials,bool bCollision,bool bReverse)
{
    for(int32 I=0;I<Sections.Num();++I)
    {
        const auto& S=Sections[I];
        TArray<FProcMeshTangent> T;T.Reserve(S.Tangents.Num());
        for(const FVector& V:S.Tangents)T.Emplace(V,bReverse);
        const TArray<FVector2D> Empty;
        Component->CreateMeshSection_LinearColor(I,S.Vertices,S.Triangles,S.Normals,S.UV0,S.UV1,Empty,Empty,S.Colors,T,bCollision,false);
        Component->SetMaterial(I,Materials[I]);
    }
}
}

FHOERiverProfile FHOERiverProfile::ForPreset(EHOERiverPreset Preset)
{
    FHOERiverProfile P;
    if(Preset==EHOERiverPreset::MountainTorrent)
    {
        P.WaterWidthCm=350.f;P.DepthCm=70.f;P.ShallowFraction=.16f;
        P.BankWidthCm=100.f;P.BankRiseCm=60.f;P.FlowSpeedCmPerSecond=220.f;
        P.MaxDownhillGradePct=40.f;P.RapidGradePct=7.f;P.SampleStepCm=60.f;P.UVTileCm=300.f;
    }
    else if(Preset==EHOERiverPreset::WideRiver)
    {
        P.WaterWidthCm=1400.f;P.DepthCm=220.f;P.ShallowFraction=.20f;
        P.BankWidthCm=200.f;P.BankRiseCm=65.f;P.FlowSpeedCmPerSecond=65.f;
        P.MaxDownhillGradePct=3.f;P.RapidGradePct=2.f;P.SampleStepCm=125.f;P.UVTileCm=500.f;
    }
    return P;
}
bool FHOERiverSplineMath::ValidateProfile(const FHOERiverProfile& P,FString& Error)
{
    Error.Reset();
    if(P.bNaturalBed&&(!Finite(P.NaturalBankVariation,0.,.250001)||!Finite(P.NaturalBedRelief,0.,.300001)||
        !Finite(P.NaturalCrestFitLimitCm,0.,100.)||!Finite(P.NaturalCrestClearanceCm,0.,5.)))
    {Error=TEXT("Invalid bounded natural bed, bank or crest fit profile.");return false;}
    if(!Finite(P.WaterWidthCm,100.,10000.)||!Finite(P.DepthCm,10.,1500.)||
        !Finite(P.ShallowFraction,.05-.000001,.4+.000001)||!Finite(P.BankWidthCm,20.,3000.)||!Finite(P.BankRiseCm,0.,1000.)||
        !Finite(P.FlowSpeedCmPerSecond,0.,1200.)||!Finite(P.MaxDownhillGradePct,.1-.000001,100.)||
        !Finite(P.RapidGradePct,.1-.000001,P.MaxDownhillGradePct)||!Finite(P.SampleStepCm,25.,500.)||
        !Finite(P.UVTileCm,25.,2000.))
    {
        Error=TEXT("Invalid river profile: width 1-100m; depth 0.1-15m; shallow fraction 0.05-0.4 per side; valid flow, grade and sampling limits required.");
        return false;
    }
    return true;
}
bool FHOERiverSplineMath::Build(const TArray<FHOERiverStation>& S,const FHOERiverProfile& P,bool bReverse,float UVOrigin,
    FHOERiverPlan& Out,FString& Error)
{
    if(!ValidateProfile(P,Error))return false;
    if(S.Num()<2||S.Num()>MaxStations||!Finite(UVOrigin,-1.e8,1.e8))
    {
        Error=TEXT("River requires 2-2001 samples and finite cumulative UV origin. Split a longer route or increase sample step.");
        return false;
    }
    const double L=S.Last().DistanceCm-S[0].DistanceCm;
    if(!Finite(L,100.,1.e7)||!FMath::IsNearlyZero(S[0].DistanceCm,.001))
    {
        Error=TEXT("River must start at distance zero and be at least one meter long.");return false;
    }
    FHOERiverPlan Plan;Plan.LengthCm=float(L);Plan.SampleCount=S.Num();Plan.MinWaterWidthCm=MAX_flt;
    TArray<FVector> Directions;Directions.Reserve(S.Num());
    TArray<float> GradeAt;GradeAt.Init(0.f,S.Num());
    const double Sign=bReverse?-1.:1.;
    for(int32 I=0;I<S.Num();++I)
    {
        const auto& A=S[I];
        // Width and depth may vary naturally, but a collapsed or huge cross section is not valid.
        const double Width=P.WaterWidthCm*A.WidthScale,Depth=P.DepthCm*A.DepthScale;
        if(A.Center.ContainsNaN()||A.Forward.ContainsNaN()||!Finite(A.DistanceCm,0.,L+.001)||
            !Finite(A.WidthScale,.2-.000001,5.)||!Finite(A.DepthScale,.1-.000001,5.)||
            !Finite(Width,50.,20000.)||!Finite(Depth,5.,3000.))
        {Error=FString::Printf(TEXT("Invalid point scale or nonfinite station %d (%.2fm)."),I,A.DistanceCm*.01);return false;}
        const FVector H(A.Forward.X,A.Forward.Y,0.);
        const double Horizontal=H.Length();
        if(Horizontal<.0001)
        {Error=FString::Printf(TEXT("Vertical or zero tangent at station %d (%.2fm)."),I,A.DistanceCm*.01);return false;}
        const double TangentDown=-Sign*100.*A.Forward.Z/Horizontal;
        if(!Finite(TangentDown,-UphillTolerancePercent-.0001,P.MaxDownhillGradePct+.0001))
        {
            Error=FString::Printf(TEXT("Flow slope %.2f%% at station %d / %.2fm outside [-%.2f,%.2f]%% (positive downhill)."),
                TangentDown,I,A.DistanceCm*.01,UphillTolerancePercent,P.MaxDownhillGradePct);return false;
        }
        Directions.Add(H/Horizontal);
        if(!P.bNaturalBed){Plan.MinWaterWidthCm=FMath::Min(Plan.MinWaterWidthCm,float(Width));Plan.MaxWaterWidthCm=FMath::Max(Plan.MaxWaterWidthCm,float(Width));}
        Plan.MaxAbsGradePct=FMath::Max(Plan.MaxAbsGradePct,float(FMath::Abs(TangentDown)));
        GradeAt[I]=FMath::Max(GradeAt[I],float(TangentDown));
        if(I==0)continue;
        const FVector D=A.Center-S[I-1].Center;
        const double Run=FVector(D.X,D.Y,0.).Length();
        if(Run<.01||A.DistanceCm<=S[I-1].DistanceCm+.0001)
        {Error=FString::Printf(TEXT("Coincident or unordered stations %d/%d."),I-1,I);return false;}
        const double Down=-Sign*100.*D.Z/Run;
        if(!Finite(Down,-UphillTolerancePercent-.0001,P.MaxDownhillGradePct+.0001))
        {
            Error=FString::Printf(TEXT("Flow slope %.2f%% on %.2f-%.2fm outside [-%.2f,%.2f]%% (positive downhill)."),
                Down,S[I-1].DistanceCm*.01,A.DistanceCm*.01,UphillTolerancePercent,P.MaxDownhillGradePct);return false;
        }
        const FVector Chord(D.X/Run,D.Y/Run,0.);
        if(FVector::DotProduct(Chord,Directions[I-1])<=.05||FVector::DotProduct(Chord,Directions[I])<=.05)
        {Error=FString::Printf(TEXT("Reversed/cusped tangent at station %d (%.2fm)."),I,A.DistanceCm*.01);return false;}
        Plan.MaxAbsGradePct=FMath::Max(Plan.MaxAbsGradePct,float(FMath::Abs(Down)));
        GradeAt[I]=FMath::Max(GradeAt[I],float(Down));GradeAt[I-1]=FMath::Max(GradeAt[I-1],float(Down));
        if(Down>=P.RapidGradePct)++Plan.RapidIntervals;
    }
    FRiverGrid Water,Channel;
    constexpr int32 NaturalColumns=23,NaturalBedStart=3,NaturalBedEnd=19;
    Water.Reserve(S.Num(),WaterColumns);Channel.Reserve(S.Num(),P.bNaturalBed?NaturalColumns:ChannelColumns);
    Plan.BedCenters.Reserve(S.Num());Plan.LeftBankEdges.Reserve(S.Num());Plan.RightBankEdges.Reserve(S.Num());
    for(int32 I=0;I<S.Num();++I)
    {
        const auto& A=S[I];const FVector Side=FVector::CrossProduct(FVector::UpVector,Directions[I]);
        const double Half=.5*P.WaterWidthCm*A.WidthScale,Depth=P.DepthCm*A.DepthScale;
        const double Inner=Half-P.ShallowFraction*2.*Half,Bottom=Inner*.55,Bank=P.BankWidthCm*A.WidthScale;
        const double Outer=Half+Bank,Rise=P.BankRiseCm;
        const double Along=(UVOrigin+(bReverse?L-A.DistanceCm:A.DistanceCm))/P.UVTileCm;
        const float Rapid=FMath::Clamp(GradeAt[I]/P.RapidGradePct,0.f,1.f);
        const float SpeedUV=P.FlowSpeedCmPerSecond/P.UVTileCm;
        const auto Add=[&](FRiverGrid& G,double Across,double Height,float RelativeDepth)
        {
            // R relative depth, G rapid/slope influence, B normalized flow, UV1.x tile widths/sec; UV1.y depth cm.
            const FLinearColor Color(RelativeDepth,Rapid,FMath::Clamp(P.FlowSpeedCmPerSecond/1200.f,0.f,1.f),1.f);
            G.Add(A.Center+Side*Across+FVector(0,0,Height),Along,Across/P.UVTileCm,Color,SpeedUV,float(Depth*RelativeDepth));
        };
        if(P.bNaturalBed)
        {
            // Absolute authored station, not section-local or random per row; the same source seed is reproducible.
            const double M=(double(UVOrigin)+A.DistanceCm)*.01;
            const double Seed=double(P.NaturalSeed)*.01371;
            const auto Signal=[&](double X,double Shift)
            {return .6*FMath::Sin(X*.43+Seed+Shift)+.4*FMath::Sin(X*.91-Seed*.7+Shift*1.6);};
            const double LH=Half*(1.+P.NaturalBankVariation*Signal(M,.2));
            const double RH=Half*(1.+P.NaturalBankVariation*Signal(M,2.1));
            if(!Finite(LH+RH,50.,20000.)){Error=TEXT("Natural river width outside limits.");return false;}
            Plan.MinWaterWidthCm=FMath::Min(Plan.MinWaterWidthCm,float(LH+RH));Plan.MaxWaterWidthCm=FMath::Max(Plan.MaxWaterWidthCm,float(LH+RH));
            const double LI=LH*(1.-2.*P.ShallowFraction),RI=RH*(1.-2.*P.ShallowFraction);
            const double LB=Bank*(1.+P.NaturalBankVariation*Signal(M,3.8));
            const double RB=Bank*(1.+P.NaturalBankVariation*Signal(M,5.1));
            const double LOuter=-LH-LB,ROuter=RH+RB;
            const double LR=Rise*(1.+.45*P.NaturalBankVariation*Signal(M,1.4));
            const double RR=Rise*(1.+.45*P.NaturalBankVariation*Signal(M,4.4));
            const double LTop=A.bHasNaturalCrestFit?A.LeftCrestZ-A.Center.Z:LR;
            const double RTop=A.bHasNaturalCrestFit?A.RightCrestZ-A.Center.Z:RR;
            if(!Finite(LTop,0.,1000.)||!Finite(RTop,0.,1000.)||
               (A.bHasNaturalCrestFit&&(FMath::Abs(LTop-LR)>P.NaturalCrestFitLimitCm+.001||FMath::Abs(RTop-RR)>P.NaturalCrestFitLimitCm+.001)))
            {Error=FString::Printf(TEXT("Natural bank crest fit outside safe rise/clearance at station %d."),I);return false;}
            const double Thalweg=.16*Signal(M,2.9);
            const auto BedDepth=[&](double Across)
            {
                const double U=Across<0.?Across/LH:Across/RH;
                // Rounded baseline with a shifting thalweg; exact zero at either waterline.
                const double V=U<Thalweg?(U-Thalweg)/(1.+Thalweg):(U-Thalweg)/(1.-Thalweg);
                const double Shape=FMath::Pow(FMath::Clamp(1.-V*V,0.,1.),1.35);
                const double Relief=.55*FMath::Sin(M*.82+U*3.1+Seed)+.30*FMath::Sin(M*1.69-U*5.7-Seed)+.15*FMath::Sin(M*3.31+U*9.1+Seed*.3);
                return Depth*Shape*(1.+P.NaturalBedRelief*Relief);
            };
            const float NativeSpeed=P.FlowSpeedCmPerSecond*(.26f+.74f*Rapid);
            const auto NaturalAdd=[&](FRiverGrid& G,double Across,double Height,double ActualDepth)
            {
                const float R=float(FMath::Clamp(ActualDepth/Depth,0.,1.));
                const FLinearColor Color(R,Rapid,FMath::Clamp(NativeSpeed/1200.f,0.f,1.f),1.f);
                G.Add(A.Center+Side*Across+FVector(0,0,Height),Along,Across/P.UVTileCm,Color,NativeSpeed/P.UVTileCm,float(ActualDepth));
            };
            for(double Cross:{-LH,-LI,0.,RI,RH})NaturalAdd(Water,Cross,0.,BedDepth(Cross));
            NaturalAdd(Channel,LOuter,LTop,0.);
            NaturalAdd(Channel,-LH-.4*LB,.55*LTop,0.);
            NaturalAdd(Channel,-LH,0.,0.);
            // 17 stable rows across the rounded bed, including exact center and shallow inner join.
            for(int32 C=0;C<=16;++C)
            {
                const double Cross=C<=8?FMath::Lerp(-LI,0.,double(C)/8.):FMath::Lerp(0.,RI,double(C-8)/8.);
                const double D=BedDepth(Cross);NaturalAdd(Channel,Cross,-D,D);
            }
            NaturalAdd(Channel,RH,0.,0.);
            NaturalAdd(Channel,RH+.4*RB,.55*RTop,0.);
            NaturalAdd(Channel,ROuter,RTop,0.);
            Plan.BedCenters.Add(Channel.Vertices[Channel.At(I,11)]);
            Plan.LeftBankEdges.Add(Channel.Vertices[Channel.At(I,0)]);
            Plan.RightBankEdges.Add(Channel.Vertices[Channel.At(I,NaturalColumns-1)]);
            continue;
        }
        Add(Water,-Half,0.,0.f);Add(Water,-Inner,0.,.35f);Add(Water,0.,0.,1.f);
        Add(Water,Inner,0.,.35f);Add(Water,Half,0.,0.f);
        Add(Channel,-Outer,Rise,0.f);Add(Channel,-Half-.4*Bank,.6*Rise,0.f);Add(Channel,-Half,0.,0.f);
        Add(Channel,-Inner,-.35*Depth,.35f);Add(Channel,-Bottom,-Depth,1.f);Add(Channel,0.,-Depth,1.f);
        Add(Channel,Bottom,-Depth,1.f);Add(Channel,Inner,-.35*Depth,.35f);Add(Channel,Half,0.,0.f);
        Add(Channel,Half+.4*Bank,.6*Rise,0.f);Add(Channel,Outer,Rise,0.f);
        Plan.BedCenters.Add(Channel.Vertices[Channel.At(I,5)]);
        Plan.LeftBankEdges.Add(Channel.Vertices[Channel.At(I,0)]);
        Plan.RightBankEdges.Add(Channel.Vertices[Channel.At(I,10)]);
    }
    if(!Water.Finish(bReverse,Error)||!Channel.Finish(bReverse,Error)||
       !ValidateBoundary(Plan.LeftBankEdges,Plan.RightBankEdges,Error))return false;
    Plan.WaterSections.Add(Water.Extract(1,3));Plan.WaterSections.Add(Water.Extract(0,1));Plan.WaterSections.Add(Water.Extract(3,4));
    if(P.bNaturalBed)
    {
        Plan.ChannelSections.Add(Channel.Extract(NaturalBedStart,NaturalBedEnd));Plan.ChannelSections.Add(Channel.Extract(2,NaturalBedStart));Plan.ChannelSections.Add(Channel.Extract(NaturalBedEnd,20));
        Plan.ChannelSections.Add(Channel.Extract(0,2));Plan.ChannelSections.Add(Channel.Extract(20,22));
    }
    else
    {
        Plan.ChannelSections.Add(Channel.Extract(3,7));Plan.ChannelSections.Add(Channel.Extract(2,3));Plan.ChannelSections.Add(Channel.Extract(7,8));
        Plan.ChannelSections.Add(Channel.Extract(0,2));Plan.ChannelSections.Add(Channel.Extract(8,10));
    }
    Out=MoveTemp(Plan);
    Error=FString::Printf(TEXT("River %.1fm, %d stations; width %.2f-%.2fm; grade <= %.2f%%, %d rapid intervals. No terrain changed."),
        Out.LengthCm*.01,Out.SampleCount,Out.MinWaterWidthCm*.01,Out.MaxWaterWidthCm*.01,Out.MaxAbsGradePct,Out.RapidIntervals);
    return true;
}

AHOERiverSplineActor::AHOERiverSplineActor()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RiverRoot")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
    PathSpline=CreateDefaultSubobject<USplineComponent>(TEXT("RiverSpline"));
    PathSpline->SetupAttachment(GetRootComponent());PathSpline->SetMobility(EComponentMobility::Static);
    PathSpline->ClearSplinePoints(false);
    PathSpline->AddSplinePoint(FVector::ZeroVector,ESplineCoordinateSpace::Local,false);
    PathSpline->AddSplinePoint(FVector(1600,0,-24),ESplineCoordinateSpace::Local,false);
    PathSpline->SetSplinePointType(0,ESplinePointType::Curve,false);PathSpline->SetSplinePointType(1,ESplinePointType::Curve,false);
    PathSpline->SetClosedLoop(false,false);PathSpline->UpdateSpline();
    WaterMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("WaterSurface"));
    WaterMesh->SetupAttachment(GetRootComponent());WaterMesh->SetMobility(EComponentMobility::Static);
    WaterMesh->SetCollisionProfileName(TEXT("NoCollision"));WaterMesh->SetGenerateOverlapEvents(false);
    WaterMesh->SetCanEverAffectNavigation(false);WaterMesh->SetCastShadow(false);
    ChannelMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("BedAndBanks"));
    ChannelMesh->SetupAttachment(GetRootComponent());ChannelMesh->SetMobility(EComponentMobility::Static);
    ChannelMesh->SetCollisionProfileName(TEXT("BlockAll"));ChannelMesh->SetGenerateOverlapEvents(false);
    ChannelMesh->bUseComplexAsSimpleCollision=true;ChannelMesh->bUseAsyncCooking=false;
    PrimaryActorTick.bCanEverTick=false;SetReplicates(false);
}
bool AHOERiverSplineActor::BuildPlan(FHOERiverPlan& Plan,TArray<FHOERiverStation>& S,FString& Error)const
{
    if(!FHOERiverSplineMath::ValidateProfile(Profile,Error))return false;
    if(!IsValid(PathSpline)||PathSpline->IsClosedLoop()||PathSpline->GetNumberOfSplinePoints()<2||
        !GetActorScale3D().Equals(FVector::OneVector,.001)||
        !PathSpline->GetComponentScale().Equals(FVector::OneVector,.001)||
        !GetActorUpVector().Equals(FVector::UpVector,.001))
    {
        Error=TEXT("Use an open spline, unit actor/component scale and upright actor. Point Scale Y/Z varies width/depth.");return false;
    }
    const int32 Points=PathSpline->GetNumberOfSplinePoints();
    if(Points>FHOERiverSplineMath::MaxStations)
    {Error=TEXT("Too many river control points.");return false;}
    const float Total=PathSpline->GetSplineLength();
    if(!Finite(Total,100.,1.e7))
    {Error=TEXT("Invalid spline length; river route must be >= 1m.");return false;}
    const auto Add=[&](float D)
    {
        FHOERiverStation& A=S.AddDefaulted_GetRef();A.DistanceCm=D;
        A.Center=GetActorTransform().InverseTransformPosition(PathSpline->GetLocationAtDistanceAlongSpline(D,ESplineCoordinateSpace::World));
        A.Forward=GetActorTransform().InverseTransformVectorNoScale(PathSpline->GetDirectionAtDistanceAlongSpline(D,ESplineCoordinateSpace::World));
        const FVector Scale=PathSpline->GetScaleAtDistanceAlongSpline(D);A.WidthScale=float(Scale.Y);A.DepthScale=float(Scale.Z);
    };
    S.Reset();Add(0.f);
    for(int32 I=1;I<Points;++I)
    {
        const float Start=PathSpline->GetDistanceAlongSplineAtSplinePoint(I-1);
        const float End=I==Points-1?Total:PathSpline->GetDistanceAlongSplineAtSplinePoint(I);
        const double Span=double(End)-double(Start);
        if(!Finite(Span,.05,1.e7))
        {Error=FString::Printf(TEXT("Coincident river control points %d/%d."),I-1,I);return false;}
        const double Requested=FMath::CeilToDouble(Span/Profile.SampleStepCm);
        if(!Finite(Requested,1.,FHOERiverSplineMath::MaxStations)||S.Num()+int32(Requested)>FHOERiverSplineMath::MaxStations)
        {Error=TEXT("River exceeds 2000 sampled intervals; increase step or split into separate actors.");return false;}
        const int32 Count=int32(Requested);
        for(int32 J=1;J<=Count;++J)Add(J==Count?End:Start+float(Span*J/Count));
    }
    if(!Profile.bNaturalBed||!Profile.bFitNaturalBankCrests)
        return FHOERiverSplineMath::Build(S,Profile,bReverseFlow,UVOriginCm,Plan,Error);
    FHOERiverPlan Initial;
    if(!GetWorld()||!FHOERiverSplineMath::Build(S,Profile,bReverseFlow,UVOriginCm,Initial,Error))return false;
    const auto ReadCrest=[&](const FVector& Local,double& LocalZ)
    {
        const FVector P=GetActorTransform().TransformPosition(Local);
        FCollisionQueryParams Q(SCENE_QUERY_STAT(HOENaturalRiverCrestFit),false,this);
        for(int32 Attempt=0;Attempt<32;++Attempt)
        {
            FHitResult H;
            if(!GetWorld()->LineTraceSingleByChannel(H,P+FVector(0,0,10000),P-FVector(0,0,10000),ECC_Visibility,Q)||!H.bBlockingHit)break;
            AActor* Hit=H.GetActor();if(!IsValid(Hit))break;
            if(Hit->IsA<ALandscapeProxy>())
            {
                LocalZ=GetActorTransform().InverseTransformPosition(H.ImpactPoint+FVector(0,0,Profile.NaturalCrestClearanceCm)).Z;
                return true;
            }
            Q.AddIgnoredActor(Hit);
        }
        return false;
    };
    for(int32 I=0;I<S.Num();++I)
    {
        auto& A=S[I];
        if(!ReadCrest(Initial.LeftBankEdges[I],A.LeftCrestZ)||!ReadCrest(Initial.RightBankEdges[I],A.RightCrestZ))
        {Error=FString::Printf(TEXT("Missing Landscape natural bank crest at station %d; no geometry changed."),I);return false;}
        A.bHasNaturalCrestFit=true;
    }
    return FHOERiverSplineMath::Build(S,Profile,bReverseFlow,UVOriginCm,Plan,Error);
}
bool AHOERiverSplineActor::Generate()
{
    if(IsTemplate()||!GetWorld()||!IsValid(WaterMesh)||!IsValid(ChannelMesh))return false;
    FHOERiverPlan Plan;TArray<FHOERiverStation> S;FString Status;
    if(!BuildPlan(Plan,S,Status))
    {
        bLastBuildValid=false;GenerationStatus=Status+TEXT(" Last valid geometry retained.");
        return false;
    }
    auto* W=MaterialOr(WaterMaterial,TEXT("/Game/HOE/Art/Environment/Forgebox/RiverPrototype/M_Forgebox_River_Water.M_Forgebox_River_Water"),
        TEXT("/Game/HOE/World/West/Ashwood/M_W05_River.M_W05_River"));
    auto* Sh=MaterialOr(ShallowMaterial,TEXT("/Game/HOE/Art/Environment/Forgebox/RiverPrototype/M_Forgebox_River_Shallow.M_Forgebox_River_Shallow"),nullptr);
    if(!IsValid(ShallowMaterial)&&Sh==UMaterial::GetDefaultMaterial(MD_Surface))Sh=W;
    auto* Bed=MaterialOr(BedMaterial,TEXT("/Game/HOE/Art/Environment/Forgebox/RiverPrototype/M_Forgebox_River_Bed.M_Forgebox_River_Bed"),
        TEXT("/Game/HOE/Art/Environment/West/Materials/MI_West_WetStone.MI_West_WetStone"));
    auto* Wet=MaterialOr(WetBankMaterial,TEXT("/Game/HOE/Art/Environment/Forgebox/RiverPrototype/M_Forgebox_River_WetBank.M_Forgebox_River_WetBank"),nullptr);
    if(!IsValid(WetBankMaterial)&&Wet==UMaterial::GetDefaultMaterial(MD_Surface))Wet=Bed;
    auto* Bank=MaterialOr(BankMaterial,TEXT("/Game/HOE/Art/Environment/Forgebox/RiverPrototype/M_Forgebox_River_Bank.M_Forgebox_River_Bank"),
        TEXT("/Game/HOE/Art/Environment/West/Materials/MI_West_WetStone.MI_West_WetStone"));
    // Validation is complete before replacing any existing section. Fixed section IDs replace in-place; no accumulated components/sections.
    WaterMesh->SetCollisionProfileName(TEXT("NoCollision"));ChannelMesh->SetCollisionProfileName(bChannelCollision?TEXT("BlockAll"):TEXT("NoCollision"));
    InstallSections(WaterMesh,Plan.WaterSections,{W,Sh,Sh},false,bReverseFlow);
    InstallSections(ChannelMesh,Plan.ChannelSections,{Bed,Wet,Wet,Bank,Bank},bChannelCollision,bReverseFlow);
    bLastBuildValid=true;GenerationStatus=Status;LastValidLengthCm=Plan.LengthCm;
    LastValidMaxGradePct=Plan.MaxAbsGradePct;LastValidMinWidthCm=Plan.MinWaterWidthCm;LastValidMaxWidthCm=Plan.MaxWaterWidthCm;
    LastValidSampleCount=Plan.SampleCount;LastValidRapidIntervals=Plan.RapidIntervals;
    return true;
}
void AHOERiverSplineActor::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);if(bRebuildOnConstruction)Generate();
}
void AHOERiverSplineActor::RebuildRiver()
{
#if WITH_EDITOR
    Modify();if(WaterMesh)WaterMesh->Modify();if(ChannelMesh)ChannelMesh->Modify();
#endif
    Generate();
}
bool AHOERiverSplineActor::ApplyPreset(EHOERiverPreset Preset)
{
#if WITH_EDITOR
    Modify();if(WaterMesh)WaterMesh->Modify();if(ChannelMesh)ChannelMesh->Modify();
#endif
    Profile=FHOERiverProfile::ForPreset(Preset);return Generate();
}

FHOERiverTerrainSurvey AHOERiverSplineActor::SurveyRiverTerrain(float Reach)const
{
    FHOERiverTerrainSurvey R;FHOERiverPlan Plan;TArray<FHOERiverStation> S;FString Error;
    if(!GetWorld()||!Finite(Reach,10.,100000.)||!BuildPlan(Plan,S,Error))
    {R.Status=Error.IsEmpty()?TEXT("Invalid survey reach or world."):Error;return R;}
    R.Stations.Reserve(S.Num());const FCollisionQueryParams Base(SCENE_QUERY_STAT(HOERiverReadOnlySurvey),false,this);
    const auto Read=[&](const FVector& Target,float& Clearance)
    {
        const FVector From=Target+FVector(0,0,Reach),To=Target-FVector(0,0,Reach);
        FCollisionQueryParams Query=Base;
        for(int32 Attempt=0;Attempt<32;++Attempt)
        {
            FHitResult Hit;
            if(!GetWorld()->LineTraceSingleByChannel(Hit,From,To,ECC_Visibility,Query)||!Hit.bBlockingHit)break;
            AActor* A=Hit.GetActor();if(!IsValid(A))break;
            if(A->IsA<ALandscapeProxy>())
            {
                Clearance=float(Target.Z-Hit.ImpactPoint.Z);++R.LandscapeHits;
                R.MaxCutCm=FMath::Max(R.MaxCutCm,-Clearance);R.MaxFillCm=FMath::Max(R.MaxFillCm,Clearance);return true;
            }
            Query.AddIgnoredActor(A);
        }
        ++R.MissingSamples;return false;
    };
    for(int32 I=0;I<S.Num();++I)
    {
        auto& A=R.Stations.AddDefaulted_GetRef();A.DistanceCm=float(S[I].DistanceCm);
        A.BedPosition=GetActorTransform().TransformPosition(Plan.BedCenters[I]);
        A.LeftBankPosition=GetActorTransform().TransformPosition(Plan.LeftBankEdges[I]);
        A.RightBankPosition=GetActorTransform().TransformPosition(Plan.RightBankEdges[I]);
        if(Read(A.BedPosition,A.BedClearanceCm))A.LandscapeMask|=1;
        if(Read(A.LeftBankPosition,A.LeftBankClearanceCm))A.LandscapeMask|=2;
        if(Read(A.RightBankPosition,A.RightBankClearanceCm))A.LandscapeMask|=4;
    }
    R.bValid=true;R.Status=FString::Printf(TEXT("Read-only bed/left/right survey: %d landscape hits, %d missing, cut %.1fcm, fill %.1fcm. No sculpting."),
        R.LandscapeHits,R.MissingSamples,R.MaxCutCm,R.MaxFillCm);
    return R;
}

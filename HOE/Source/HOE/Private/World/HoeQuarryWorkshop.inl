// Post I. Centimetres relative to the interaction point, 1 m above the walkway.
// The front edge stays behind y=-85 cm in hoist space. Keep the centre aisle clear.
namespace
{
void DressSortingBench(AHoeQuarrySorter& Bench)
{
    if (Bench.GetNetMode() == NM_DedicatedServer) return;
    enum Finish { Oak, Larch, Steel, Brass, Rust, Stone, Glass, Copper, Water };
    const TCHAR* Paths[] = {
        TEXT("/Game/HOE/World/West/Zasevye/M_W04_WaterOak"),
        TEXT("/Game/HOE/World/West/Zasevye/M_W04_SmokeLarch"),
        TEXT("/Game/HOE/Art/Kit/Materials/MI_Kit_BlackMetal"),
        TEXT("/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_WornBrass"),
        TEXT("/Game/HOE/Art/Kit/Materials/MI_Kit_PaintRust"),
        TEXT("/Game/HOE/World/West/Zasevye/M_W04_PortDampStone"),
        TEXT("/Game/HOE/World/West/Violet/M_W06_PortGlow1"),
        TEXT("/Game/HOE/World/West/Zasevye/M_W04_PortGreenCopper"),
        TEXT("/Game/HOE/Art/Kit/Materials/MI_Kit_PaintTeal")
    };
    TMap<int32,UInstancedStaticMeshComponent*> Batches;
    auto Piece = [&](Finish Mat, FVector Pos, FVector Size, FRotator Rot = FRotator::ZeroRotator, bool Round = false)
    {
        auto*& Batch = Batches.FindOrAdd(2 * int32(Mat) + int32(Round));
        if (!Batch)
        {
            Batch = NewObject<UInstancedStaticMeshComponent>(&Bench);
            Batch->SetupAttachment(Bench.GetRootComponent());
            Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Batch->SetCanEverAffectNavigation(false);
            Batch->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Round ?
                TEXT("/Engine/BasicShapes/Cylinder.Cylinder") : TEXT("/Engine/BasicShapes/Cube.Cube")));
            if (auto* Material = LoadObject<UMaterialInterface>(nullptr, Paths[Mat]))
                Batch->SetMaterial(0, Material);
            Batch->SetCullDistances(7500, 10000);
            Batch->RegisterComponent();
        }
        Batch->AddInstance(FTransform(Rot,Pos,Size / 100.));
    };
    const FRotator Axle(0,0,90);
    // Iron straps, pegged braces, overlapping shingles and an uphill gutter.
    for (double S : {-1.,1.})
    {
        for (double Y : {-45.,43.})
        {
            Piece(Oak,{S*165,Y,36},{12,12,272});
            Piece(Larch,{S*142,Y,140},{68,10,10},{S*45,0,0});
            for (double Z : {-88.,-12.,124.,163.})
            {
                Piece(Steel,{S*165,Y,Z},{14,14,9});
                Piece(Brass,{S*165,Y+7,Z},{3,3,3},Axle,true);
            }
        }
        Piece(Oak,{0,S*44,166},{362,13,16});
        Piece(Larch,{S*165,0,165},{13,112,12},{0,0,-12});
    }
    for (int32 I=0; I<24; ++I)
        Piece(I%4 ? Larch : Oak,{-184.+16*I,0,184},{15.8,130,6},{0,0,-10});
    Piece(Copper,{0,-62,168},{392,8,7});
    for (int32 I=0; I<6; ++I)
        Piece(I%2 ? Oak : Larch,{0,-43.+16*I,-9},{317,15.7,9});
    for (double X : {-130.,0.,130.})
        for (double Y : {-31.,31.}) Piece(Oak,{X,Y,-56},{13,13,88});
    Piece(Steel,{0,45,-11},{319,4,12});
    for (int32 I=0; I<17; ++I) Piece(Brass,{-152.+19*I,48,-11},{3,3,3},Axle,true);
    // Twin rolls and feed grate, flywheel and steam receiver.
    for (double X : {-101.,-70.})
    {
        Piece(Steel,{X,0,26},{31,31,68},Axle,true);
        Piece(Brass,{X,0,26},{10,10,82},Axle,true);
        for (double Y : {-30.,30.}) Piece(Copper,{X,Y,18},{29,6,47});
        Piece(Larch,{2*X+85,0,58},{5,72,48},{X < -90 ? 24. : -24.,0,0});
    }
    for (int32 I=0; I<10; ++I) Piece(Steel,{-124.+8.5*I,0,78},{3,76,4});
    for (int32 I=0; I<12; ++I)
    {
        const double A = I*UE_DOUBLE_PI/6;
        Piece(Rust,{-101+27*cos(A),44,26+27*sin(A)},{15,6,4},{90+A*180/UE_DOUBLE_PI,0,0});
        if (I%2==0) Piece(Steel,{-101+13*cos(A),44,26+13*sin(A)},{26,4,4},{I*30.,0,0});
    }
    Piece(Brass,{-101,44,26},{12,12,11},Axle,true);
    Piece(Copper,{-143,-15,43},{33,33,94},FRotator::ZeroRotator,true);
    for (double Z : {3.,74.,89.}) Piece(Steel,{-143,-15,Z},{36,36,6},FRotator::ZeroRotator,true);
    Piece(Brass,{-143,-15,111},{7,7,43},FRotator::ZeroRotator,true);
    Piece(Brass,{-121,-15,132},{7,7,46},{90,0,0},true);
    Piece(Brass,{-99,-15,108},{7,7,49},FRotator::ZeroRotator,true);
    // Riffled sluice, settling tray, ore box and hand scales.
    Piece(Water,{17,-17,12},{111,37,4},{-7,0,0});
    for (double Y : {-37.,3.}) Piece(Copper,{17,Y,14},{112,4,17},{-7,0,0});
    for (int32 I=0; I<12; ++I) Piece(Brass,{-35.+9*I,-17,20.-1.1*I},{2,36,4});
    Piece(Copper,{94,-19,1},{43,43,11});
    Piece(Water,{94,-19,7},{39,39,2});
    for (double Y : {8.,40.}) Piece(Larch,{65,Y,6},{66,4,22});
    for (double X : {33.,97.}) Piece(Oak,{X,24,6},{4,32,22});
    FRandomStream Seed(4701);
    for (int32 I=0; I<46; ++I)
        Piece(I%3 ? Rust : Stone,{Seed.FRandRange(40,90),Seed.FRandRange(14,34),Seed.FRandRange(5,18)},
            {11,9,10},{Seed.FRandRange(-40,40),I*43.,24});
    Piece(Brass,{130,12,22},{6,6,54},FRotator::ZeroRotator,true);
    Piece(Brass,{130,12,48},{54,4,4});
    for (double X : {109.,151.})
    {
        Piece(Steel,{X,12,36},{1,1,24});
        Piece(Copper,{X,12,24},{22,22,4},FRotator::ZeroRotator,true);
    }
    // Warm caged lamps at the sorting table and the original upper lever.
    for (FVector P : {FVector(0,38,116), FVector(-378,326,128)})
    {
        Piece(Steel,P+FVector(0,0,31),{3,3,44});
        Piece(Glass,P,{17,17,27},FRotator::ZeroRotator,true);
        for (double S : {-1.,1.})
        {
            Piece(Brass,P+FVector(0,0,S*14),{23,23,4},FRotator::ZeroRotator,true);
            for (double V : {-1.,1.}) Piece(Steel,P+FVector(8*S,8*V,0),{2,2,27});
        }
        auto* Light = NewObject<UPointLightComponent>(&Bench);
        Light->SetupAttachment(Bench.GetRootComponent());
        Light->SetRelativeLocation(P+FVector(0,0,-20));
        Light->SetLightColor(FLinearColor(1,.45f,.13f));
        Light->SetIntensity(340.f);
        Light->SetAttenuationRadius(345.f);
        Light->SetCastShadows(false);
        Light->RegisterComponent();
    }
}
}

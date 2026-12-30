#if WITH_DEV_AUTOMATION_TESTS
#include "HOEDistrictBlockActor.h"
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEDistrictPackTest,"HOE.Forgebox.District.WholeHouseFrontage",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEDistrictPackTest::RunTest(const FString& Parameters)
{
    FHOEDistrictHouse A,B;A.LocalMin=FVector(-400,-350,0);A.LocalMax=FVector(400,350,800);B=A;B.LocalMin.X=-550;B.LocalMax.X=550;B.bFrontPositiveY=true;
    FHOEDistrictSettings S;const TArray<FVector> P={FVector(0,0,0),FVector(12000,0,0),FVector(12000,10000,0)};const TArray<FHOEDistrictHouse> Catalog={A,B};
    FHOEDistrictFootprint Block;Block.Center=FVector2D(5600,1500);Block.HalfSize=FVector2D(500,600);Block.YawDegrees=31.;
    TArray<FHOEDistrictLot> Out,Again;FString Error;
    if(!TestTrue(TEXT("Valid whole-house plan"),FHOEDistrictMath::Pack(P,Catalog,S,{Block},Out,Error))) {AddError(Error);return false;}
    TestTrue(TEXT("Repeat deterministic plan"),FHOEDistrictMath::Pack(P,Catalog,S,{Block},Again,Error));TestEqual(TEXT("Repeat count"),Out.Num(),Again.Num());
    bool Left=false,Right=false,Corner=false;
    for(int32 I=0;I<Out.Num();++I){const auto& L=Out[I];Left|=L.Side==-1;Right|=L.Side==1;Corner|=L.SegmentIndex==1;TestTrue(TEXT("Unit scale"),L.Transform.GetScale3D().Equals(FVector::OneVector));TestTrue(TEXT("Exact repeat transform"),Again.IsValidIndex(I)&&Again[I].Transform.Equals(L.Transform,.001));TestFalse(TEXT("Protected footprint untouched"),FHOEDistrictMath::Overlap(L.House,Block));TestFalse(TEXT("Protected court untouched"),FHOEDistrictMath::Overlap(L.Courtyard,Block));for(int32 J=0;J<I;++J)for(const auto& P0:{L.House,L.Courtyard,L.Entry})for(const auto& P1:{Out[J].House,Out[J].Courtyard,Out[J].Entry})TestFalse(TEXT("Oriented owned footprints do not overlap"),FHOEDistrictMath::Overlap(P0,P1));}
    TestTrue(TEXT("Both sides used"),Left&&Right);TestTrue(TEXT("Second corner segment used"),Corner);
    // First orthogonal frontage corner break and actual periodic 3.1m passage reserve.
    FHOEDistrictFootprint Passage;Passage.Center=FVector2D(4500,0);Passage.HalfSize=FVector2D(155,3000);
    for(const auto& L:Out){TestFalse(TEXT("No building blocking passage"),FHOEDistrictMath::Overlap(L.House,Passage));TestFalse(TEXT("No courtyard blocking passage"),FHOEDistrictMath::Overlap(L.Courtyard,Passage));}
    TArray<FHOEDistrictLot> Reject;TestFalse(TEXT("Steep path rejected"),FHOEDistrictMath::Pack({FVector(0,0,0),FVector(10000,0,3000)},Catalog,S,{},Reject,Error));TestTrue(TEXT("No partial steep output"),Reject.IsEmpty());
    TestFalse(TEXT("Too short frontage rejected without shrinking house"),FHOEDistrictMath::Pack({FVector(0,0,0),FVector(1500,0,0)},Catalog,S,{},Reject,Error));
    return true;
}
#endif

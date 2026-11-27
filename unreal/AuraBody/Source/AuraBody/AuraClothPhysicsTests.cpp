#if WITH_DEV_AUTOMATION_TESTS
#include "AuraClothPhysics.h"
#include "Misc/AutomationTest.h"

static TArray<FVector> ClothFixture()
{
    TArray<FVector> Result;
    for (int32 Y = 0; Y < FAuraClothPhysics::Rows; ++Y)
    for (int32 X = 0; X < FAuraClothPhysics::Columns; ++X)
    {
        const float V = float(Y)/(FAuraClothPhysics::Rows-1);
        Result.Add(FVector(-10+20.f*X/(FAuraClothPhysics::Columns-1), 14*V, 100-60*V));
    }
    return Result;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraClothDynamicsTest,"Aura.Wardrobe.ClothDynamics",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FAuraClothDynamicsTest::RunTest(const FString& Parameters)
{
    const auto Guide = ClothFixture();
    FAuraClothPhysics Slow, Fast;
    Slow.BuildEdges(); Fast.BuildEdges();
    for (int32 I=0; I<60; ++I) Slow.Advance(Guide,{},1.f/30,0,I/30.f,true);
    for (int32 I=0; I<240; ++I) Fast.Advance(Guide,{},1.f/120,0,I/120.f,true);
    TestTrue(TEXT("Roots stay pinned"),Slow.Position[0].Equals(Guide[0],.0001));
    TestTrue(TEXT("Gravity produces physical drape"),Slow.Position.Last().Z < Guide.Last().Z-.05);
    TestTrue(TEXT("30 and 120 Hz stay close"),(Slow.Position.Last()-Fast.Position.Last()).Size()<1);
    TestTrue(TEXT("Maximum distance keeps motion controlled"),Slow.MaxOffset <= 7.151);
    const auto Frozen = Slow.Position;
    Slow.Advance(Guide,{},10,0,20,false);
    TestTrue(TEXT("Pause does not integrate elapsed wall time"),Slow.Position==Frozen);
    TArray<FVector> Teleported = Guide;
    for (FVector& P : Teleported) P.X+=1000;
    Slow.Advance(Teleported,{},.03f,0,20,true);
    TestTrue(TEXT("Teleport resets instead of stretching cloth across scene"),Slow.Resets==2 && Slow.MaxOffset<8);
    bool Finite=true;
    for (FVector P : Slow.Position) Finite &= !P.ContainsNaN();
    TestTrue(TEXT("Simulation remains finite"),Finite);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraClothCollisionTest,"Aura.Wardrobe.ClothBodyCollision",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FAuraClothCollisionTest::RunTest(const FString& Parameters)
{
    const auto Guide=ClothFixture();
    FAuraClothPhysics Cloth; Cloth.BuildEdges();
    TArray<FAuraClothCapsule> Bodies={{FVector(0,0,52),FVector(0,0,78),11,9}};
    int32 Contacts=0;
    for (int32 I=0; I<90; ++I)
    {
        // Move the body through the sheet, exercising moving-pose collision.
        Bodies[0].A.Y=Bodies[0].B.Y=3*FMath::Sin(I/30.f);
        Cloth.Advance(Guide,Bodies,1.f/30,0,I/30.f,true);
        Contacts+=Cloth.Contacts;
        TestTrue(TEXT("Physical vertices remain outside the body proxy"),Cloth.MaxPenetration<.01f);
    }
    TestTrue(TEXT("Actual contacts were resolved"),Contacts>0);
    const FVector Center=FMath::Lerp(Bodies[0].A,Bodies[0].B,.5);
    TestTrue(TEXT("Point exactly on capsule axis escapes safely"),Bodies[0].Clearance(AuraClothProject(Center,Bodies))>=0);
    const TArray<FAuraClothCapsule> Joint={
        {FVector(-3,0,-4),FVector(-3,0,4),5,4},
        {FVector(3,-3,0),FVector(3,3,0),4,5}};
    for (int32 I=0; I<30; ++I)
    {
        const FVector P=AuraClothProject(FVector(0,I*.03,0),Joint);
        for (const auto& Shape : Joint)
            TestTrue(TEXT("Overlapping joint proxies have a verified outside endpoint"),Shape.Clearance(P)>=0);
    }
    return true;
}
#endif

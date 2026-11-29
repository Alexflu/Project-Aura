#if WITH_DEV_AUTOMATION_TESTS
#include "AuraHairMotion.h"
#include "Misc/AutomationTest.h"
#include <limits>

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraHairSpringTest, "Aura.Presence.HairSpring",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FAuraHairSpringTest::RunTest(const FString& Parameters)
{
    FAuraHairSpring Slow, Fast;
    for (int32 I=0; I<9; ++I) Slow.Advance(FVector(.4,0,0),1.f/30,.45f);
    for (int32 I=0; I<36; ++I) Fast.Advance(FVector(.4,0,0),1.f/120,.45f);
    TestTrue(TEXT("Hair responds with lag, without snapping to target"), Slow.Value.X>.25 && Slow.Value.X<.4);
    TestTrue(TEXT("Constant drive agrees at 30 and 120 Hz"), Slow.Value.Equals(Fast.Value,.00001));
    for (int32 I=0; I<30; ++I) Slow.Advance(FVector::ZeroVector,1.f/30,.45f);
    TestTrue(TEXT("Hair settles after a head turn"), Slow.Value.Size()<.001);
    bool Bounded=true;
    for (int32 I=0; I<300; ++I)
    {
        Slow.Advance(FVector(I%2?1000:-1000,300,90),1.f/30,.45f);
        Bounded &= !Slow.Value.ContainsNaN() && Slow.Value.Size()<=.450001;
    }
    TestTrue(TEXT("Alternating extreme drive remains finite and bounded"), Bounded);
    Slow.Advance(FVector(std::numeric_limits<double>::quiet_NaN(),0,0),.03,.45);
    TestTrue(TEXT("Invalid drive resets safely"), Slow.Value.IsZero() && Slow.Velocity.IsZero());
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraHairLifecycleTest, "Aura.Presence.HairLifecycle",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FAuraHairLifecycleTest::RunTest(const FString& Parameters)
{
    FAuraHairMotion Motion;
    FTransform Frame=FTransform::Identity;
    Motion.Update(Frame,1.f/30,true,false);
    for (int32 I=1; I<30; ++I)
    {
        Frame.SetLocation(FVector(I*.4,0,0));
        Frame.SetRotation(FRotator(0,I,0).Quaternion());
        Motion.Update(Frame,1.f/30,true,false);
    }
    TestTrue(TEXT("Moving head produces linear and angular lag"), Motion.Linear.Value.Size()>.1 && Motion.Turn.Value.Size()>.001);
    const FVector Hold=Motion.Deform(FVector(0,0,15),FVector::ZeroVector,1);
    for (int32 I=0; I<30; ++I) Motion.Update(Frame,1.f/30,true,true);
    TestTrue(TEXT("Pause holds rendered tip position"), Hold.Equals(Motion.Deform(FVector(0,0,15),FVector::ZeroVector,1),.000001));
    Motion.Update(Frame,1.f/30,true,false);
    TestTrue(TEXT("Resume retains pose without a stale velocity kick"), Hold.Equals(Motion.Deform(FVector(0,0,15),FVector::ZeroVector,1),.000001));
    Motion.Update(Frame,1.f/30,false,false);
    TestTrue(TEXT("Disconnect restores authored shape"), Motion.Linear.Value.IsZero() && Motion.Turn.Value.IsZero());
    Frame.SetLocation(FVector(2000,0,0));
    Motion.Update(Frame,1.f/30,true,false);
    TestTrue(TEXT("Reconnect starts without inherited velocity"), Motion.Linear.Value.IsZero());
    Frame.SetLocation(FVector(-2000,0,0));
    Motion.Update(Frame,1.f/30,true,false);
    TestTrue(TEXT("Teleport clears secondary motion"), Motion.Linear.Value.IsZero() && Motion.Turn.Value.IsZero());
    Motion.Update(Frame,1,true,false);
    TestTrue(TEXT("Long stall cannot accumulate an impulse"), Motion.Linear.Value.IsZero());
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraHairPinTest, "Aura.Presence.HairPinnedRoots",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FAuraHairPinTest::RunTest(const FString& Parameters)
{
    FAuraHairMotion Motion;
    Motion.Linear.Value=FVector(100,100,100); Motion.Turn.Value=FVector(3,3,3);
    bool Pinned=true, Bounded=true;
    for (int32 I=0; I<=100; ++I)
    {
        const float T=I/100.f;
        const FVector Rest(12,7,20*T);
        const FVector Scalp=Motion.Deform(Rest,FVector::ZeroVector,FAuraHairMotion::TipWeight(T,true));
        const FVector Lock=Motion.Deform(Rest,FVector::ZeroVector,FAuraHairMotion::TipWeight(T,false));
        Pinned &= Scalp.Equals(Rest,.000001) && (T>.28f || Lock.Equals(Rest,.000001));
        Bounded &= FVector::Dist(Rest,Lock)<=.650001;
    }
    TestTrue(TEXT("Entire scalp and root portion stay pinned"), Pinned);
    TestTrue(TEXT("Every point is bounded even under extreme internal state"), Bounded);
    return true;
}
#endif

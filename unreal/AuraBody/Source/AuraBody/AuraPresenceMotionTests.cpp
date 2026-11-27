#if WITH_DEV_AUTOMATION_TESTS
#include "AuraPresenceMotion.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraMouthResponseTest, "Aura.Presence.MouthResponse",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FAuraMouthResponseTest::RunTest(const FString& Parameters)
{
    FAuraMouthMotion Mouth;
    TestEqual(TEXT("Silence does not animate"), Mouth.Update(0, 1.f / 30, true), 0.f);
    TestEqual(TEXT("Quiet floor stays closed"), Mouth.Update(.01f, 1.f / 30, true), 0.f);
    const float Onset = Mouth.Update(1, 1.f / 30, true);
    TestTrue(TEXT("First frame responds without snapping fully open"), Onset > .15f && Onset < .5f);
    for (int32 I = 0; I < 30; ++I) Mouth.Update(2, 1.f / 30, true);
    TestTrue(TEXT("Loud source remains a restrained opening"), Mouth.Jaw > .5f && Mouth.Jaw <= .58f);
    const float Release = Mouth.Update(0, 1.f / 30, true);
    TestTrue(TEXT("Brief gaps close smoothly"), Release > 0 && Release < .5f);
    for (int32 I = 0; I < 12; ++I) Mouth.Update(0, 1.f / 30, true);
    TestEqual(TEXT("Silence fully closes within 450ms"), Mouth.Jaw, 0.f);
    Mouth.Update(1, .1f, true);
    TestEqual(TEXT("Pause or disconnect closes immediately"), Mouth.Update(1, .03f, false), 0.f);
    TestEqual(TEXT("Resume during silence cannot replay a mouth tail"), Mouth.Update(0, .03f, true), 0.f);
    FAuraMouthMotion Slow, Fast;
    for (int32 I = 0; I < 6; ++I) Slow.Update(.7f, 1.f / 30, true);
    for (int32 I = 0; I < 24; ++I) Fast.Update(.7f, 1.f / 120, true);
    TestTrue(TEXT("Attack is independent of frame rate"), FMath::IsNearlyEqual(Slow.Jaw, Fast.Jaw, .0001f));
    for (int32 I = 0; I < 3; ++I) Slow.Update(0, 1.f / 30, true);
    for (int32 I = 0; I < 12; ++I) Fast.Update(0, 1.f / 120, true);
    TestTrue(TEXT("Release is independent of frame rate"), FMath::IsNearlyEqual(Slow.Jaw, Fast.Jaw, .0001f));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraIdleResponseTest, "Aura.Presence.IdleAndBlink",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FAuraIdleResponseTest::RunTest(const FString& Parameters)
{
    FAuraBlinkMotion Blink;
    int32 Blinks = 0;
    float Previous = 0, Peak = 0;
    bool Bounded = true;
    for (int32 I = 0; I < 30 * 120; ++I)
    {
        const float Value = Blink.Update(1.f / 120, true);
        if (Value > 0 && Previous == 0) ++Blinks;
        Peak = FMath::Max(Peak, Value);
        Previous = Value;
        const auto Idle = FAuraIdleMotion::Sample(I / 120.f, 1);
        Bounded &= Value >= 0 && Value <= 1 && FMath::Abs(Idle.Breath) <= 1
            && FMath::Abs(Idle.HeadYaw) < 1 && FMath::Abs(Idle.HeadPitch) <= .4f
            && FMath::Abs(Idle.HeadRoll) <= .45f;
    }
    TestTrue(TEXT("Idle stays below one degree per head axis"), Bounded);
    TestTrue(TEXT("Natural quiet intervals produce 5-6 blinks in 30 seconds"), Blinks >= 5 && Blinks <= 6);
    TestEqual(TEXT("Eyelids fully close"), Peak, 1.f);
    TestEqual(TEXT("Pause clears blink"), Blink.Update(.03f, false), 0.f);
    TestEqual(TEXT("Resume does not blink immediately"), Blink.Update(.03f, true), 0.f);
    const auto Suppressed = FAuraIdleMotion::Sample(10, 0);
    TestEqual(TEXT("Walking suppresses idle breath"), Suppressed.Breath, 0.f);
    TestEqual(TEXT("Explicit gestures suppress idle head offset"), Suppressed.HeadYaw, 0.f);
    return true;
}
#endif

#if WITH_DEV_AUTOMATION_TESTS
#include "AuraOutfitMotion.h"
#include "AuraPresenceMotion.h"
#include "AuraGarmentDeform.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraOutfitTest, "Aura.Wardrobe.Transformation",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FAuraOutfitTest::RunTest(const FString& Parameters)
{
    FAuraOutfitMotion Outfit;
    TestFalse(TEXT("No request without a connection"), Outfit.Start(EAuraOutfit::Mantle, false, false));
    TestFalse(TEXT("Paused request is rejected"), Outfit.Start(EAuraOutfit::Mantle, true, true));
    TestTrue(TEXT("Begin mantle"), Outfit.Start(EAuraOutfit::Mantle, true, false));
    Outfit.Advance(.1f, true, false);
    const float BeforePause = Outfit.Progress();
    Outfit.Advance(10, true, true);
    TestEqual(TEXT("Pause freezes clothing clock"), Outfit.Progress(), BeforePause);
    TestFalse(TEXT("Busy request cannot restart the clock"), Outfit.Start(EAuraOutfit::Stealth, true, false));
    Outfit.Advance(.1f, false, false);
    TestFalse(TEXT("Disconnect cancels effects"), Outfit.Active);
    TestEqual(TEXT("Disconnect retains completed outfit"), Outfit.Assembly(), 0.f);
    Outfit.Start(EAuraOutfit::Mantle, true, false);
    FAuraMouthMotion Mouth;
    float PeakSpread = 0;
    for (int32 I = 0; I < 110; ++I)
    {
        Outfit.Advance(1.f/30, true, false);
        PeakSpread = FMath::Max(PeakSpread, Outfit.Spread());
        Mouth.Update(.8f, 1.f/30, true);
        TestTrue(TEXT("Assembly stays bounded"), Outfit.Assembly() >= 0 && Outfit.Assembly() <= 1);
    }
    TestTrue(TEXT("Panels spread dramatically"), PeakSpread > .99f);
    TestFalse(TEXT("Forward completes"), Outfit.Active);
    TestEqual(TEXT("Mantle is fully visible"), Outfit.Assembly(), 1.f);
    TestEqual(TEXT("Transient ribbons end"), Outfit.Energy(), 0.f);
    TestTrue(TEXT("Mouth continues independently"), Mouth.Jaw > .4f);
    Outfit.Start(EAuraOutfit::Stealth, true, false);
    Outfit.Advance(.1f, false, false);
    TestEqual(TEXT("Reverse cancellation preserves mantle"), Outfit.Assembly(), 1.f);
    Outfit.Start(EAuraOutfit::Stealth, true, false);
    for (int32 I = 0; I < 110; ++I) Outfit.Advance(1.f/30, true, false);
    TestEqual(TEXT("Reverse completely removes mantle"), Outfit.Assembly(), 0.f);
    TestEqual(TEXT("Effects never persist"), Outfit.Energy(), 0.f);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraClothTest, "Aura.Wardrobe.ContinuousFabric",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FAuraClothTest::RunTest(const FString& Parameters)
{
    const FVector Root(6,3,0), Hem(26,-10,-60);
    FVector Last = AuraDeformGarment(5,Hem,FVector2D(.5,1),0,0,0,0,0);
    float LargestStep = 0;
    for (int32 I = 0; I <= 240; ++I)
    {
        const float A = I / 240.f;
        const float Energy = FMath::Sin(A * PI);
        const FVector R = AuraDeformGarment(5,Root,FVector2D(.5,0),A,Energy,A,0,0);
        TestTrue(TEXT("Waist attachment stays pinned while fabric curls"), R.Equals(Root,.0001f));
        const FVector P = AuraDeformGarment(5,Hem,FVector2D(.5,1),A,Energy,A,0,0);
        TestFalse(TEXT("No invalid deformed coordinates"), P.ContainsNaN());
        LargestStep = FMath::Max(LargestStep,float((P-Last).Size()));
        Last = P;
    }
    TestTrue(TEXT("Continuous shape has no position jumps"), LargestStep < 2.f);
    TestTrue(TEXT("Finished fabric stays within one cm of authored fit"), (Last-Hem).Size() < 1.f);
    TestTrue(TEXT("Clock produces subtle free-edge motion"),
        (AuraDeformGarment(5,Hem,FVector2D(.5,1),1,0,1,1,0)-Last).Size() > .05f);
    for (int32 Part = 0; Part < 5; ++Part)
        TestTrue(TEXT("Armor and collar finish on their exact authored surface"),
            AuraDeformGarment(Part,Hem,FVector2D(.5,1),1,0,1,0,0).Equals(Hem,.0001f));
    return true;
}
#endif

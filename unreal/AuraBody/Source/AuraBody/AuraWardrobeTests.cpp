#if WITH_DEV_AUTOMATION_TESTS
#include "AuraWardrobe.h"
#include "ReferenceSkeleton.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraWardrobeRigTest, "Aura.Wardrobe.RigCompatibility",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FAuraWardrobeRigTest::RunTest(const FString& Parameters)
{
    auto Skeleton = [](FName Child, FVector Offset, bool Reparent)
    {
        FReferenceSkeleton Result;
        FReferenceSkeletonModifier Edit(Result, nullptr);
        Edit.Add(FMeshBoneInfo(TEXT("root"), TEXT("root"), INDEX_NONE), FTransform::Identity);
        Edit.Add(FMeshBoneInfo(TEXT("pelvis"), TEXT("pelvis"), 0), FTransform(FVector(0, 0, 90)));
        Edit.Add(FMeshBoneInfo(Child, Child.ToString(), Reparent ? 0 : 1), FTransform(Offset));
        return Result;
    };
    const FReferenceSkeleton Body = Skeleton(TEXT("spine"), FVector(0, 0, 10), false);
    FString Reason;
    TestTrue(TEXT("Exact fitted rig accepted"), IsAuraGarmentCompatible(Body, Body, Reason));
    TestFalse(TEXT("Foreign rig rejected"), IsAuraGarmentCompatible(Body, Skeleton(TEXT("foreign"), FVector(0,0,10), false), Reason));
    TestFalse(TEXT("Different body proportions rejected"), IsAuraGarmentCompatible(Body, Skeleton(TEXT("spine"), FVector(0,0,20), false), Reason));
    TestFalse(TEXT("Reparented bone rejected"), IsAuraGarmentCompatible(Body, Skeleton(TEXT("spine"), FVector(0,0,10), true), Reason));
    TestFalse(TEXT("Empty rig rejected"), IsAuraGarmentCompatible(Body, FReferenceSkeleton(), Reason));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAuraWardrobeSelectionTest, "Aura.Wardrobe.SplitCollarSelection",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FAuraWardrobeSelectionTest::RunTest(const FString& Parameters)
{
    const FString Base = TEXT("/Game/Aura/Wardrobe/StealthStriker/");
    const FString Neck = Base + TEXT("SK_StrikerNeck_V11");
    const FString Custom = TEXT("/Game/Aura/Wardrobe/Custom/SK_FaceAccessory");
    const TArray<FString> V11 = {Base + TEXT("SK_StrikerSurface_V11"), Base + TEXT("SK_StrikerDetails_V11")};
    const TArray<FString> V10 = {Base + TEXT("SK_StrikerSurface_V10"), Base + TEXT("SK_StrikerDetails_V10.SK_StrikerDetails_V10")};
    FString Reason;

    TArray<FString> FacePaths = {Custom};
    TestTrue(TEXT("V11 resolves with an unrelated custom face accessory"), ResolveAuraStrikerFaceGarments(V11, FacePaths, Reason));
    TestTrue(TEXT("Custom accessory cannot suppress the required neck"), FacePaths.Contains(Neck));
    TestTrue(TEXT("Custom accessory is retained"), FacePaths.Contains(Custom));
    TestEqual(TEXT("Exactly one required neck is added"), FacePaths.Num(), 2);

    FacePaths.Add(Neck + TEXT(".SK_StrikerNeck_V11"));
    TestTrue(TEXT("Object and package aliases resolve"), ResolveAuraStrikerFaceGarments(V11, FacePaths, Reason));
    TestEqual(TEXT("Aliases do not create a second collar"), FacePaths.Num(), 2);

    TestTrue(TEXT("Saved rollback resolves"), ResolveAuraStrikerFaceGarments(V10, FacePaths, Reason));
    TestEqual(TEXT("Rollback removes only the built-in split collar"), FacePaths.Num(), 1);
    TestTrue(TEXT("Rollback preserves the custom face accessory"), FacePaths.Contains(Custom));

    FacePaths = {Custom};
    const TArray<FString> Mixed = {V11[0], V10[1]};
    TestFalse(TEXT("A mixed old/split body pair falls back"), ResolveAuraStrikerFaceGarments(Mixed, FacePaths, Reason));
    TestTrue(TEXT("Mixed selection gives a useful reason"), Reason.Contains(TEXT("cannot be combined")));
    TestTrue(TEXT("Rejected selection does not mutate accessories"), FacePaths == TArray<FString>{Custom});

    FacePaths = {Custom, Neck};
    const TArray<FString> CustomBody = {TEXT("/Game/Aura/Wardrobe/Custom/SK_Top")};
    TestTrue(TEXT("Unrelated custom outfits remain configurable"), ResolveAuraStrikerFaceGarments(CustomBody, FacePaths, Reason));
    TestEqual(TEXT("Unrelated selections retain their chosen face pieces"), FacePaths.Num(), 2);
    TestTrue(TEXT("Successful selection clears a previous rejection"), Reason.IsEmpty());
    return true;
}
#endif

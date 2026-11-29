#include "AuraWardrobe.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Actor.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

bool IsAuraGarmentCompatible(const FReferenceSkeleton& Body, const FReferenceSkeleton& Garment, FString& Reason)
{
    Reason.Reset();
    if (Garment.GetNum() == 0) { Reason = TEXT("empty skeleton"); return false; }
    for (int32 I = 0; I < Garment.GetNum(); ++I)
    {
        const FName Name = Garment.GetBoneName(I);
        const int32 Match = Body.FindBoneIndex(Name);
        if (Match == INDEX_NONE) { Reason = TEXT("unknown bone: ") + Name.ToString(); return false; }
        const int32 GP = Garment.GetParentIndex(I), BP = Body.GetParentIndex(Match);
        if ((GP == INDEX_NONE) != (BP == INDEX_NONE) ||
            (GP != INDEX_NONE && Garment.GetBoneName(GP) != Body.GetBoneName(BP)))
        { Reason = TEXT("different parent: ") + Name.ToString(); return false; }
        const FTransform& A = Garment.GetRefBonePose()[I];
        const FTransform& B = Body.GetRefBonePose()[Match];
        if (!A.GetTranslation().Equals(B.GetTranslation(), .1f) ||
            !A.GetScale3D().Equals(B.GetScale3D(), .001f) ||
            A.GetRotation().AngularDistance(B.GetRotation()) > FMath::DegreesToRadians(.5f))
        { Reason = TEXT("different rest pose: ") + Name.ToString(); return false; }
    }
    return true;
}

bool ResolveAuraStrikerFaceGarments(const TArray<FString>& BodyPaths, TArray<FString>& FacePaths, FString& Reason)
{
    Reason.Reset();
    const FString NeckV11 = TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerNeck_V11");
    const auto PackagePath = [](const FString& Path) -> FString
    {
        FString Package, Object;
        return Path.Split(TEXT("."), &Package, &Object) ? Package : Path;
    };
    bool bSplitStriker = false, bEarlierStriker = false;
    for (const FString& Path : BodyPaths)
    {
        const FString Package = PackagePath(Path);
        for (int32 Version = 1; Version <= 11; ++Version)
        {
            const FString Surface = FString::Printf(TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_V%d"), Version);
            const FString Details = FString::Printf(TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_V%d"), Version);
            if (Package.Equals(Surface, ESearchCase::IgnoreCase) || Package.Equals(Details, ESearchCase::IgnoreCase))
            {
                if (Version == 11) bSplitStriker = true;
                else bEarlierStriker = true;
                break;
            }
        }
    }
    if (bSplitStriker && bEarlierStriker)
    {
        Reason = TEXT("split V11 and earlier Stealth Striker body parts cannot be combined");
        return false;
    }
    if (bSplitStriker || bEarlierStriker)
    {
        // V11's collar is required even when other custom face pieces are
        // configured. Earlier built-in outfits already include their collar:
        // discard only this known neck asset during a saved rollback.
        FacePaths.RemoveAll([&](const FString& Path)
        { return PackagePath(Path).Equals(NeckV11, ESearchCase::IgnoreCase); });
        if (bSplitStriker) FacePaths.Add(NeckV11);
    }
    return true;
}

namespace
{
struct FGarmentSet
{
    TArray<USkeletalMesh*> BodyParts;
    TArray<USkeletalMesh*> FaceParts;
    USkeletalMeshComponent* Face = nullptr;
    bool bReplacesBodySurface = false;
};

bool LoadWardrobe(USkeletalMeshComponent* Body, FGarmentSet& Garments)
{
    if (!Body || !Body->GetSkeletalMeshAsset() ||
        FParse::Param(FCommandLine::Get(), TEXT("AuraOriginalOutfit"))) return false;
    TArray<FString> Paths, FacePaths;
    GConfig->GetArray(TEXT("Aura.Wardrobe"), TEXT("Garments"), Paths, GGameIni);
    GConfig->GetArray(TEXT("Aura.Wardrobe"), TEXT("FaceGarments"), FacePaths, GGameIni);
    GConfig->GetBool(TEXT("Aura.Wardrobe"), TEXT("ReplacesBodySurface"), Garments.bReplacesBodySurface, GGameIni);
    // A bounded local preview can be inspected before changing the saved outfit.
    FString Study;
    if (FParse::Value(FCommandLine::Get(), TEXT("AuraWardrobeStudy="), Study) &&
        (Study == TEXT("V1") || Study == TEXT("V2") || Study == TEXT("V3") || Study == TEXT("V4") || Study == TEXT("V5") || Study == TEXT("V6") || Study == TEXT("V7") || Study == TEXT("V8") || Study == TEXT("V9") || Study == TEXT("V10") || Study == TEXT("V11")))
    {
        Paths = {FString(TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_")) + Study,
                 FString(TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_")) + Study};
        // An explicit study overrides saved body and face selections together.
        FacePaths.Reset();
        Garments.bReplacesBodySurface = true;
    }
    if (Paths.IsEmpty()) return false;
    FString SelectionReason;
    if (!ResolveAuraStrikerFaceGarments(Paths, FacePaths, SelectionReason))
    {
        UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; %s"), *SelectionReason);
        return false;
    }
    if (Paths.Num() + FacePaths.Num() > 8)
    { UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: at most eight garment parts")); return false; }
    if (!FacePaths.IsEmpty())
    {
        TArray<USkeletalMeshComponent*> Components;
        if (AActor* Owner = Body->GetOwner()) Owner->GetComponents(Components);
        for (USkeletalMeshComponent* Component : Components)
            if (Component->GetFName() == TEXT("Face")) { Garments.Face = Component; break; }
        if (!Garments.Face || !Garments.Face->GetSkeletalMeshAsset())
        {
            UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; required Face pose source unavailable"));
            return false;
        }
    }
    const auto LoadParts = [](const TArray<FString>& PartPaths, USkeletalMeshComponent* Leader,
                              TArray<USkeletalMesh*>& Assets) -> bool
    {
        for (const FString& Path : PartPaths)
        {
            USkeletalMesh* Mesh = Path.StartsWith(TEXT("/Game/")) ? LoadObject<USkeletalMesh>(nullptr, *Path, nullptr, LOAD_NoWarn) : nullptr;
            FString Reason;
            if (!Mesh || !IsAuraGarmentCompatible(Leader->GetSkeletalMeshAsset()->GetRefSkeleton(), Mesh->GetRefSkeleton(), Reason))
            {
                UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; %s: %s"), *Path, Mesh ? *Reason : TEXT("missing local skeletal mesh"));
                return false;
            }
            Assets.Add(Mesh);
        }
        return true;
    };
    // Both leaders and every piece are checked before the body pose source or
    // original outfit is changed. A missing new collar retains the preset.
    if (!LoadParts(Paths, Body, Garments.BodyParts) ||
        !LoadParts(FacePaths, Garments.Face, Garments.FaceParts)) return false;
    return true;
}

USkeletalMesh* FittedReference(USkeletalMeshComponent* Body)
{
    auto* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Aura/Wardrobe/SK_FittedBodyReference.SK_FittedBodyReference"), nullptr, LOAD_NoWarn);
    FString Reason;
    return Mesh && IsAuraGarmentCompatible(Body->GetSkeletalMeshAsset()->GetRefSkeleton(), Mesh->GetRefSkeleton(), Reason) ? Mesh : nullptr;
}
}

USkeletalMesh* PrepareAuraWardrobeBody(USkeletalMeshComponent* Body)
{
    FGarmentSet Garments;
    if (!LoadWardrobe(Body, Garments) || !Garments.bReplacesBodySurface) return nullptr;
    if (USkeletalMesh* Reference = FittedReference(Body))
    {
        // A hand-only stripped leader omits bones needed by the complete outfit.
        // Use the identical unstripped rig before creating animation instances.
        USkeletalMesh* Previous = Body->GetSkeletalMeshAsset();
        Body->SetSkeletalMesh(Reference);
        Body->SetForcedLOD(1);
        return Reference != Previous ? Previous : nullptr;
    }
    return nullptr;
}

bool ApplyAuraWardrobe(AActor* Character, USkeletalMeshComponent* Body)
{
    if (!Character) return false;
    FGarmentSet Garments;
    if (!LoadWardrobe(Body, Garments)) return false;
    if (Garments.bReplacesBodySurface && Body->GetSkeletalMeshAsset() != FittedReference(Body))
    {
        UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; complete fitted pose source unavailable"));
        return false;
    }
    // Validate every part before changing visibility of the assembled outfit.
    TArray<USkeletalMeshComponent*> Existing, Created;
    Character->GetComponents(Existing);
    const auto CreateParts = [&](const TArray<USkeletalMesh*>& Assets, USkeletalMeshComponent* Leader,
                                 bool bFaceGarment) -> bool
    {
        for (USkeletalMesh* Mesh : Assets)
        {
            USkeletalMeshComponent* Part = NewObject<USkeletalMeshComponent>(Character);
            Created.Add(Part);
            Character->AddInstanceComponent(Part);
            Part->SetupAttachment(Leader);
            Part->SetVisibility(false, false);
            if (bFaceGarment)
            {
                // Use Face's evaluated facial/neck bones; no second rig-logic
                // instance or independent pose is allowed on the garment.
                Part->SetDisablePostProcessBlueprint(true);
                Part->SetAnimInstanceClass(nullptr);
            }
            Part->SetSkeletalMesh(Mesh);
            if (Garments.bReplacesBodySurface || bFaceGarment) Part->SetForcedLOD(1);
            Part->SetLeaderPoseComponent(Leader, true, false);
            if (bFaceGarment) Part->AddTickPrerequisiteComponent(Leader);
            Part->RegisterComponent();
            if (!Part->IsRegistered() || Part->LeaderPoseComponent.Get() != Leader ||
                (bFaceGarment && (Part->GetAnimInstance() || Part->GetPostProcessInstance())))
            {
                UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; pose binding failed for %s"), *Mesh->GetName());
                return false;
            }
        }
        return true;
    };
    if (!CreateParts(Garments.BodyParts, Body, false) || !CreateParts(Garments.FaceParts, Garments.Face, true))
    {
        for (USkeletalMeshComponent* Part : Created)
        {
            Character->RemoveInstanceComponent(Part);
            Part->DestroyComponent();
        }
        return false;
    }
    for (USkeletalMeshComponent* Component : Existing)
    {
        // This is the assembled Ada outfit component, never Body or Face.
        if (Component->GetFName() == TEXT("SkeletalMesh")) Component->SetVisibility(false, false);
    }
    // The body still evaluates and drives Face/garments. Only its rendered
    // surface is hidden when a validated outfit includes the exposed skin.
    if (Garments.bReplacesBodySurface) Body->SetVisibility(false, false);
    for (USkeletalMeshComponent* Part : Created)
    {
        Part->SetVisibility(true, false);
        const USkeletalMesh* Mesh = Part->GetSkeletalMeshAsset();
        if (Part->LeaderPoseComponent.Get() == Garments.Face)
            UE_LOG(LogTemp, Display, TEXT("Aura wardrobe: face garment %s follows %s (%d bones); independent animation disabled"),
                   *Mesh->GetName(), *Garments.Face->GetName(), Mesh->GetRefSkeleton().GetNum());
        for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
            if (const auto* Material = Part->GetMaterial(Slot))
            {
                // Skeletal mesh setup can wrap authored slots in generated
                // MIDs. Unwrap only those; a regular authored MI keeps its own
                // identity. Bound traversal so malformed parents cannot hang.
                const UMaterialInterface* Authored = Material;
                for (int32 Depth = 0; Depth < 16; ++Depth)
                {
                    const auto* Dynamic = Cast<UMaterialInstanceDynamic>(Authored);
                    if (!Dynamic || !Dynamic->Parent) break;
                    Authored = Dynamic->Parent;
                }
                UE_LOG(LogTemp, Display, TEXT("Aura wardrobe: garment %s material %d: %s (active %s)"),
                       *Mesh->GetName(), Slot, *Authored->GetName(), *Material->GetName());
            }
    }
    UE_LOG(LogTemp, Display, TEXT("Aura wardrobe: fitted %d garment parts"), Created.Num());
    return true;
}

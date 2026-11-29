#include "AuraWardrobe.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"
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

namespace
{
bool LoadWardrobe(USkeletalMeshComponent* Body, TArray<USkeletalMesh*>& Assets, bool& bReplacesBodySurface)
{
    if (!Body || !Body->GetSkeletalMeshAsset() ||
        FParse::Param(FCommandLine::Get(), TEXT("AuraOriginalOutfit"))) return false;
    TArray<FString> Paths;
    GConfig->GetArray(TEXT("Aura.Wardrobe"), TEXT("Garments"), Paths, GGameIni);
    GConfig->GetBool(TEXT("Aura.Wardrobe"), TEXT("ReplacesBodySurface"), bReplacesBodySurface, GGameIni);
    // A bounded local preview can be inspected before changing the saved outfit.
    FString Study;
    if (FParse::Value(FCommandLine::Get(), TEXT("AuraWardrobeStudy="), Study) &&
        (Study == TEXT("V1") || Study == TEXT("V2") || Study == TEXT("V3") || Study == TEXT("V4") || Study == TEXT("V5") || Study == TEXT("V6") || Study == TEXT("V7") || Study == TEXT("V8") || Study == TEXT("V9") || Study == TEXT("V10")))
    {
        Paths = {FString(TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_")) + Study,
                 FString(TEXT("/Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_")) + Study};
        bReplacesBodySurface = true;
    }
    if (Paths.IsEmpty()) return false;
    if (Paths.Num() > 8) { UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: at most eight garment parts")); return false; }
    for (const FString& Path : Paths)
    {
        USkeletalMesh* Mesh = Path.StartsWith(TEXT("/Game/")) ? LoadObject<USkeletalMesh>(nullptr, *Path, nullptr, LOAD_NoWarn) : nullptr;
        FString Reason;
        if (!Mesh || !IsAuraGarmentCompatible(Body->GetSkeletalMeshAsset()->GetRefSkeleton(), Mesh->GetRefSkeleton(), Reason))
        {
            UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; %s: %s"), *Path, Mesh ? *Reason : TEXT("missing local skeletal mesh"));
            return false;
        }
        Assets.Add(Mesh);
    }
    return true;
}

USkeletalMesh* FittedReference(USkeletalMeshComponent* Body)
{
    auto* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Aura/Wardrobe/SK_FittedBodyReference.SK_FittedBodyReference"), nullptr, LOAD_NoWarn);
    FString Reason;
    return Mesh && IsAuraGarmentCompatible(Body->GetSkeletalMeshAsset()->GetRefSkeleton(), Mesh->GetRefSkeleton(), Reason) ? Mesh : nullptr;
}
}

void PrepareAuraWardrobeBody(USkeletalMeshComponent* Body)
{
    TArray<USkeletalMesh*> Assets;
    bool bFullSurface = false;
    if (!LoadWardrobe(Body, Assets, bFullSurface) || !bFullSurface) return;
    if (USkeletalMesh* Reference = FittedReference(Body))
    {
        // A hand-only stripped leader omits bones needed by the complete outfit.
        // Use the identical unstripped rig before creating animation instances.
        Body->SetSkeletalMesh(Reference);
        Body->SetForcedLOD(1);
    }
}

void ApplyAuraWardrobe(AActor* Character, USkeletalMeshComponent* Body)
{
    if (!Character) return;
    TArray<USkeletalMesh*> Assets;
    bool bReplacesBodySurface = false;
    if (!LoadWardrobe(Body, Assets, bReplacesBodySurface)) return;
    if (bReplacesBodySurface && Body->GetSkeletalMeshAsset() != FittedReference(Body))
    {
        UE_LOG(LogTemp, Warning, TEXT("Aura wardrobe: keeping preset; complete fitted pose source unavailable"));
        return;
    }
    // Validate every part before changing visibility of the assembled outfit.
    TArray<USkeletalMeshComponent*> Existing;
    Character->GetComponents(Existing);
    for (USkeletalMesh* Mesh : Assets)
    {
        USkeletalMeshComponent* Part = NewObject<USkeletalMeshComponent>(Character);
        Character->AddInstanceComponent(Part);
        Part->SetupAttachment(Body);
        Part->SetSkeletalMesh(Mesh);
        if (bReplacesBodySurface) Part->SetForcedLOD(1);
        Part->SetLeaderPoseComponent(Body);
        Part->RegisterComponent();
        for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
            if (const auto* Material = Part->GetMaterial(Slot))
                UE_LOG(LogTemp, Display, TEXT("Aura wardrobe: garment %s material %d: %s"), *Mesh->GetName(), Slot, *Material->GetName());
    }
    for (USkeletalMeshComponent* Component : Existing)
    {
        // This is the assembled Ada outfit component, never Body or Face.
        if (Component->GetFName() == TEXT("SkeletalMesh")) Component->SetVisibility(false, false);
    }
    // The body still evaluates and drives Face/garments. Only its rendered
    // surface is hidden when a validated outfit includes the exposed skin.
    if (bReplacesBodySurface) Body->SetVisibility(false, false);
    UE_LOG(LogTemp, Display, TEXT("Aura wardrobe: fitted %d garment parts"), Assets.Num());
}

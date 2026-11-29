#include "AuraAppearance.h"
#include "AuraWardrobe.h"
#include "Components/MeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GroomComponent.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#if WITH_EDITOR
#include "GroomBindingCompiler.h"
#endif
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"

void PrepareAuraFace(USkeletalMeshComponent* Face)
{
    if (!Face || !Face->GetSkeletalMeshAsset() || FParse::Param(FCommandLine::Get(), TEXT("AuraOriginalFace"))) return;
    FString Path;
    GConfig->GetString(TEXT("Aura.Appearance"), TEXT("FaceMesh"), Path, GGameIni);
    if (FParse::Param(FCommandLine::Get(), TEXT("AuraIllustratedStudy")))
        Path = TEXT("/Game/Aura/Appearance/SK_StealthFace_V1");
    FString FaceStudy;
    if (FParse::Value(FCommandLine::Get(), TEXT("AuraFaceStudy="), FaceStudy) &&
        (FaceStudy == TEXT("V1") || FaceStudy == TEXT("V2") || FaceStudy == TEXT("V3") || FaceStudy == TEXT("V4") || FaceStudy == TEXT("V5") || FaceStudy == TEXT("V6") || FaceStudy == TEXT("V7") || FaceStudy == TEXT("V8") || FaceStudy == TEXT("V9") || FaceStudy == TEXT("V10") || FaceStudy == TEXT("V11")))
        Path = FString::Printf(TEXT("/Game/Aura/Appearance/SK_StealthFace_%s"), *FaceStudy);
    if (Path.IsEmpty()) return;
    auto* Mesh = Path.StartsWith(TEXT("/Game/Aura/")) ? LoadObject<USkeletalMesh>(nullptr, *Path, nullptr, LOAD_NoWarn) : nullptr;
    const auto* Original = Face->GetSkeletalMeshAsset();
    FString Reason;
    if (!Mesh || !Mesh->FindMorphTarget(TEXT("AuraStealthFace")) ||
        Mesh->GetLODNum() != Original->GetLODNum() ||
        Mesh->GetRefSkeleton().GetNum() != Original->GetRefSkeleton().GetNum() ||
        !IsAuraGarmentCompatible(Original->GetRefSkeleton(), Mesh->GetRefSkeleton(), Reason) ||
        Mesh->GetPostProcessAnimBlueprint() != Original->GetPostProcessAnimBlueprint())
    {
        UE_LOG(LogTemp, Warning, TEXT("Aura face: keeping assembled face; invalid local shape asset %s (loaded=%d morph=%d LOD=%d/%d bones=%d/%d rig=%s)"),
            *Path, Mesh != nullptr, Mesh && Mesh->FindMorphTarget(TEXT("AuraStealthFace")),
            Mesh ? Mesh->GetLODNum() : 0, Original->GetLODNum(),
            Mesh ? Mesh->GetRefSkeleton().GetNum() : 0, Original->GetRefSkeleton().GetNum(), *Reason);
        return;
    }
    Face->SetSkeletalMesh(Mesh);
    UE_LOG(LogTemp, Display, TEXT("Aura face: reversible shape on %s; facial rig retained"), *Mesh->GetName());
}

void ApplyAuraAppearance(AActor* Character)
{
    if (!Character) return;
    USkeletalMeshComponent* StyledFace = nullptr;
    TArray<USkeletalMeshComponent*> FaceCandidates;
    Character->GetComponents(FaceCandidates);
    for (auto* Mesh : FaceCandidates)
        if (Mesh->GetFName() == TEXT("Face") && Mesh->GetSkeletalMeshAsset() &&
            Mesh->GetSkeletalMeshAsset()->FindMorphTarget(TEXT("AuraStealthFace"))) StyledFace = Mesh;
    if (!FParse::Param(FCommandLine::Get(), TEXT("AuraOriginalHair")))
    {
        UGroomComponent* Hair = nullptr;
        USkeletalMeshComponent* Face = nullptr;
        TArray<UActorComponent*> Components;
        Character->GetComponents(Components);
        for (UActorComponent* Component : Components)
        {
            if (Component->GetFName() == TEXT("Hair")) Hair = Cast<UGroomComponent>(Component);
            if (Component->GetFName() == TEXT("Face")) Face = Cast<USkeletalMeshComponent>(Component);
        }
        FString IllustratedPath;
        GConfig->GetString(TEXT("Aura.Appearance"), TEXT("IllustratedHair"), IllustratedPath, GGameIni);
        if (FParse::Param(FCommandLine::Get(), TEXT("AuraIllustratedStudy")))
            IllustratedPath = TEXT("/Game/Aura/Appearance/SM_StealthHair_V1");
        FString HairStudy;
        if (FParse::Value(FCommandLine::Get(), TEXT("AuraHairStudy="), HairStudy) &&
            (HairStudy == TEXT("V1") || HairStudy == TEXT("V2") || HairStudy == TEXT("V3") || HairStudy == TEXT("V4") || HairStudy == TEXT("V5") || HairStudy == TEXT("V6") || HairStudy == TEXT("V7") || HairStudy == TEXT("V8") || HairStudy == TEXT("V9") || HairStudy == TEXT("V10") || HairStudy == TEXT("V11") || HairStudy == TEXT("V12") || HairStudy == TEXT("V13") || HairStudy == TEXT("V14")))
            IllustratedPath = FString::Printf(TEXT("/Game/Aura/Appearance/SM_StealthHair_%s"), *HairStudy);
        UStaticMesh* Illustrated = IllustratedPath.StartsWith(TEXT("/Game/Aura/")) ?
            LoadObject<UStaticMesh>(nullptr, *IllustratedPath, nullptr, LOAD_NoWarn) : nullptr;
        if (Hair && Face && Illustrated && Face->GetBoneIndex(TEXT("head")) != INDEX_NONE)
        {
            auto* Part = NewObject<UStaticMeshComponent>(Character, TEXT("AuraIllustratedHair"));
            Character->AddInstanceComponent(Part);
            Part->SetupAttachment(Face, TEXT("head"));
            Part->SetStaticMesh(Illustrated);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->RegisterComponent();
            Hair->SetVisibility(false);
            UE_LOG(LogTemp, Display, TEXT("Aura hair: solid swept locks %s attached to head"), *Illustrated->GetName());
        }
        else
        {
            // Local prepared assets are optional. Keep the assembled groom on failure.
            FString GroomPath = TEXT("/Game/Aura/Appearance/Hair_M_Layered.Hair_M_Layered");
            FString BindingPath = TEXT("/Game/Aura/Appearance/Hair_M_Layered_Binding.Hair_M_Layered_Binding");
            GConfig->GetString(TEXT("Aura.Appearance"), TEXT("Groom"), GroomPath, GGameIni);
            GConfig->GetString(TEXT("Aura.Appearance"), TEXT("GroomBinding"), BindingPath, GGameIni);
            UGroomAsset* Groom = LoadObject<UGroomAsset>(nullptr, *GroomPath, nullptr, LOAD_NoWarn);
            UGroomBindingAsset* Binding = LoadObject<UGroomBindingAsset>(nullptr, *BindingPath, nullptr, LOAD_NoWarn);
    #if WITH_EDITOR
            // Editor game startup may still be building the newly loaded binding.
            if (Binding) FGroomBindingCompilingManager::Get().FinishCompilation({Binding});
    #endif
            if (Hair && Face && Groom && Binding &&
                UGroomBindingAsset::IsCompatible(Face->GetSkeletalMeshAsset(), Binding, true) &&
                UGroomBindingAsset::IsCompatible(Groom, Binding, true))
            {
                // Overrides belong to the assembled hairstyle (including its card
                // atlases). Let the replacement groom supply its own materials.
                Hair->EmptyOverrideMaterials();
                Hair->SetGroomAsset(Groom, Binding);
                // Use the groom's fitted card geometry for the small desktop capture.
                if (FParse::Param(FCommandLine::Get(), TEXT("AuraDesktop"))) Hair->SetUseCards(true);
                UE_LOG(LogTemp, Display, TEXT("Aura appearance: %s bound to face"), *Groom->GetName());
            }
            else UE_LOG(LogTemp, Display, TEXT("Aura appearance: keeping assembled hair; prepare local layered assets to enable replacement"));
        }
    }
    if (FParse::Param(FCommandLine::Get(), TEXT("AuraOriginalMaterials"))) return;
    FString SkinPath;
    GConfig->GetString(TEXT("Aura.Appearance"), TEXT("FaceSkin"), SkinPath, GGameIni);
    FString SkinStudy;
    if (FParse::Value(FCommandLine::Get(), TEXT("AuraSkinStudy="), SkinStudy) &&
        (SkinStudy == TEXT("V2") || SkinStudy == TEXT("V3") || SkinStudy == TEXT("V4") || SkinStudy == TEXT("V5") || SkinStudy == TEXT("V6") || SkinStudy == TEXT("V7") || SkinStudy == TEXT("V8") || SkinStudy == TEXT("V9") || SkinStudy == TEXT("V10") || SkinStudy == TEXT("V11") || SkinStudy == TEXT("V12") || SkinStudy == TEXT("V13") || SkinStudy == TEXT("V14")))
        SkinPath = FString::Printf(TEXT("/Game/Aura/Appearance/M_StealthSkin_%s"), *SkinStudy);
    UMaterialInterface* IllustratedSkin = StyledFace && SkinPath.StartsWith(TEXT("/Game/Aura/")) ?
        LoadObject<UMaterialInterface>(nullptr, *SkinPath, nullptr, LOAD_NoWarn) : nullptr;
    if (IllustratedSkin)
    {
        // Fine peach-fuzz cards become a dark stippled shell in the transparent
        // capture, especially around a reshaped jaw. Keep the illustrated skin
        // clean. V5 draws its own skin-bound brows; preserve the lashes and
        // separate hairstyle, and retain groomed brows for earlier skins.
        TArray<UGroomComponent*> Grooms;
        Character->GetComponents(Grooms);
        for (auto* Groom : Grooms)
        {
            const bool GraphicBrows = (IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V5") ||
                IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V6") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V7") ||
                IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V8") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V9") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V10") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V11") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V12") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V13") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V14")) &&
                Groom->GroomAsset && Groom->GroomAsset->GetName().Contains(TEXT("Eyebrows"), ESearchCase::IgnoreCase);
            if (Groom->GroomAsset && (GraphicBrows || Groom->GroomAsset->GetName().Contains(TEXT("Peachfuzz"), ESearchCase::IgnoreCase)))
            {
                Groom->SetVisibility(false);
                Groom->SetHiddenInGame(true);
                Groom->SetCastShadow(false);
                UE_LOG(LogTemp, Display, TEXT("Aura face: omitted %s groom for illustrated skin"), GraphicBrows ? TEXT("eyebrow") : TEXT("peach-fuzz"));
            }
        }
    }
    FString BodySkinPath;
    GConfig->GetString(TEXT("Aura.Appearance"), TEXT("BodySkin"), BodySkinPath, GGameIni);
    if (FParse::Param(FCommandLine::Get(), TEXT("AuraTattooStudy")))
        BodySkinPath = TEXT("/Game/Aura/Appearance/M_StrikerTattooSkin_V1");
    FString TattooStudy;
    if (FParse::Value(FCommandLine::Get(), TEXT("AuraTattooStudy="), TattooStudy) &&
        (TattooStudy == TEXT("V1") || TattooStudy == TEXT("V2") || TattooStudy == TEXT("V3") || TattooStudy == TEXT("V4") || TattooStudy == TEXT("V5") || TattooStudy == TEXT("V6") || TattooStudy == TEXT("V7") || TattooStudy == TEXT("V8") || TattooStudy == TEXT("V9") || TattooStudy == TEXT("V10")))
        BodySkinPath = FString::Printf(TEXT("/Game/Aura/Appearance/M_StrikerTattooSkin_%s"), *TattooStudy);
    UMaterialInterface* BodySkin = BodySkinPath.StartsWith(TEXT("/Game/Aura/")) ?
        LoadObject<UMaterialInterface>(nullptr, *BodySkinPath, nullptr, LOAD_NoWarn) : nullptr;
    TArray<UMeshComponent*> Meshes;
    Character->GetComponents(Meshes);
    int32 Changed = 0;
    for (UMeshComponent* Mesh : Meshes)
    {
        for (int32 Slot = 0; Slot < Mesh->GetNumMaterials(); ++Slot)
        {
            UMaterialInterface* Source = Mesh->GetMaterial(Slot);
            if (!Source) continue;
            FString SlotName;
            if (const auto* Skeletal = Cast<USkeletalMeshComponent>(Mesh))
                if (Skeletal->GetSkeletalMeshAsset() && Skeletal->GetSkeletalMeshAsset()->GetMaterials().IsValidIndex(Slot))
                    SlotName = Skeletal->GetSkeletalMeshAsset()->GetMaterials()[Slot].MaterialSlotName.ToString();
            const bool Hair = Mesh->GetFName() == TEXT("Hair");
            const bool Eye = Mesh->GetFName() == TEXT("Face") &&
                (SlotName == TEXT("eyeLeft_shader_shader") || SlotName == TEXT("eyeRight_shader_shader"));
            const bool Clothing = Source->GetPathName().Contains(TEXT("/Clothing/"));
            // The character blueprint wraps skin/eye materials in dynamic
            // instances. Classify their stable slots, not generated MID names.
            const bool Skin = StyledFace && ((Mesh == StyledFace && SlotName.StartsWith(TEXT("head_"))) ||
                Source->GetName().StartsWith(TEXT("M_StrikerSkin")));
            if (!Hair && !Eye && !Clothing && !Skin) continue;
            if (Skin && Mesh == StyledFace && IllustratedSkin) Source = IllustratedSkin;
            if (Skin && Mesh != StyledFace && BodySkin) Source = BodySkin;
            if (StyledFace && Eye)
            {
                const FName FaceName = StyledFace->GetSkeletalMeshAsset()->GetFName();
                const bool Refined = FaceName == TEXT("SK_StealthFace_V3") || FaceName == TEXT("SK_StealthFace_V4") || FaceName == TEXT("SK_StealthFace_V5") || FaceName == TEXT("SK_StealthFace_V6") || FaceName == TEXT("SK_StealthFace_V7") || FaceName == TEXT("SK_StealthFace_V8") || FaceName == TEXT("SK_StealthFace_V9") || FaceName == TEXT("SK_StealthFace_V10") || FaceName == TEXT("SK_StealthFace_V11");
                const bool GraphicEyes = IllustratedSkin && (IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V8") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V9"));
                const bool IllustratedEyes = IllustratedSkin && (IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V10") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V11") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V12") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V13") || IllustratedSkin->GetFName() == TEXT("M_StealthSkin_V14"));
                const FString EyePath = FString::Printf(TEXT("/Game/Aura/Appearance/MI_StealthEye_%s_%s"),
                    SlotName == TEXT("eyeLeft_shader_shader") ? TEXT("L") : TEXT("R"), IllustratedEyes ? TEXT("V4") : GraphicEyes ? TEXT("V3") : Refined ? TEXT("V2") : TEXT("V1"));
                if (auto* StyledEye = LoadObject<UMaterialInterface>(nullptr, *EyePath, nullptr, LOAD_NoWarn))
                {
                    Source = StyledEye;
                    UE_LOG(LogTemp, Display, TEXT("Aura face: selected eye material %s"), *StyledEye->GetName());
                }
            }
            UMaterialInstanceDynamic* Material = Mesh->CreateDynamicMaterialInstance(Slot, Source);
            if (!Material) continue;
            if (Skin && ((Mesh == StyledFace && IllustratedSkin) || (Mesh != StyledFace && BodySkin)))
                UE_LOG(LogTemp, Display, TEXT("Aura skin: %s slot %d uses %s"), *Mesh->GetName(), Slot, *Source->GetName());
            auto Vector = [Material](const TCHAR* Name, FLinearColor Value)
            {
                FLinearColor Existing;
                if (Material->GetVectorParameterValue(FMaterialParameterInfo(Name), Existing))
                    Material->SetVectorParameterValue(Name, Value);
                else UE_LOG(LogTemp, Warning, TEXT("Aura appearance: missing vector %s"), Name);
            };
            auto Scalar = [Material](const TCHAR* Name, float Value)
            {
                float Existing;
                if (Material->GetScalarParameterValue(FMaterialParameterInfo(Name), Existing))
                    Material->SetScalarParameterValue(Name, Value);
                else UE_LOG(LogTemp, Warning, TEXT("Aura appearance: missing scalar %s"), Name);
            };
            if (Hair)
            {
                // Approved Stealth Striker: near-black roots, saturated violet ends.
                Vector(TEXT("hairDye"), FLinearColor(.018f, .007f, .03f));
                Scalar(TEXT("hairMelanin"), .08f);
                Scalar(TEXT("Ombre"), 1.f);
                Scalar(TEXT("OmbreShift"), .52f);
                Scalar(TEXT("OmbreContrast"), 2.f);
                Scalar(TEXT("OmbreIntensity"), .75f);
                Scalar(TEXT("OmbreMelanin"), 0.f);
                Vector(TEXT("OmbrehairDye"), FLinearColor(.20f, .015f, .43f));
                if (FParse::Param(FCommandLine::Get(), TEXT("AuraDesktop")))
                {
                    // The transparent capture has no temporal AA history.
                    // Denser cards reduce the shader's visible stipple pattern.
                    Scalar(TEXT("OpacityNear"), 8.f);
                    Scalar(TEXT("OpacityFar"), 8.f);
                    Scalar(TEXT("OpacityPowNear"), .25f);
                    Scalar(TEXT("OpacityPowFar"), .25f);
                    Scalar(TEXT("PixelDepthOffset"), 0.f);
                }
            }
            else if (Eye)
            {
                Vector(TEXT("Iris Color Multiply"), StyledFace ? FLinearColor(.55f, .22f, 1.8f) : FLinearColor(.55f, .18f, 1.f));
            }
            else if (Skin)
            {
                Vector(TEXT("Basecolor Global Multiply Post-Bake"), FLinearColor(3.3f, 4.2f, 4.8f));
                if (Mesh == StyledFace && !IllustratedSkin)
                {
                    Scalar(TEXT("Normal Global Strength Post-Bake"), .18f);
                    Scalar(TEXT("Micro Skin Normal Strength"), 0.f);
                    Scalar(TEXT("Roughness Global Offset Post-Bake"), .08f);
                    Scalar(TEXT("Specular Global Multiply Post-Bake"), .6f);
                }
            }
            else
            {
                Vector(TEXT("diffuse_color_1"), FLinearColor(.018f, .015f, .025f));
                Vector(TEXT("diffuse_color_2"), FLinearColor(.045f, .03f, .06f));
                Vector(TEXT("B_diffuse_color_1"), FLinearColor(.16f, .025f, .32f));
                // Techwear's large front panel uses a separate third color.
                if (Source->GetName().Contains(TEXT("techwear"), ESearchCase::IgnoreCase) &&
                    Source->GetName().Contains(TEXT("Jacket")))
                    Vector(TEXT("C_color"), FLinearColor(.025f, .025f, .03f));
            }
            ++Changed;
        }
    }
    UE_LOG(LogTemp, Display, TEXT("Aura appearance: palette applied to %d material slots"), Changed);
}

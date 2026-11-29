#include "AuraAppearanceTools.h"
#include "AuraWardrobe.h"
#include "Engine/SkeletalMesh.h"
#if WITH_EDITOR
#include "DNAAsset.h"
#include "InterchangeDnaModule.h"
#include "MeshDescription.h"
#include "SkeletalMeshAttributes.h"
#endif

USkeletalMesh* UAuraAppearanceTools::CreateFittedBodyReference()
{
#if WITH_EDITOR
    USkeletalMesh* Existing = LoadObject<USkeletalMesh>(nullptr,
        TEXT("/Game/MetaHumans/AuraPrototype_Ada/Body/SKM_AuraPrototype_Ada_BodyMesh.SKM_AuraPrototype_Ada_BodyMesh"));
    if (!Existing) return nullptr;
    UDNAAsset* DNA = Existing->GetAssetUserData<UDNAAsset>();
    if (!DNA || !DNA->GetGeometryReader().IsValid()) return nullptr;
    // The assembled mesh retains its original fitted DNA even after clothing
    // strips hidden triangles. Import that geometry without invoking body fitting.
    USkeletalMesh* FullBody = FInterchangeDnaModule::GetModule().ImportSync(
        TEXT("AuraFittedReference"), TEXT("/Engine/Transient"), DNA->GetGeometryReader(), EMetaHumanImportDNAType::Body);
    if (!FullBody) return nullptr;
    FString Reason;
    if (!IsAuraGarmentCompatible(Existing->GetRefSkeleton(), FullBody->GetRefSkeleton(), Reason))
    {
        UE_LOG(LogTemp, Error, TEXT("Aura fitting reference rejected: %s"), *Reason);
        return nullptr;
    }
    // Caller receives a transient mesh with the character's original full body
    // and bone proportions, before outfit-specific hidden-face stripping.
    return FullBody;
#else
    return nullptr;
#endif
}

bool UAuraAppearanceTools::AddStealthFaceMorph(USkeletalMesh* FaceCopy, int32 StyleVersion)
{
#if WITH_EDITOR
    // Never author into an assembled or third-party asset.
    if ((StyleVersion < 1 || StyleVersion > 11) || !FaceCopy || !FaceCopy->GetPathName().StartsWith(TEXT("/Game/Aura/Appearance/")) ||
        FaceCopy->FindMorphTarget(TEXT("AuraStealthFace"))) return false;
    if (FaceCopy->GetRefSkeleton().FindBoneIndex(TEXT("FACIAL_C_Jaw")) == INDEX_NONE) return false;
    for (int32 LOD = 0; LOD < FaceCopy->GetLODNum(); ++LOD)
        if (!FaceCopy->HasMeshDescription(LOD)) return false;
    for (int32 LOD = 0; LOD < FaceCopy->GetLODNum(); ++LOD)
    {
        // UE 5.6 rebuilds render morphs from the mesh descriptions. Writing
        // only UMorphTarget deltas would be discarded on the next asset load.
        FMeshDescription* Description = FaceCopy->GetMeshDescription(LOD);
        FSkeletalMeshAttributes Attributes(*Description);
        if (!Attributes.RegisterMorphTargetAttribute(TEXT("AuraStealthFace"), false)) return false;
        const auto Positions = Attributes.GetVertexPositions();
        auto Deltas = Attributes.GetVertexMorphPositionDelta(TEXT("AuraStealthFace"));
        for (const FVertexID Vertex : Description->Vertices().GetElementIDs())
        {
            const FVector3f P = Positions[Vertex];
            auto Bell = [](float Value, float Center, float Width)
            { return FMath::Exp(-FMath::Square((Value - Center) / Width)); };
            const float Front = FMath::SmoothStep(1.f, 7.f, P.Y);
            // A tapered chin and less broad lower face. Fade out well before
            // the eye sockets and neck; do not move eye or jaw reference bones.
            const float Lower = Bell(P.Z, 153.5f, 3.2f) * Front;
            FVector3f Delta(-P.X * .13f * Lower, 0, 0);
            // A restrained nose refinement leaves nostril/lip controls intact.
            const float Nose = Bell(P.X, 0.f, 2.1f) * Bell(P.Z, 159.6f, 1.8f) * Front;
            Delta.X -= P.X * .16f * Nose;
            Delta.Y -= .32f * Nose;
            if (StyleVersion >= 2)
            {
                // Keep eyeballs and their closing lids in the original frame.
                // The eye definition pass is material-only, not a socket resize.
                const float EyeDistance = FVector2f(FMath::Abs(P.X) - 3.17f, P.Z - 162.33f).Size();
                const float EyeSafe = FMath::SmoothStep(2.05f, 3.3f, EyeDistance);
                const float FaceOnly = FMath::SmoothStep(149.f, 151.f, P.Z);
                const float Jaw = Bell(P.Z, 153.6f, 3.5f) * Front;
                Delta = FVector3f(-P.X * .22f * Jaw, 0, 0);
                const float FineNose = Bell(P.X, 0.f, 1.9f) * Bell(P.Z, 159.8f, 2.0f) * Front;
                Delta.X -= P.X * .30f * FineNose;
                Delta.Y -= .72f * FineNose;
                const float Lips = Bell(P.X, 0.f, 3.5f) * Bell(P.Z, 155.4f, 1.2f) * Front;
                Delta.X -= P.X * .10f * Lips;
                Delta.Z -= (P.Z - 155.4f) * .18f * Lips;
                Delta.Y -= .12f * Lips;
                Delta.Z -= .20f * Bell(P.X, 0.f, 2.5f) * Bell(P.Z, 152.2f, 1.1f) * Front;
                if (StyleVersion >= 3)
                {
                    // A more compact lower face, without moving the eyes,
                    // changing bone proportions or disturbing the neck seam.
                    Delta.Z += .55f * Bell(P.Z, 153.8f, 3.f) * Front;
                    Delta.Y -= .14f * FineNose;
                    Delta.X -= P.X * .025f * Jaw;
                }
                if (StyleVersion >= 4)
                {
                    // Narrower nose/lip planes and a pointed lower-face contour.
                    // The same eye/neck protection and displacement limit apply.
                    Delta.Y -= .28f * FineNose;
                    Delta.X -= P.X * .10f * FineNose;
                    Delta.Z -= (P.Z - 155.4f) * .22f * Lips;
                    Delta.Y -= .16f * Lips;
                    Delta.X -= P.X * .04f * Jaw;
                    Delta.Z += .15f * Bell(P.Z, 153.2f, 2.2f) * Front;
                    Delta.Z += .10f * Bell(FMath::Abs(P.X), 2.7f, 1.f) * Bell(P.Z, 155.4f, .8f) * Front;
                }
                if (StyleVersion >= 5)
                {
                    // Compact the lower face as one smooth field, including
                    // the inner lip surfaces, instead of pulling single corners.
                    // Eye sockets, neck, reference bones and the 2 cm bound stay.
                    Delta.Z += .48f * Bell(P.Z, 154.2f, 3.1f) * Front;
                    Delta.Y -= .32f * FineNose;
                    Delta.X -= P.X * .06f * FineNose;
                    Delta.Y -= .10f * Lips;
                    Delta.Z -= (P.Z - 155.4f) * .12f * Lips;
                }
                if (StyleVersion >= 6)
                {
                    // Refine the full lip volume, including the closing seam,
                    // with the same smooth field on inner and outer surfaces.
                    Delta.X -= P.X * .12f * Lips;
                    Delta.Z -= (P.Z - 155.4f) * .15f * Lips;
                    Delta.Y -= .10f * Lips;
                    Delta.X -= P.X * .10f * FineNose;
                    Delta.Y -= .14f * FineNose;
                    const float Chin = Bell(P.X, 0.f, 3.f) * Bell(P.Z, 152.3f, 1.6f) * Front;
                    Delta.X -= P.X * .035f * Chin;
                }
                if (StyleVersion >= 7)
                {
                    // A distinct illustrated proportion study: shorten the
                    // lower face and simplify the nose/mouth silhouette while
                    // leaving the neck and reference bones intact.
                    Delta.Z += .65f * Bell(P.Z, 153.4f, 3.2f) * Front;
                    Delta.X -= P.X * .17f * Lips;
                    Delta.Y -= .22f * Lips;
                    Delta.Z -= (P.Z - 155.4f) * .12f * Lips;
                    Delta.Y -= .45f * FineNose;
                    Delta.X -= P.X * .10f * FineNose;
                }
                Delta *= EyeSafe * FaceOnly;
                if (StyleVersion >= 8)
                {
                    // Carry the illustrated taper around the side of the jaw,
                    // rather than only compressing the front-facing chin.
                    const float SideFace = FMath::SmoothStep(-1.f, 6.f, P.Y) * FaceOnly;
                    Delta.X -= P.X * .075f * Bell(P.Z, 155.1f, 3.f) * SideFace * EyeSafe;
                    Delta.Y -= .22f * FineNose * EyeSafe;
                    Delta.X -= P.X * .18f * Bell(P.Z, 158.1f, 1.1f) * Bell(P.X, 0.f, 2.4f) * Front * EyeSafe;
                    Delta.X -= P.X * .10f * Lips * EyeSafe;
                    Delta.Z -= (P.Z - 155.4f) * .15f * Lips * EyeSafe;
                    // A restrained upturn follows both inner and outer lip
                    // surfaces. Speech and expression controls remain additive.
                    Delta.Z += .24f * Bell(FMath::Abs(P.X), 2.5f, .9f) * Bell(P.Z, 155.5f, .75f) * Front;
                }
                if (StyleVersion >= 9)
                {
                    // Give the chin a smaller point while retaining its height
                    // and the tested jaw opening. Keep the V8 eye fit intact.
                    const float ChinTip = Bell(P.Z, 152.8f, 1.6f) * Bell(P.X, 0.f, 3.f) * Front * FaceOnly;
                    Delta.X -= P.X * .16f * ChinTip;
                    Delta.X -= P.X * .06f * Lips * EyeSafe;
                }
                if (StyleVersion >= 10)
                {
                    // Quiet the rounded lower-cheek and lip projection while
                    // keeping the eye fit, chin height and jaw controls intact.
                    const float LowerCheek = Bell(FMath::Abs(P.X), 5.6f, 2.1f) *
                        Bell(P.Z, 158.9f, 2.1f) * Front * FaceOnly * EyeSafe;
                    Delta.X -= P.X * .045f * LowerCheek;
                    Delta.Y -= .18f * LowerCheek;
                    Delta.Y -= .10f * Lips * EyeSafe;
                }
                if (StyleVersion >= 11)
                {
                    // A quiet, unequal corner lift gives the illustrated face
                    // a confident rest shape. The same field reaches inner and
                    // outer lips; original speech/expression curves stay additive.
                    const float Corner = Bell(FMath::Abs(P.X), 2.65f, .95f) *
                        Bell(P.Z, 155.45f, .8f) * Front * FaceOnly * EyeSafe;
                    Delta.Z += (P.X > 0.f ? .16f : .075f) * Corner;
                    // Flatten the lower cheek transition and narrow the nasal
                    // base without changing the tested eye or jaw reference frame.
                    const float CheekPlane = Bell(FMath::Abs(P.X), 5.8f, 1.8f) *
                        Bell(P.Z, 157.4f, 1.7f) * Front * FaceOnly * EyeSafe;
                    Delta.X -= P.X * .035f * CheekPlane;
                    Delta.Y -= .10f * CheekPlane;
                    const float NoseBase = Bell(P.Z, 158.5f, 1.1f) * FineNose * EyeSafe;
                    Delta.X -= P.X * .08f * NoseBase;
                }
                if (StyleVersion >= 7)
                {
                    // Enlarge the eye surface and surrounding lids together,
                    // around their original centers. Keep depth and all gaze/
                    // lid pivots unchanged; native blink/gaze checks validate fit.
                    const float EyeRegion = (1.f - FMath::SmoothStep(1.8f, 3.1f, EyeDistance)) * Front;
                    const float EyeX = FMath::Sign(P.X) * 3.17f;
                    Delta.X += (P.X - EyeX) * (StyleVersion >= 8 ? .26f : .18f) * EyeRegion;
                    Delta.Z += (P.Z - 162.33f) * (StyleVersion >= 8 ? .23f : .13f) * EyeRegion;
                    if (StyleVersion >= 8)
                        Delta.Z += (FMath::Abs(P.X) - 3.17f) * .12f * EyeRegion;
                }
            }
            const float Limit = StyleVersion >= 7 ? 2.8f : 2.f;
            if (Delta.ContainsNaN() || Delta.Size() > Limit) return false;
            Deltas[Vertex] = Delta;
        }
        if (!FaceCopy->CommitMeshDescription(LOD)) return false;
    }
    FaceCopy->PostEditChange();
    FaceCopy->MarkPackageDirty();
    return true;
#else
    return false;
#endif
}

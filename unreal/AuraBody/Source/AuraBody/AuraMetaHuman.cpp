#include "AuraMetaHuman.h"
#include "AuraAppearance.h"
#include "AuraWardrobe.h"
#include "AuraWardrobeTransform.h"
#include "AuraHairDynamics.h"
#include "AuraBehaviorComponent.h"
#include "AuraRigActor.h"
#include "AuraPaths.h"
#include "AuraPresenceMotion.h"
#include "Animation/AnimInstanceProxy.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"

namespace
{
class FAuraMetaHumanProxy : public FAnimInstanceProxy
{
public:
    FAuraMetaHumanProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance),
        bRebuildEveryFrame(FParse::Param(FCommandLine::Get(), TEXT("AuraRebuildRetargetCache"))) {}
    TArray<FTransform> LocalPose;
    TWeakObjectPtr<const USkeletalMesh> CachedSource;
    TWeakObjectPtr<const USkeletalMesh> CachedTarget;
    TArray<FTransform> SourceReference;
    TArray<FTransform> TargetReference;
    TArray<FTransform> TargetLocal;
    TArray<FTransform> ComponentPose;
    TArray<int32> SourceIndices;
    TArray<int32> ParentIndices;
    int32 PelvisIndex = INDEX_NONE;
    bool bRebuildEveryFrame = false;
    float Jaw = 0;
    float Smile = 0;
    float Curious = 0;
    float Concerned = 0;
    float Blink = 0;
    FAuraMouthMotion MouthMotion;
    FAuraBlinkMotion BlinkMotion;
    FVector2D EyeGaze = FVector2D::ZeroVector;
    bool bFace = false;
    bool bStyledFace = false;
    bool bIllustratedEyes = false;
    bool bGraphicFace = false;

    virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override
    {
        FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
        const double UpdateStarted = FPlatformTime::Seconds();
        UAuraMetaHumanAnim* Anim = CastChecked<UAuraMetaHumanAnim>(Instance);
        bFace = Anim->bFace;
        const auto* State = Anim->Behavior.Get();
        const bool Active = State && State->bConnected && !State->bPaused;
        if (Active && bFace)
        {
            if (const AAuraRigActor* Driver = Cast<AAuraRigActor>(State->GetOwner()))
                EyeGaze = FMath::Lerp(EyeGaze, Driver->GetEyeGazeDegrees(), 1.f - FMath::Exp(-14.f * DeltaSeconds));
        }
        Jaw = MouthMotion.Update(Active ? State->MouthOpen : 0, DeltaSeconds, Active);
        // Blend expression changes; pause/input loss clears all facial activity.
        auto Blend = [Active, DeltaSeconds](float Current, float Target)
        { return Active ? FMath::Lerp(Current, Target, 1.f - FMath::Exp(-6.f * DeltaSeconds)) : 0.f; };
        Smile = Blend(Smile, Active && State->Expression == TEXT("happy") ? State->ExpressionIntensity : 0);
        Curious = Blend(Curious, Active && State->Expression == TEXT("curious") ? State->ExpressionIntensity : 0);
        Concerned = Blend(Concerned, Active && State->Expression == TEXT("concerned") ? State->ExpressionIntensity : 0);
        Blink = BlinkMotion.Update(DeltaSeconds, Active);
        const USkeletalMesh* TargetMesh = GetSkelMeshComponent()->GetSkeletalMeshAsset();
        const USkinnedMeshComponent* Source = Anim->PoseSource;
        const USkeletalMesh* SourceMesh = Source ? Cast<USkeletalMesh>(Source->GetSkinnedAsset()) : nullptr;
        if (!TargetMesh || !SourceMesh) { LocalPose.Reset(); return; }
        const FReferenceSkeleton& TargetRef = TargetMesh->GetRefSkeleton();
        const FReferenceSkeleton& SourceRef = SourceMesh->GetRefSkeleton();
        const TArray<FTransform>& SourcePose = Source->GetComponentSpaceTransforms();
        if (bRebuildEveryFrame || CachedSource.Get() != SourceMesh || CachedTarget.Get() != TargetMesh ||
            SourceReference.Num() != SourceRef.GetNum() || TargetLocal.Num() != TargetRef.GetNum())
        {
            CachedSource = SourceMesh;
            CachedTarget = TargetMesh;
            bStyledFace = bFace && TargetMesh->FindMorphTarget(TEXT("AuraStealthFace"));
            bIllustratedEyes = bStyledFace && (TargetMesh->GetFName() == TEXT("SK_StealthFace_V3") ||
                TargetMesh->GetFName() == TEXT("SK_StealthFace_V4") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V5") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V6") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V7") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V8") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V9") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V10") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V11"));
            bGraphicFace = bStyledFace && (TargetMesh->GetFName() == TEXT("SK_StealthFace_V7") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V8") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V9") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V10") || TargetMesh->GetFName() == TEXT("SK_StealthFace_V11"));
            SourceReference = SourceRef.GetRefBonePose();
            for (int32 I = 0; I < SourceReference.Num(); ++I)
            {
                const int32 Parent = SourceRef.GetParentIndex(I);
                if (Parent != INDEX_NONE) SourceReference[I] *= SourceReference[Parent];
            }
            TargetLocal = TargetRef.GetRefBonePose();
            TargetReference = TargetLocal;
            ParentIndices.SetNum(TargetLocal.Num());
            SourceIndices.SetNum(TargetLocal.Num());
            ComponentPose.SetNum(TargetLocal.Num());
            PelvisIndex = TargetRef.FindBoneIndex(TEXT("pelvis"));
            for (int32 I = 0; I < TargetLocal.Num(); ++I)
            {
                ParentIndices[I] = TargetRef.GetParentIndex(I);
                SourceIndices[I] = SourceRef.FindBoneIndex(TargetRef.GetBoneName(I));
                if (ParentIndices[I] != INDEX_NONE) TargetReference[I] *= TargetReference[ParentIndices[I]];
            }
            ++Anim->RetargetCacheBuilds;
        }
        LocalPose = TargetLocal;
        for (int32 I = 0; I < LocalPose.Num(); ++I)
        {
            const int32 Parent = ParentIndices[I];
            ComponentPose[I] = Parent == INDEX_NONE ? LocalPose[I] : LocalPose[I] * ComponentPose[Parent];
            const int32 SourceIndex = SourceIndices[I];
            if (SourcePose.IsValidIndex(SourceIndex) && SourceReference.IsValidIndex(SourceIndex))
            {
                // Retarget rotation deltas, preserving this character's proportions.
                const FQuat Delta = SourcePose[SourceIndex].GetRotation() * SourceReference[SourceIndex].GetRotation().Inverse();
                ComponentPose[I].SetRotation((Delta * TargetReference[I].GetRotation()).GetNormalized());
                if (I == PelvisIndex)
                    ComponentPose[I].AddToTranslation(SourcePose[SourceIndex].GetTranslation() - SourceReference[SourceIndex].GetTranslation());
            }
            LocalPose[I] = Parent == INDEX_NONE ? ComponentPose[I] : ComponentPose[I].GetRelativeTransform(ComponentPose[Parent]);
        }
        Anim->PoseUpdateUs = (FPlatformTime::Seconds() - UpdateStarted) * 1000000;
    }

    virtual bool Evaluate(FPoseContext& Output) override
    {
        Output.ResetToRefPose();
        const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
        for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
        {
            const int32 MeshIndex = Bones.MakeMeshPoseIndex(Index).GetInt();
            if (LocalPose.IsValidIndex(MeshIndex)) Output.Pose[Index] = LocalPose[MeshIndex];
        }
        if (bFace)
        {
            if (bStyledFace) Output.Curve.Set(TEXT("AuraStealthFace"), 1.f);
            // MetaHuman's existing post-process RigLogic consumes these GUI curves.
            Output.Curve.Set(TEXT("CTRL_expressions_jawOpen"), Jaw);
            Output.Curve.Set(TEXT("CTRL_expressions_mouthCornerPullL"), Smile);
            Output.Curve.Set(TEXT("CTRL_expressions_mouthCornerPullR"), Smile);
            Output.Curve.Set(TEXT("CTRL_expressions_eyeCheekRaiseL"), Smile * .45f);
            Output.Curve.Set(TEXT("CTRL_expressions_eyeCheekRaiseR"), Smile * .45f);
            Output.Curve.Set(TEXT("CTRL_expressions_browRaiseInL"), Curious * .6f + Concerned * .7f);
            Output.Curve.Set(TEXT("CTRL_expressions_browRaiseInR"), Curious * .25f + Concerned * .7f);
            Output.Curve.Set(TEXT("CTRL_expressions_browRaiseOuterL"), Curious * .65f);
            Output.Curve.Set(TEXT("CTRL_expressions_browRaiseOuterR"), Curious * .15f);
            Output.Curve.Set(TEXT("CTRL_expressions_browDownL"), Concerned * .3f);
            Output.Curve.Set(TEXT("CTRL_expressions_browDownR"), Concerned * .3f);
            Output.Curve.Set(TEXT("CTRL_expressions_mouthCornerDepressL"), Concerned * .4f);
            Output.Curve.Set(TEXT("CTRL_expressions_mouthCornerDepressR"), Concerned * .4f);
            Output.Curve.Set(TEXT("CTRL_expressions_eyeBlinkL"), Blink);
            Output.Curve.Set(TEXT("CTRL_expressions_eyeBlinkR"), Blink);
            if (bIllustratedEyes)
            {
                // Use the existing lid rig for a slightly more open illustrated
                // eye. Yield completely to the closing blink.
                const float OpenEye = (bGraphicFace ? .30f : .16f) * FMath::Square(1.f - Blink);
                Output.Curve.Set(TEXT("CTRL_expressions_eyeWidenL"), OpenEye);
                Output.Curve.Set(TEXT("CTRL_expressions_eyeWidenR"), OpenEye);
            }
            for (const TCHAR* Side : {TEXT("L"), TEXT("R")})
            {
                auto EyeCurve = [&Output, Side](const TCHAR* Direction, float Value)
                { Output.Curve.Set(FName(*(FString(TEXT("CTRL_expressions_eyeLook")) + Direction + Side)), Value); };
                EyeCurve(TEXT("Right"), FMath::Max(0.f, static_cast<float>(EyeGaze.X)) / 30.f);
                EyeCurve(TEXT("Left"), FMath::Max(0.f, static_cast<float>(-EyeGaze.X)) / 30.f);
                EyeCurve(TEXT("Up"), FMath::Max(0.f, static_cast<float>(EyeGaze.Y)) / 30.f);
                EyeCurve(TEXT("Down"), FMath::Max(0.f, static_cast<float>(-EyeGaze.Y)) / 30.f);
            }
        }
        return true;
    }
};
}

FAnimInstanceProxy* UAuraMetaHumanAnim::CreateAnimInstanceProxy() { return new FAuraMetaHumanProxy(this); }
void UAuraMetaHumanAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) { delete Proxy; }

UAuraMetaHuman::UAuraMetaHuman()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

void UAuraMetaHuman::BeginPlay()
{
    Super::BeginPlay();
    AAuraRigActor* Driver = Cast<AAuraRigActor>(GetOwner());
    if (!Driver || !Driver->bRigReady) return;
    UClass* Class = LoadClass<AActor>(nullptr, TEXT("/Game/MetaHumans/AuraPrototype_Ada/BP_AuraPrototype_Ada.BP_AuraPrototype_Ada_C"));
    if (!Class) { UE_LOG(LogTemp, Error, TEXT("Aura MetaHuman: assemble and audit the local prototype first")); return; }
    Character = GetWorld()->SpawnActor<AActor>(Class, Driver->GetActorTransform());
    if (!Character) return;
    Character->AttachToActor(Driver, FAttachmentTransformRules::KeepWorldTransform);
    // The assembled MetaHuman faces +Y; stage actors face +X.
    Character->SetActorRelativeRotation(FRotator(0, -90, 0));
    TArray<USkeletalMeshComponent*> Meshes;
    Character->GetComponents(Meshes);
    for (USkeletalMeshComponent* Mesh : Meshes)
    {
        if (Mesh->GetFName() == TEXT("Body")) Body = Mesh;
        if (Mesh->GetFName() == TEXT("Face")) Face = Mesh;
    }
    if (!Body || !Face || Body->GetNumBones() < 20 || Face->GetBoneIndex(TEXT("FACIAL_C_Jaw")) == INDEX_NONE)
    {
        UE_LOG(LogTemp, Error, TEXT("Aura MetaHuman: required body/face skeleton missing"));
        Character->Destroy();
        return;
    }
    Driver->Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    PrepareAuraFace(Face);
    const int32 PreviousBodyLOD = Body->GetForcedLOD();
    USkeletalMesh* PreviousBody = PrepareAuraWardrobeBody(Body);
    const auto InitializePose = [&](USkeletalMeshComponent* Mesh)
    {
        Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Mesh->bEnableUpdateRateOptimizations = false;
        Mesh->SetAnimInstanceClass(UAuraMetaHumanAnim::StaticClass());
        UAuraMetaHumanAnim* Anim = CastChecked<UAuraMetaHumanAnim>(Mesh->GetAnimInstance());
        Anim->PoseSource = Mesh == Body ? static_cast<USkinnedMeshComponent*>(Driver->Body.Get()) : Body.Get();
        Anim->Behavior = Driver->Behavior;
        Anim->bFace = Mesh == Face;
        Mesh->AddTickPrerequisiteComponent(Anim->PoseSource);
    };
    for (USkeletalMeshComponent* Mesh : {Body.Get(), Face.Get()}) InitializePose(Mesh);
    if (!ApplyAuraWardrobe(Character, Body) && PreviousBody)
    {
        // Registration can still fail after preflight. Keep the original
        // assembled outfit paired with its original rendered body surface.
        Body->SetSkeletalMesh(PreviousBody);
        Body->SetForcedLOD(PreviousBodyLOD);
        InitializePose(Body);
        UE_LOG(LogTemp, Display, TEXT("Aura wardrobe: restored original body after outfit setup failed"));
    }
    ApplyAuraAppearance(Character);
    auto* HairMotion = NewObject<UAuraHairDynamics>(Driver);
    Driver->AddInstanceComponent(HairMotion);
    HairMotion->Initialize(Character, Face, Driver->Behavior);
    HairMotion->RegisterComponent();
    auto* Wardrobe = NewObject<UAuraWardrobeTransform>(Driver);
    Driver->AddInstanceComponent(Wardrobe);
    Wardrobe->Initialize(Character, Body, Driver->Behavior);
    Wardrobe->RegisterComponent();
    Driver->Body->SetVisibility(false, false);
    AddTickPrerequisiteComponent(Face);
    bReady = true;
    StartedAt = FPlatformTime::Seconds();
    if (FParse::Param(FCommandLine::Get(), TEXT("AuraTelemetry")))
    {
        TelemetryPath = FPaths::Combine(AuraDataDirectory(), TEXT("metahuman-runtime.jsonl"));
        IFileManager::Get().MakeDirectory(*FPaths::GetPath(TelemetryPath), true);
        FFileHelper::SaveStringToFile(TEXT(""), *TelemetryPath);
    }
    UE_LOG(LogTemp, Display, TEXT("Aura MetaHuman: live adapter ready (%d body / %d face bones)"), Body->GetNumBones(), Face->GetNumBones());
}

void UAuraMetaHuman::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Dt, TickType, TickFunction);
    const double Now = FPlatformTime::Seconds();
    if (!bReady || TelemetryPath.IsEmpty() || Now - StartedAt > 120 || Now - LastSample < .1) return;
    LastSample = Now;
    auto Driver = CastChecked<AAuraRigActor>(GetOwner());
    TSharedRef<FJsonObject> Data = MakeShared<FJsonObject>();
    Data->SetNumberField(TEXT("elapsed_s"), Now - StartedAt);
    Data->SetBoolField(TEXT("connected"), Driver->Behavior->bConnected);
    Data->SetBoolField(TEXT("paused"), Driver->Behavior->bPaused);
    Data->SetNumberField(TEXT("mouth"), Driver->Behavior->MouthOpen);
    Data->SetNumberField(TEXT("jaw_curve"), Face->GetAnimInstance()->GetCurveValue(TEXT("CTRL_expressions_jawOpen")));
    Data->SetStringField(TEXT("face_asset"), Face->GetSkeletalMeshAsset()->GetPathName());
    Data->SetNumberField(TEXT("face_style_curve"), Face->GetAnimInstance()->GetCurveValue(TEXT("AuraStealthFace")));
    for (USkeletalMeshComponent* Mesh : {Body.Get(), Face.Get()})
    {
        const UAuraMetaHumanAnim* Anim = CastChecked<UAuraMetaHumanAnim>(Mesh->GetAnimInstance());
        Data->SetNumberField(Mesh == Body ? TEXT("body_pose_us") : TEXT("face_pose_us"), Anim->PoseUpdateUs);
        Data->SetNumberField(Mesh == Body ? TEXT("body_cache_builds") : TEXT("face_cache_builds"), Anim->RetargetCacheBuilds);
    }
    for (const TCHAR* Bone : {TEXT("FACIAL_L_Eye"), TEXT("FACIAL_R_Eye"), TEXT("FACIAL_L_EyelidUpperA")})
    {
        const FQuat Rotation = Face->GetSocketTransform(FName(Bone), RTS_ParentBoneSpace).GetRotation();
        TArray<TSharedPtr<FJsonValue>> Values;
        for (double Value : {Rotation.X, Rotation.Y, Rotation.Z, Rotation.W}) Values.Add(MakeShared<FJsonValueNumber>(Value));
        Data->SetArrayField(FString(Bone) == TEXT("FACIAL_L_EyelidUpperA") ? TEXT("eyelid_upper_rotation") : Bone, Values);
    }
    for (const TCHAR* Curve : {TEXT("browRaiseOuterL"), TEXT("mouthCornerPullL"), TEXT("mouthCornerDepressL"), TEXT("eyeBlinkL"), TEXT("eyeWidenL")})
        Data->SetNumberField(Curve, Face->GetAnimInstance()->GetCurveValue(FName(*(FString(TEXT("CTRL_expressions_")) + Curve))));
    for (const TCHAR* Bone : {TEXT("FACIAL_L_LipCorner"), TEXT("FACIAL_L_EyelidUpperA")})
    {
        const FVector Position = Face->GetSocketTransform(FName(Bone), RTS_ParentBoneSpace).GetLocation();
        TArray<TSharedPtr<FJsonValue>> Coordinates;
        for (double Value : {Position.X, Position.Y, Position.Z}) Coordinates.Add(MakeShared<FJsonValueNumber>(Value));
        Data->SetArrayField(Bone, Coordinates);
    }
    Data->SetNumberField(TEXT("jaw_z"), Face->GetBoneLocation(TEXT("FACIAL_C_Jaw"), EBoneSpaces::ComponentSpace).Z);
    Data->SetNumberField(TEXT("jaw_angle"), Face->GetSocketTransform(TEXT("FACIAL_C_Jaw"), RTS_ParentBoneSpace).Rotator().Pitch);
    const FQuat JawRotation = Face->GetSocketTransform(TEXT("FACIAL_C_Jaw"), RTS_ParentBoneSpace).GetRotation();
    Data->SetNumberField(TEXT("jaw_rotation_degrees"), FMath::RadiansToDegrees(JawRotation.AngularDistance(FQuat::Identity)));
    Data->SetNumberField(TEXT("wrist_z"), Body->GetBoneLocation(TEXT("hand_r"), EBoneSpaces::ComponentSpace).Z);
    Data->SetNumberField(TEXT("x"), Character->GetActorLocation().X);
    FString Line;
    auto Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Line);
    FJsonSerializer::Serialize(Data, Writer);
    FFileHelper::SaveStringToFile(Line + TEXT("\n"), *TelemetryPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,
        &IFileManager::Get(), FILEWRITE_Append);
}

#include "AuraRigActor.h"
#include "AuraBehaviorComponent.h"
#include "AuraPaths.h"
#include "AuraPresenceMotion.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

AAuraRigActor::AAuraRigActor()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("StageRoot"));
    Body = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("RiggedBody"));
    Body->SetupAttachment(RootComponent);
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Body->SetRelativeRotation(FRotator(0, -90, 0));
    Behavior = CreateDefaultSubobject<UAuraBehaviorComponent>(TEXT("Behavior"));
    IdleSource = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("IdleAnimationSource"));
    WalkSource = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("WalkAnimationSource"));
    for (USkeletalMeshComponent* Source : {IdleSource.Get(), WalkSource.Get()})
    {
        Source->SetupAttachment(RootComponent);
        Source->SetVisibility(false);
        Source->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Source->PrimaryComponentTick.bStartWithTickEnabled = false;
        Source->bEnableUpdateRateOptimizations = false;
        Source->SetDisablePostProcessBlueprint(true);
    }
}

void AAuraRigActor::BeginPlay()
{
    Super::BeginPlay();
    StageOrigin = GetActorLocation();
    AddTickPrerequisiteComponent(Behavior);
    Body->AddTickPrerequisiteActor(this);
    StartedAt = FPlatformTime::Seconds();
    bTelemetry = FParse::Param(FCommandLine::Get(), TEXT("AuraTelemetry"));
    if (bTelemetry)
    {
        TelemetryPath = FPaths::Combine(AuraDataDirectory(), TEXT("runtime.jsonl"));
        IFileManager::Get().MakeDirectory(*FPaths::GetPath(TelemetryPath), true);
        FFileHelper::SaveStringToFile(TEXT(""), *TelemetryPath);
    }
    USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *SkeletalMeshPath);
    if (!Mesh)
    {
        RigError = FString::Printf(TEXT("Missing skeletal mesh: %s. Run tools/unreal_body.py prepare."), *SkeletalMeshPath);
        UE_LOG(LogTemp, Error, TEXT("Aura: %s"), *RigError);
        return;
    }
    Body->SetSkinnedAssetAndUpdate(Mesh);
    const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
    ReferenceLocal = Skeleton.GetRefBonePose();
    BoneCount = ReferenceLocal.Num();
    Pose.SetNum(BoneCount);
    for (int32 Index = 0; Index < BoneCount; ++Index)
    {
        BoneNames.Add(Skeleton.GetBoneName(Index));
        Parents.Add(Skeleton.GetParentIndex(Index));
    }
    for (const FName Required : {FName("pelvis"), FName("head"), FName("upperarm_r"), FName("thigh_l"), FName("thigh_r")})
    {
        if (Skeleton.FindBoneIndex(Required) == INDEX_NONE)
        {
            RigError = FString::Printf(TEXT("Mannequin harness requires bone %s"), *Required.ToString());
            UE_LOG(LogTemp, Error, TEXT("Aura: %s"), *RigError);
            return;
        }
    }
    bRigReady = true;
    UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle"));
    UAnimSequence* Walk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd.MF_Unarmed_Walk_Fwd"));
    if (Idle && Walk && Idle->GetSkeleton() == Mesh->GetSkeleton() && Walk->GetSkeleton() == Mesh->GetSkeleton())
    {
        for (USkeletalMeshComponent* Source : {IdleSource.Get(), WalkSource.Get()})
        {
            Source->SetSkeletalMeshAsset(Mesh);
            Source->SetComponentTickEnabled(false);
            Source->PlayAnimation(Source == IdleSource ? Idle : Walk, true);
        }
        bAuthoredMotion = true;
        UE_LOG(LogTemp, Display, TEXT("Aura: authored idle and walk clips ready"));
    }
    else UE_LOG(LogTemp, Warning, TEXT("Aura: compatible idle/walk clips missing; using procedural fallback. Run prepare."));
    UE_LOG(LogTemp, Display, TEXT("Aura: rig ready, %d bones, %s"), BoneCount, *Mesh->GetName());
    UpdatePose(0);
}

void AAuraRigActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    RecordSample(DeltaSeconds);
    if (!bRigReady) return;
    // A disconnected or paused producer holds the complete pose and position.
    if (!Behavior->bConnected || Behavior->bPaused) return;
    const FVector Target = StageOrigin + Behavior->PositionCm;
    const FVector Step = Target - GetActorLocation();
    SetActorLocation(FMath::VInterpTo(GetActorLocation(), Target, DeltaSeconds, 12));
    if (Behavior->bMoving && Step.SizeSquared2D() > 1)
        SetActorRotation(FMath::RInterpTo(GetActorRotation(), Step.Rotation(), DeltaSeconds, 5));
    else if (!Behavior->bMoving)
        SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator::ZeroRotator, DeltaSeconds, 3));
    MotionTime += FMath::Min(DeltaSeconds, .1f);
    UpdatePose(DeltaSeconds);
}

FVector2D AAuraRigActor::GetEyeGazeDegrees() const
{
    const FVector Look = GetActorTransform().InverseTransformPosition(StageOrigin + Behavior->GazeTargetCm) - FVector(0, 0, 160);
    if (Look.SizeSquared() < 1) return FVector2D::ZeroVector;
    const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X));
    const float Pitch = FMath::RadiansToDegrees(FMath::Atan2(Look.Z, Look.Size2D()));
    // Eyes lead the slower head, then settle as the head catches up.
    return FVector2D(FMath::Clamp(FRotator::NormalizeAxis(Yaw - GazeYaw), -20.f, 20.f),
        FMath::Clamp(Pitch - GazePitch, -12.f, 12.f));
}

void AAuraRigActor::UpdatePose(float DeltaSeconds)
{
    if (bAuthoredMotion)
    {
        for (USkeletalMeshComponent* Source : {IdleSource.Get(), WalkSource.Get()})
        {
            // Evaluate synchronously only when this driver advances, with no
            // independent component ticks or animation time changes during pause.
            Source->TickAnimation(DeltaSeconds, false);
            Source->RefreshBoneTransforms(nullptr);
        }
    }
    const TArrayView<const FTransform> IdlePose = IdleSource->GetBoneSpaceTransformsView();
    const TArrayView<const FTransform> WalkPose = WalkSource->GetBoneSpaceTransformsView();
    const bool UseAuthored = bAuthoredMotion && IdlePose.Num() == BoneCount && WalkPose.Num() == BoneCount;
    bAuthoredPoseApplied = UseAuthored;
    WalkWeight = FMath::FInterpTo(WalkWeight, Behavior->bMoving ? 1.f : 0.f, DeltaSeconds, 7);
    WaveWeight = FMath::FInterpTo(WaveWeight, Behavior->Gesture == TEXT("wave") ? 1.f : 0.f, DeltaSeconds, 7);
    ExplainWeight = FMath::FInterpTo(ExplainWeight, Behavior->Gesture == TEXT("explain") ? 1.f : 0.f, DeltaSeconds, 5);
    const bool Nodding = Behavior->Gesture == TEXT("nod");
    if (Nodding && !bWasNodding && NodWeight < .01f) NodTime = 0;
    // Keep a fading nod's phase if it is retriggered, avoiding a restart snap.
    if (Nodding || NodWeight > .001f) NodTime += FMath::Min(DeltaSeconds, .1f);
    NodWeight = FMath::FInterpTo(NodWeight, Nodding ? 1.f : 0.f, DeltaSeconds, 7);
    bWasNodding = Nodding;
    const bool Attentive = Behavior->Posture == TEXT("attentive") || Behavior->Mode == TEXT("listening");
    AttentiveWeight = FMath::FInterpTo(AttentiveWeight, Attentive ? 1.f : 0.f, DeltaSeconds, 5);
    SpeakingWeight = FMath::FInterpTo(SpeakingWeight, Behavior->Mode == TEXT("speaking") ? 1.f : 0.f, DeltaSeconds, 4);
    const FVector Look = GetActorTransform().InverseTransformPosition(StageOrigin + Behavior->GazeTargetCm) - FVector(0, 0, 160);
    GazeYaw = FMath::FInterpTo(GazeYaw, FMath::Clamp(static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X))), -55.f, 55.f), DeltaSeconds, 4);
    GazePitch = FMath::FInterpTo(GazePitch, FMath::Clamp(static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Look.Z, Look.Size2D()))), -20.f, 25.f), DeltaSeconds, 4);
    const float Stride = FMath::Sin(MotionTime * 6) * WalkWeight;
    const float Breath = FMath::Sin(MotionTime * 1.8f);
    // Keep the authored stance/foot contacts. Settle the small idle layer under
    // deliberate cues and speech, instead of bobbing to every audio peak.
    const FAuraIdleMotion Idle = FAuraIdleMotion::Sample(MotionTime,
        (1.f - WalkWeight) * (1.f - .8f * WaveWeight) * (1.f - NodWeight) * (1.f - .45f * SpeakingWeight));
    for (int32 Index = 0; Index < BoneCount; ++Index)
    {
        const FName Name = BoneNames[Index];
        FTransform Local = ReferenceLocal[Index];
        if (UseAuthored)
        {
            Local.Blend(IdlePose[Index], WalkPose[Index], WalkWeight);
            // Movement remains owned by the semantic receiver, never clip root motion.
            if (Parents[Index] == INDEX_NONE) Local = ReferenceLocal[Index];
        }
        if (!UseAuthored && Name == TEXT("pelvis"))
            Local.AddToTranslation(FVector(0, 0, .5f * Breath + 1.2f * FMath::Abs(Stride)));
        Pose[Index] = Parents[Index] == INDEX_NONE ? Local : Local * Pose[Parents[Index]];
        FQuat Offset = FQuat::Identity;
        auto Rotate = [&Offset](FVector Axis, float Degrees)
        { Offset = FQuat(Axis, FMath::DegreesToRadians(Degrees)) * Offset; };
        // Mannequin mesh faces +Y before its -90-degree component rotation.
        if (Name == TEXT("spine_01")) Rotate(FVector::XAxisVector, 4.f * AttentiveWeight + (UseAuthored ? .2f * Idle.Breath : Breath * .7f));
        if (Name == TEXT("spine_03")) Rotate(FVector::XAxisVector, .3f * Idle.Breath);
        if (Name == TEXT("clavicle_l")) Rotate(FVector::YAxisVector, .18f * Idle.Breath);
        if (Name == TEXT("clavicle_r")) Rotate(FVector::YAxisVector, -.18f * Idle.Breath);
        if (Name == TEXT("head"))
        {
            Rotate(FVector::ZAxisVector, GazeYaw + Idle.HeadYaw);
            Rotate(FVector::XAxisVector, GazePitch + Idle.HeadPitch + FMath::Sin(NodTime * 8) * 10 * NodWeight);
            Rotate(FVector::YAxisVector, Idle.HeadRoll);
        }
        if (!UseAuthored && Name == TEXT("thigh_l")) Rotate(FVector::XAxisVector, Stride * 22);
        if (!UseAuthored && Name == TEXT("thigh_r")) Rotate(FVector::XAxisVector, -Stride * 22);
        if (!UseAuthored && Name == TEXT("calf_l")) Rotate(FVector::XAxisVector, -FMath::Max(0.f, Stride) * 28);
        if (!UseAuthored && Name == TEXT("calf_r")) Rotate(FVector::XAxisVector, -FMath::Max(0.f, -Stride) * 28);
        if (Name == TEXT("upperarm_l"))
        {
            if (!UseAuthored) Rotate(FVector::YAxisVector, 35);
            if (!UseAuthored) Rotate(FVector::XAxisVector, -Stride * 12);
        }
        if (Name == TEXT("upperarm_r"))
        {
            // A small open forearm gesture for explanation; unlike the wave,
            // it stays below shoulder level and leaves the stance grounded.
            Rotate(FVector::YAxisVector, (UseAuthored ? 0 : -35) + 110 * WaveWeight + 22 * ExplainWeight);
            Rotate(FVector::XAxisVector, -12 * ExplainWeight);
            if (!UseAuthored) Rotate(FVector::XAxisVector, Stride * 12 * (1 - WaveWeight));
        }
        if (Name == TEXT("lowerarm_r")) Rotate(FVector::YAxisVector, 35 * WaveWeight + 55 * ExplainWeight);
        if (Name == TEXT("hand_r"))
        {
            Rotate(FVector::YAxisVector, FMath::Sin(MotionTime * 10) * 18 * WaveWeight + 8 * ExplainWeight);
            // Turn the palm around the posed forearm, not the stage vertical.
            const FVector ForearmAxis = (Pose[Index].GetTranslation() - Pose[Parents[Index]].GetTranslation()).GetSafeNormal();
            Rotate(ForearmAxis, 65 * ExplainWeight);
        }
        Pose[Index].SetRotation((Offset * Pose[Index].GetRotation()).GetNormalized());
        // Write all local transforms together. Per-bone component-space setters
        // would use the previous frame's parent transforms while posing children.
        Body->BoneSpaceTransforms[Index] = Parents[Index] == INDEX_NONE ? Pose[Index]
            : Pose[Index].GetRelativeTransform(Pose[Parents[Index]]);
    }
    Body->MarkRefreshTransformDirty();
}

void AAuraRigActor::RecordSample(float DeltaSeconds)
{
    const double Now = FPlatformTime::Seconds();
    // Explicit development diagnostics, bounded to two minutes at 10 Hz.
    if (!bTelemetry || Now - StartedAt > 120) return;
    // Tick delta may be clamped by Unreal. Measure every actual interval, while
    // still writing only ten samples per second. Exclude the first three seconds.
    if (LastFrameAt > 0 && LastFrameAt - StartedAt >= 3)
    {
        const double Interval = Now - LastFrameAt;
        FrameIntervalTotal += Interval;
        FrameIntervalWorst = FMath::Max(FrameIntervalWorst, Interval);
        ++MeasuredFrames;
        if (Interval > .05) ++FramesOver50Ms;
    }
    LastFrameAt = Now;
    if (Now - LastSample < .1) return;
    LastSample = Now;
    TSharedRef<FJsonObject> Data = MakeShared<FJsonObject>();
    Data->SetNumberField(TEXT("elapsed_s"), Now - StartedAt);
    Data->SetNumberField(TEXT("frame_ms"), DeltaSeconds * 1000);
    Data->SetNumberField(TEXT("measured_frames"), MeasuredFrames);
    Data->SetNumberField(TEXT("frame_interval_total_s"), FrameIntervalTotal);
    Data->SetNumberField(TEXT("frame_interval_worst_ms"), FrameIntervalWorst * 1000);
    Data->SetNumberField(TEXT("frames_over_50ms"), FramesOver50Ms);
    Data->SetBoolField(TEXT("rig_ready"), bRigReady);
    Data->SetBoolField(TEXT("authored_motion"), bAuthoredMotion);
    Data->SetBoolField(TEXT("authored_pose_applied"), bAuthoredPoseApplied);
    if (bAuthoredMotion)
    {
        Data->SetNumberField(TEXT("idle_clip_time"), IdleSource->GetPosition());
        Data->SetNumberField(TEXT("walk_clip_time"), WalkSource->GetPosition());
    }
    Data->SetNumberField(TEXT("bones"), BoneCount);
    Data->SetBoolField(TEXT("connected"), Behavior->bConnected);
    Data->SetBoolField(TEXT("paused"), Behavior->bPaused);
    Data->SetStringField(TEXT("mode"), Behavior->Mode);
    Data->SetStringField(TEXT("gesture"), Behavior->Gesture);
    Data->SetStringField(TEXT("error"), Behavior->LastError);
    Data->SetNumberField(TEXT("mouth"), Behavior->MouthOpen);
    Data->SetNumberField(TEXT("x"), GetActorLocation().X);
    Data->SetNumberField(TEXT("y"), GetActorLocation().Y);
    Data->SetNumberField(TEXT("head_yaw"), GazeYaw);
    Data->SetNumberField(TEXT("wave_weight"), WaveWeight);
    Data->SetNumberField(TEXT("nod_weight"), NodWeight);
    Data->SetNumberField(TEXT("attentive_weight"), AttentiveWeight);
    Data->SetNumberField(TEXT("walk_weight"), WalkWeight);
    if (bRigReady)
    {
        const int32 Head = Body->GetBoneIndex(TEXT("head"));
        const FQuat HeadRotation = Body->BoneSpaceTransforms[Head].GetRotation();
        TArray<TSharedPtr<FJsonValue>> HeadComponents;
        for (double Value : {HeadRotation.X, HeadRotation.Y, HeadRotation.Z, HeadRotation.W})
            HeadComponents.Add(MakeShared<FJsonValueNumber>(Value));
        Data->SetArrayField(TEXT("head_local_rotation"), HeadComponents);
        Data->SetNumberField(TEXT("head_local_rotation_degrees"), FMath::RadiansToDegrees(
            HeadRotation.AngularDistance(ReferenceLocal[Head].GetRotation())));
        Data->SetNumberField(TEXT("right_hand_z"), Body->GetBoneLocationByName(TEXT("hand_r"), EBoneSpaces::WorldSpace).Z);
        Data->SetNumberField(TEXT("left_foot_z"), Body->GetBoneLocationByName(TEXT("foot_l"), EBoneSpaces::WorldSpace).Z);
        Data->SetNumberField(TEXT("pelvis_z"), Body->GetBoneLocationByName(TEXT("pelvis"), EBoneSpaces::WorldSpace).Z);
    }
    FString Line;
    TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
        TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Line);
    FJsonSerializer::Serialize(Data, Writer);
    FFileHelper::SaveStringToFile(Line + TEXT("\n"), *TelemetryPath,
        FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
}

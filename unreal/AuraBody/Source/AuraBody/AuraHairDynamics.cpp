#include "AuraHairDynamics.h"
#include "AuraBehaviorComponent.h"
#include "AuraPaths.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "KismetProceduralMeshLibrary.h"
#include "StaticMeshResources.h"
#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonSerializer.h"

namespace
{
void GeometryNormals(const TArray<FVector>& Positions, const TArray<int32>& Triangles, TArray<FVector>& Normals)
{
    Normals.Init(FVector::ZeroVector, Positions.Num());
    for (int32 T = 0; T < Triangles.Num(); T += 3)
    {
        const int32 A = Triangles[T], B = Triangles[T+1], C = Triangles[T+2];
        const FVector N = FVector::CrossProduct(Positions[C]-Positions[A], Positions[B]-Positions[A]);
        Normals[A] += N; Normals[B] += N; Normals[C] += N;
    }
    for (FVector& N : Normals) N = N.GetSafeNormal();
}
}

UAuraHairDynamics::UAuraHairDynamics()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

void UAuraHairDynamics::Initialize(AActor* Character, USkeletalMeshComponent* Face, UAuraBehaviorComponent* InBehavior)
{
    Behavior = InBehavior; Head = Face;
    StatusPath = FPaths::Combine(AuraDataDirectory(), TEXT("hair-status.json"));
    if (!Character || !Head || !Behavior || FParse::Param(FCommandLine::Get(), TEXT("AuraStaticHair")))
    { WriteStatus(); return; }
    TArray<UStaticMeshComponent*> Parts;
    Character->GetComponents(Parts);
    UStaticMeshComponent* Source = nullptr;
    for (auto* Part : Parts)
        if (Part->GetFName() == TEXT("AuraIllustratedHair")) Source = Part;
    UStaticMesh* Mesh = Source ? Source->GetStaticMesh() : nullptr;
    // Only prepared CPU-readable studies opt in. Earlier hair remains static.
    if (!Mesh || (Mesh->GetFName() != TEXT("SM_StealthHair_V8") && Mesh->GetFName() != TEXT("SM_StealthHair_V9") && Mesh->GetFName() != TEXT("SM_StealthHair_V10") && Mesh->GetFName() != TEXT("SM_StealthHair_V11") && Mesh->GetFName() != TEXT("SM_StealthHair_V12") && Mesh->GetFName() != TEXT("SM_StealthHair_V13") && Mesh->GetFName() != TEXT("SM_StealthHair_V14")) || !Mesh->bAllowCPUAccess ||
        !Mesh->GetRenderData() || Mesh->GetRenderData()->LODResources.IsEmpty() || Head->GetBoneIndex(TEXT("head")) == INDEX_NONE)
    { WriteStatus(); return; }
    const auto& LOD = Mesh->GetRenderData()->LODResources[0];
    for (int32 S = 0; S < Mesh->GetNumSections(0); ++S)
    {
        FAuraHairSection Surface;
        UKismetProceduralMeshLibrary::GetSectionFromStaticMesh(Mesh, 0, S, Surface.Rest,
            Surface.Triangles, Surface.SourceNormals, Surface.UVs, Surface.SourceTangents);
        if (Surface.Rest.IsEmpty() || Surface.Triangles.Num() % 3 || Surface.UVs.Num() != Surface.Rest.Num() ||
            Surface.SourceNormals.Num() != Surface.Rest.Num() || Surface.SourceTangents.Num() != Surface.Rest.Num())
        { Sections.Empty(); WriteStatus(); return; }
        for (int32 Index : Surface.Triangles)
            if (!Surface.Rest.IsValidIndex(Index)) { Sections.Empty(); WriteStatus(); return; }
        Surface.Scalp = LOD.Sections[S].MaterialIndex == 0;
        for (int32 V = 0; V < Surface.Rest.Num(); ++V)
        {
            if (Surface.Rest[V].ContainsNaN() || Surface.UVs[V].ContainsNaN())
            { Sections.Empty(); WriteStatus(); return; }
            const float Weight = FAuraHairMotion::TipWeight(Surface.UVs[V].Y, Surface.Scalp);
            Surface.Weights.Add(Weight);
            if (Weight == 0) ++PinnedVertices;
        }
        Surface.Positions = Surface.Rest;
        Surface.Normals = Surface.SourceNormals;
        Surface.Tangents = Surface.SourceTangents;
        GeometryNormals(Surface.Rest, Surface.Triangles, Surface.RestGeometryNormals);
        Vertices += Surface.Rest.Num();
        Sections.Add(MoveTemp(Surface));
    }
    if (Sections.IsEmpty() || PinnedVertices == 0) { WriteStatus(); return; }
    Hair = NewObject<UProceduralMeshComponent>(Character, TEXT("AuraMovingHair"));
    Character->AddInstanceComponent(Hair);
    Hair->SetupAttachment(Head, TEXT("head"));
    Hair->SetRelativeTransform(Source->GetRelativeTransform());
    Hair->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Hair->RegisterComponent();
    Pivot = Mesh->GetBoundingBox().GetCenter();
    for (int32 S = 0; S < Sections.Num(); ++S)
    {
        const auto& Surface = Sections[S];
        Hair->CreateMeshSection(S, Surface.Rest, Surface.Triangles, Surface.SourceNormals,
            Surface.UVs, TArray<FColor>(), Surface.SourceTangents, false);
        Hair->SetMaterial(S, Source->GetMaterial(LOD.Sections[S].MaterialIndex));
    }
    Source->SetVisibility(false);
    Source->SetCastShadow(false);
    AddTickPrerequisiteComponent(Head);
    AddTickPrerequisiteComponent(Behavior);
    Ready = true;
    WriteStatus();
    UE_LOG(LogTemp, Display, TEXT("Aura hair: bounded secondary motion ready (%d vertices, %d pinned)"), Vertices, PinnedVertices);
}

void UAuraHairDynamics::Apply()
{
    MaxOffset = RootOffset = 0; Signature = 0;
    for (int32 S = 0; S < Sections.Num(); ++S)
    {
        auto& Surface = Sections[S];
        if (Surface.Scalp) continue;
        for (int32 V = 0; V < Surface.Rest.Num(); ++V)
        {
            const FVector P = Motion.Deform(Surface.Rest[V], Pivot, Surface.Weights[V]);
            Surface.Positions[V] = P;
            const float Offset = FVector::Dist(P, Surface.Rest[V]);
            MaxOffset = FMath::Max(MaxOffset, Offset);
            if (Surface.Weights[V] == 0) RootOffset = FMath::Max(RootOffset, Offset);
            Signature += P.X * .31 + P.Y * .73 + P.Z * .11;
        }
        GeometryNormals(Surface.Positions, Surface.Triangles, Surface.Normals);
        for (int32 V = 0; V < Surface.Rest.Num(); ++V)
        {
            // Preserve imported smoothing at rest, including UV seams, and
            // rebuild only the bend's normal change in linear time.
            FVector& N = Surface.Normals[V];
            N = (Surface.SourceNormals[V] + N - Surface.RestGeometryNormals[V]).GetSafeNormal();
            Surface.Tangents[V].TangentX = FVector::VectorPlaneProject(Surface.SourceTangents[V].TangentX, N).GetSafeNormal();
        }
        Hair->UpdateMeshSection(S, Surface.Positions, Surface.Normals, Surface.UVs, TArray<FColor>(), Surface.Tangents);
    }
}

void UAuraHairDynamics::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Dt, TickType, TickFunction);
    if (!Ready) return;
    const double Start = FPlatformTime::Seconds();
    Motion.Update(Hair->GetComponentTransform(), Dt, Behavior->bConnected, Behavior->bPaused);
    if (!Behavior->bPaused || !Behavior->bConnected) Apply();
    UpdateMicros = (FPlatformTime::Seconds() - Start) * 1e6;
    if (Start - LastStatus >= .1) { WriteStatus(); LastStatus = Start; }
}

void UAuraHairDynamics::WriteStatus()
{
    if (StatusPath.IsEmpty()) return;
    auto Data = MakeShared<FJsonObject>();
    Data->SetBoolField(TEXT("available"), Ready);
    Data->SetBoolField(TEXT("paused"), Behavior && Behavior->bPaused);
    Data->SetBoolField(TEXT("connected"), Behavior && Behavior->bConnected);
    Data->SetNumberField(TEXT("vertices"), Vertices);
    Data->SetNumberField(TEXT("pinned_vertices"), PinnedVertices);
    Data->SetNumberField(TEXT("max_tip_offset_cm"), MaxOffset);
    Data->SetNumberField(TEXT("root_offset_cm"), RootOffset);
    Data->SetNumberField(TEXT("signature"), Signature);
    Data->SetNumberField(TEXT("resets"), Motion.Resets);
    Data->SetNumberField(TEXT("update_us"), UpdateMicros);
    FString Json;
    auto Writer = TJsonWriterFactory<>::Create(&Json);
    FJsonSerializer::Serialize(Data, Writer);
    FFileHelper::SaveStringToFile(Json, *StatusPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "ProceduralMeshComponent.h"
#include "AuraHairMotion.h"
#include "AuraHairDynamics.generated.h"

class UAuraBehaviorComponent;
class USkeletalMeshComponent;

struct FAuraHairSection
{
    TArray<FVector> Rest, Positions, SourceNormals, RestGeometryNormals, Normals;
    TArray<FVector2D> UVs;
    TArray<int32> Triangles;
    TArray<float> Weights;
    TArray<FProcMeshTangent> SourceTangents, Tangents;
    bool Scalp = false;
};

UCLASS()
class AURABODY_API UAuraHairDynamics : public UActorComponent
{
    GENERATED_BODY()
public:
    UAuraHairDynamics();
    void Initialize(AActor* Character, USkeletalMeshComponent* Face, UAuraBehaviorComponent* InBehavior);
    virtual void TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* TickFunction) override;
private:
    UPROPERTY() TObjectPtr<UAuraBehaviorComponent> Behavior;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Head;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Hair;
    TArray<FAuraHairSection> Sections;
    FAuraHairMotion Motion;
    FVector Pivot = FVector::ZeroVector;
    FString StatusPath;
    bool Ready = false;
    int32 Vertices = 0, PinnedVertices = 0;
    float MaxOffset = 0, RootOffset = 0;
    double Signature = 0, UpdateMicros = 0, LastStatus = 0;
    void Apply();
    void WriteStatus();
};

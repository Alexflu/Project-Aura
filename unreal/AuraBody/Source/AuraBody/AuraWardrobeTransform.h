#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AuraOutfitMotion.h"
#include "AuraClothPhysics.h"
#include "ProceduralMeshComponent.h"
#include "AuraWardrobeTransform.generated.h"

class UAuraBehaviorComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

struct FAuraGarmentSection
{
    int32 Part = 0, Section = 0;
    TArray<FVector> Rest, Positions, Normals;
    TArray<int32> Triangles;
    TArray<FVector2D> UVs;
    TArray<FProcMeshTangent> Tangents;
};

struct FAuraClothBodyBinding
{
    int32 Bone = INDEX_NONE;
    FAuraClothCapsule Local;
};

UCLASS()
class AURABODY_API UAuraWardrobeTransform : public UActorComponent
{
    GENERATED_BODY()
public:
    UAuraWardrobeTransform();
    void Initialize(AActor* Character, USkeletalMeshComponent* Body, UAuraBehaviorComponent* InBehavior);
    virtual void TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
    bool IsTransforming() const { return Motion.Active; }
    int32 GetTransformationSerial() const { return Motion.Serial; }
private:
    UPROPERTY() TObjectPtr<UAuraBehaviorComponent> Behavior;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> CollisionBody;
    UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Parts;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Ribbons;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> RibbonMaterials;
    TArray<FTransform> Bases;
    TArray<FTransform> RibbonBases;
    FAuraOutfitMotion Motion;
    TArray<FAuraGarmentSection> Surfaces;
    float ClothClock = 0, MaxDeformation = 0, DeformationMicros = 0;
    double DeformationSignature = 0;
    int32 DeformingVertices = 0;
    FAuraClothPhysics Cloth[2];
    TArray<FAuraClothBodyBinding> BodyBindings;
    TArray<FAuraClothCapsule> CollisionShapes;
    bool PhysicsReady = false, LastConnected = false;
    float PhysicsDt = 0, RenderPenetration = 0;
    int32 RenderContacts = 0;
    bool Available = false;
    FString RequestPath, StatusPath, RequestId, ActiveRequestId, Result = TEXT("idle"), Error;
    TArray<FString> SeenRequests;
    double LastRead = 0, LastStatus = 0;
    void ReadRequest(bool Prime = false);
    void ApplyClothing();
    void WriteStatus();
    void InitializePhysics();
    void UpdateCollisionShapes();
};

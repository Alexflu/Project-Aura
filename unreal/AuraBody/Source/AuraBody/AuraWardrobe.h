#pragma once
#include "CoreMinimal.h"

class AActor;
class USkeletalMesh;
class USkeletalMeshComponent;
struct FReferenceSkeleton;

bool IsAuraGarmentCompatible(const FReferenceSkeleton& Body, const FReferenceSkeleton& Garment, FString& Reason);
bool ResolveAuraStrikerFaceGarments(const TArray<FString>& BodyPaths, TArray<FString>& FacePaths, FString& Reason);
// Returns the previous body asset only when this attempt replaced it. The
// caller restores that asset if applying the preflighted outfit later fails.
USkeletalMesh* PrepareAuraWardrobeBody(USkeletalMeshComponent* Body);
bool ApplyAuraWardrobe(AActor* Character, USkeletalMeshComponent* Body);

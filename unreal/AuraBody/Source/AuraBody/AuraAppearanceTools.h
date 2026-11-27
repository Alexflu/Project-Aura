#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AuraAppearanceTools.generated.h"

class USkeletalMesh;

// Local authoring helper; never changes the live character or its source assets.
UCLASS()
class AURABODY_API UAuraAppearanceTools : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="Aura|Authoring")
    static USkeletalMesh* CreateFittedBodyReference();

    // Adds a small, reversible shape to a duplicated face, preserving its DNA,
    // topology, expression targets, skeleton and post-process animation class.
    UFUNCTION(BlueprintCallable, Category="Aura|Authoring")
    static bool AddStealthFaceMorph(USkeletalMesh* FaceCopy, int32 StyleVersion = 1);
};

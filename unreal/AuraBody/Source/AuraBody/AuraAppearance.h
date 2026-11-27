#pragma once

class AActor;
class USkeletalMeshComponent;

void PrepareAuraFace(USkeletalMeshComponent* Face);

// Runtime-only palette for the assembled prototype; never modifies source assets.
void ApplyAuraAppearance(AActor* Character);

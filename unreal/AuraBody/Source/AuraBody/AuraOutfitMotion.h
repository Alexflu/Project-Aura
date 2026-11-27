#pragma once
#include "CoreMinimal.h"

enum class EAuraOutfit : uint8 { Stealth, Mantle };

inline const TCHAR* AuraOutfitName(EAuraOutfit Outfit)
{ return Outfit == EAuraOutfit::Mantle ? TEXT("mantle") : TEXT("stealth"); }

// Clothing has its own clock. It never edits facial, speech or idle state.
struct FAuraOutfitMotion
{
    static constexpr float Duration = 3.2f;
    EAuraOutfit Current = EAuraOutfit::Stealth;
    EAuraOutfit Target = EAuraOutfit::Stealth;
    float Elapsed = 0;
    bool Active = false;
    int32 Serial = 0;

    bool Start(EAuraOutfit Next, bool Connected, bool Paused)
    {
        if (!Connected || Paused || Active || Next == Current) return false;
        Target = Next; Elapsed = 0; Active = true; ++Serial;
        return true;
    }

    void Advance(float Dt, bool Connected, bool Paused)
    {
        if (!Active) return;
        if (!Connected)
        {
            Target = Current; Elapsed = 0; Active = false;
            return;
        }
        if (Paused || !FMath::IsFinite(Dt) || Dt <= 0) return;
        Elapsed = FMath::Min(Duration, Elapsed + FMath::Min(Dt, .1f));
        if (Elapsed >= Duration) { Current = Target; Active = false; }
    }

    float Progress() const { return Active ? Elapsed / Duration : 1.f; }
    float Assembly(float Delay = 0) const
    {
        if (!Active) return Current == EAuraOutfit::Mantle ? 1.f : 0.f;
        const float T = FMath::Clamp((Progress() - .12f - Delay) / (.70f - Delay), 0.f, 1.f);
        const float Amount = T * T * T * (T * (T * 6 - 15) + 10); // zero speed/acceleration at both ends
        return Target == EAuraOutfit::Mantle ? Amount : 1.f - Amount;
    }
    float Spread() const
    { return Active ? FMath::Sin(PI * FMath::Clamp((Progress() - .16f) / .58f, 0.f, 1.f)) : 0.f; }
    float Energy() const
    { return Active ? FMath::Pow(FMath::Max(0.f, FMath::Sin(PI * Progress())), .7f) : 0.f; }
    float Settle() const
    {
        if (!Active || Target != EAuraOutfit::Mantle || Progress() < .74f) return 0;
        const float T = (Progress() - .74f) / .26f;
        return FMath::Sin(T * PI * 3) * FMath::Square(1 - T);
    }
    const TCHAR* Phase() const
    {
        if (!Active) return TEXT("idle");
        const float P = Progress();
        return P < .16f ? TEXT("charge") : P < .58f ? TEXT("unfold") : P < .8f ? TEXT("reveal") : TEXT("settle");
    }
};

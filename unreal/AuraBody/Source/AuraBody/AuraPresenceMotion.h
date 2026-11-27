#pragma once

#include "CoreMinimal.h"

// Presentation only: the original app-audio level stays intact in the receiver.
// No invented phonemes or timed speech motion when the source is silent.
struct FAuraMouthMotion
{
    static constexpr float MaxJaw = .58f;
    float Jaw = 0;

    float Update(float Level, float Dt, bool Active)
    {
        if (!Active) return Jaw = 0;
        Level = FMath::IsFinite(Level) ? FMath::Clamp(Level, 0.f, 1.f) : 0.f;
        const float Target = Level <= .015f ? 0.f : MaxJaw * (Level - .015f) / .985f;
        // Fast onset preserves syllables; a slightly slower close removes chatter.
        const float Seconds = FMath::Clamp(Dt, 0.f, .25f);
        const float Tau = Target > Jaw ? .035f : .065f;
        Jaw = FMath::Lerp(Jaw, Target, 1.f - FMath::Exp(-Seconds / Tau));
        if (Target == 0 && Jaw < .0015f) Jaw = 0;
        return Jaw;
    }
};

struct FAuraBlinkMotion
{
    float Elapsed = 0;
    int32 Cycle = 0;

    float Update(float Dt, bool Active)
    {
        if (!Active) { Elapsed = 0; Cycle = 0; return 0; }
        // Deliberately unequal quiet intervals, with a quicker close than reopen.
        constexpr float Intervals[] = {4.1f, 5.6f, 3.8f, 6.2f};
        constexpr float Duration = .205f;
        Elapsed += FMath::Clamp(Dt, 0.f, .25f);
        if (Elapsed >= Intervals[Cycle] + Duration)
        {
            Elapsed -= Intervals[Cycle] + Duration;
            Cycle = (Cycle + 1) % UE_ARRAY_COUNT(Intervals);
        }
        const float Phase = Elapsed - Intervals[Cycle];
        if (Phase < 0) return 0;
        auto Ease = [](float T) { return T * T * (3.f - 2.f * T); };
        if (Phase < .065f) return Ease(Phase / .065f);
        if (Phase < .09f) return 1;
        return 1.f - Ease(FMath::Clamp((Phase - .09f) / .115f, 0.f, 1.f));
    }
};

struct FAuraIdleMotion
{
    float Breath = 0;
    float HeadYaw = 0;
    float HeadPitch = 0;
    float HeadRoll = 0;

    static FAuraIdleMotion Sample(float Time, float Weight)
    {
        // Upper body only: never translate the root/pelvis or rotate the legs.
        const float Gain = FMath::Clamp(Weight, 0.f, 1.f) * (1.f - FMath::Exp(-Time / 1.2f));
        return {
            FMath::Sin(Time * (2.f * PI / 4.8f)) * Gain,
            (.65f * FMath::Sin(Time * .43f) + .3f * FMath::Sin(Time * .79f)) * Gain,
            .4f * FMath::Sin(Time * .63f) * Gain,
            .45f * FMath::Sin(Time * .37f) * Gain
        };
    }
};

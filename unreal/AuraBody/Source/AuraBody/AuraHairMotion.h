#pragma once
#include "CoreMinimal.h"

// Exact critically damped response for a constant target during each frame.
// This is bounded secondary motion, not a strand collision simulation.
struct FAuraHairSpring
{
    FVector Value = FVector::ZeroVector, Velocity = FVector::ZeroVector;
    void Reset() { Value = Velocity = FVector::ZeroVector; }
    void Advance(FVector Target, float Dt, float Limit)
    {
        if (Target.ContainsNaN() || !FMath::IsFinite(Dt) || Dt < 0 || Dt > .2f)
        { Reset(); return; }
        if (Dt == 0) return;
        Target = Target.GetClampedToMaxSize(Limit);
        constexpr float Omega = 15.f;
        const FVector Relative = Value - Target;
        const FVector C = Velocity + Omega * Relative;
        const double Decay = FMath::Exp(-Omega * Dt);
        Value = Target + (Relative + C * Dt) * Decay;
        Velocity = (Velocity - Omega * C * Dt) * Decay;
        if (Value.SizeSquared() > Limit * Limit)
        { Value = Value.GetClampedToMaxSize(Limit); Velocity = FVector::ZeroVector; }
        if (Value.IsNearlyZero(.00001) && Velocity.IsNearlyZero(.00001)) Reset();
    }
};

struct FAuraHairMotion
{
    static constexpr float MaxTipOffset = .65f;
    FAuraHairSpring Linear, Turn;
    FTransform Previous = FTransform::Identity;
    bool HasFrame = false, WasPaused = false, WasConnected = false;
    int32 Resets = 0;

    void ResetMotion() { Linear.Reset(); Turn.Reset(); ++Resets; }
    void Update(const FTransform& Frame, float Dt, bool Connected, bool Paused)
    {
        if (Frame.ContainsNaN() || !FMath::IsFinite(Dt))
        { ResetMotion(); HasFrame = false; return; }
        if (!Connected)
        {
            if (WasConnected || !HasFrame) ResetMotion();
            Previous = Frame; HasFrame = true; WasPaused = WasConnected = false; return;
        }
        if (!WasConnected)
        { ResetMotion(); Previous = Frame; HasFrame = WasConnected = true; return; }
        if (Paused)
        { Previous = Frame; HasFrame = true; WasPaused = true; return; }
        if (WasPaused)
        {
            Linear.Velocity = Turn.Velocity = FVector::ZeroVector;
            Previous = Frame; WasPaused = false; return;
        }
        // Reset after teleports, long stalls or resume so stale velocity cannot
        // kick the fringe across the face. A normal pause holds every vertex.
        if (!HasFrame || Dt <= 0 || Dt > .2f ||
            FVector::DistSquared(Frame.GetLocation(), Previous.GetLocation()) > 35.f * 35.f ||
            Frame.GetRotation().AngularDistance(Previous.GetRotation()) > PI * .5f)
        { ResetMotion(); Previous = Frame; HasFrame = true; WasPaused = false; return; }
        const FVector Velocity = Frame.InverseTransformVectorNoScale(
            (Frame.GetLocation() - Previous.GetLocation()) / Dt).GetClampedToMaxSize(250);
        FQuat Rotation = Frame.GetRotation() * Previous.GetRotation().Inverse();
        if (Rotation.W < 0) Rotation = Rotation * -1.f;
        FVector Axis; double Angle;
        Rotation.ToAxisAndAngle(Axis, Angle);
        const FVector AngularVelocity = Frame.InverseTransformVectorNoScale(Axis * (Angle / Dt)).GetClampedToMaxSize(6);
        Linear.Advance(-Velocity * .018f, Dt, .45f);
        Turn.Advance(-AngularVelocity * .012f, Dt, .025f);
        Previous = Frame;
    }
    static float TipWeight(float T, bool Scalp)
    {
        if (Scalp || !FMath::IsFinite(T)) return 0;
        const float W = FMath::SmoothStep(.28f, .98f, FMath::Clamp(T, 0.f, 1.f));
        return W * W;
    }
    FVector Deform(FVector Rest, FVector Pivot, float Weight) const
    {
        return Rest + FMath::Clamp(Weight, 0.f, 1.f) *
            (Linear.Value + FVector::CrossProduct(Turn.Value, Rest - Pivot)).GetClampedToMaxSize(MaxTipOffset);
    }
};

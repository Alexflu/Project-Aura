#pragma once
#include "CoreMinimal.h"

// Authored deformation in the fitted body's reference axes. No body or facial
// state is touched. UV.y runs from the attachment edge to the free cloth edge.
inline FVector AuraDeformGarment(int32 Part, FVector P, FVector2D UV, float Open,
    float Energy, float Progress, float Clock, float Settle, bool AuthoredFlutter = true)
{
    const float A = FMath::Clamp(Open, 0.f, 1.f);
    const float V = FMath::Clamp(float(UV.Y), 0.f, 1.f);
    if (Part == 5 || Part == 6)
    {
        const float Side = Part == 5 ? 1.f : -1.f;
        const FVector Pivot(Side * 12, -5, 98);
        const FVector World = P + Pivot;
        const float Angle = FMath::Atan2(Side * World.X, (World.Y + 2) / .7f);
        const FVector Radial(Side * FMath::Sin(Angle), .7f * FMath::Cos(Angle), 0);
        const FVector Anchor = Radial * 18 + FVector(0, -2, 98);
        const float Length = 98 - World.Z;
        // Curl the same continuous surface into a roll, then unspool it. Root
        // vertices stay attached instead of translating the whole garment away.
        const float Curl = ((1 - A) * 4.1f + Energy * .3f) * V;
        const float Sinc = FMath::Abs(Curl) < .001f ? 1.f : FMath::Sin(Curl) / Curl;
        const float Arc = FMath::Abs(Curl) < .001f ? 0.f : (1 - FMath::Cos(Curl)) / Curl;
        FVector Q = Anchor + (FVector(World.X, World.Y, 98) - Anchor) * A;
        Q += Radial * (Length * A * Arc * .72f);
        Q.Z -= Length * A * Sinc;
        const float Twist = Side * (1 - A) * V * 1.45f;
        Q = FVector(Q.X * FMath::Cos(Twist) - Q.Y * FMath::Sin(Twist),
                    Q.X * FMath::Sin(Twist) + Q.Y * FMath::Cos(Twist), Q.Z);
        const float Free = V * V * A;
        const float Wave = Energy * 4.5f * FMath::Sin(V * 7 - Progress * 13 + UV.X * 3);
        const float Flutter = AuthoredFlutter ? .65f * FMath::Sin(Clock * 1.8f + UV.X * 4 + Side) : 0;
        Q += Radial * Free * (Wave + Flutter + Settle * 3);
        Q.Z += Free * ((AuthoredFlutter ? .35f * FMath::Sin(Clock * 2.2f + UV.X * 5) : 0) + Energy * 2 * FMath::Sin(V * 9 - Progress * 11));
        return Q - Pivot;
    }
    if (Part == 2 || Part == 3)
    {
        const float Side = Part == 2 ? 1.f : -1.f;
        const FVector Anchor(-Side * 5, 0, 7);
        FVector Q = (P - Anchor) * A;
        // Shoulder blades fold down along the upper arm, then fan outward.
        Q = FQuat(FVector::RightVector, Side * (1 - A) * 1.45f).RotateVector(Q);
        const float Free = FMath::Clamp(float(Side * (P.X - Anchor.X) / 18), 0.f, 1.f);
        Q.X += Side * Free * A * (Energy * 4 + Settle);
        Q.Z += Free * A * Energy * 1.5f;
        return Anchor + Q;
    }
    FVector Anchor = Part == 0 ? FVector(P.X * .85f, P.Y, 11) :
        Part == 1 ? FVector(P.X * .72f, P.Y * .72f, 0) : FVector(P.X, P.Y, 2);
    FVector Q = (P - Anchor) * A;
    Q.X *= 1 + Energy * .18f * V;
    Q.Y -= Energy * 3 * V * A;
    return Anchor + Q;
}

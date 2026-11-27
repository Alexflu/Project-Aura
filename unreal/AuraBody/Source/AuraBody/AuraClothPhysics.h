#pragma once
#include "CoreMinimal.h"

struct FAuraClothCapsule
{
    FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
    float RadiusA = 1, RadiusB = 1;
    FBox Bounds = FBox(ForceInit);
    void Prepare()
    {
        Bounds = FBox(A,A); Bounds += B;
        Bounds = Bounds.ExpandBy(FMath::Max(RadiusA,RadiusB));
    }
    bool MayContain(FVector P) const { return !Bounds.IsValid || Bounds.IsInsideOrOn(P); }
    float Clearance(FVector P, FVector* Normal = nullptr) const
    {
        const FVector Axis = B - A;
        const float T = FMath::Clamp(float(FVector::DotProduct(P-A, Axis) / FMath::Max(Axis.SizeSquared(), 1.e-8)), 0.f, 1.f);
        const FVector Delta = P - FMath::Lerp(A, B, T);
        const float Distance = Delta.Size();
        if (Normal) *Normal = Distance > .0001f ? Delta / Distance : FVector::ForwardVector;
        return Distance - FMath::Lerp(RadiusA, RadiusB, T);
    }
};

inline FVector AuraClothProject(FVector P, const TArray<FAuraClothCapsule>& Bodies, int32* Contacts = nullptr)
{
    // Several passes handle overlapping hip/thigh and shoulder/arm proxies.
    for (int32 Pass = 0; Pass < 16; ++Pass)
    {
        bool Changed = false;
        for (const auto& Body : Bodies)
        {
            if (!Body.MayContain(P)) continue;
            FVector Normal;
            const float Gap = Body.Clearance(P, &Normal);
            if (Gap < 0)
            {
                P += Normal * (-Gap + .02f);
                Changed = true;
                if (Contacts) ++*Contacts;
            }
        }
        if (!Changed) break;
    }
    auto Free = [&](FVector Point)
    {
        for (const auto& Body : Bodies)
            if (Body.MayContain(Point) && Body.Clearance(Point) < 0) return false;
        return true;
    };
    if (!Free(P))
    {
        // Opposed normals at overlapping joints can trap sequential projection.
        // Find a short, verified exit from the UNION of the body proxies. Every
        // accepted endpoint is outside every shape, including after bisection.
        TArray<FVector,TInlineAllocator<32>> Directions;
        Directions.Append({FVector(1,0,0),FVector(-1,0,0),FVector(0,1,0),
                           FVector(0,-1,0),FVector(0,0,1),FVector(0,0,-1)});
        for (const auto& Body : Bodies) if (Body.MayContain(P))
        {
            FVector N;
            if (Body.Clearance(P,&N) < 0) Directions.Add(N);
        }
        FVector Best = P;
        float BestDistance = 129;
        for (FVector Direction : Directions)
        {
            float High = .25f;
            while (High < 128 && !Free(P+Direction*High)) High *= 2;
            if (High >= BestDistance*2 || !Free(P+Direction*High)) continue;
            float Low = 0;
            for (int32 I=0; I<12; ++I)
            {
                const float Mid = (Low+High)*.5f;
                if (Free(P+Direction*Mid)) High=Mid; else Low=Mid;
            }
            if (High < BestDistance) { BestDistance=High; Best=P+Direction*High; }
        }
        P = Best;
    }
    return P;
}

struct FAuraClothEdge
{
    int32 A, B;
    float Compliance;
};

// Small cloth lattice, simulated in world space. Stretch/shear/bend constraints
// follow the authored transformation surface, while mass, gravity and inertia
// drive free fabric. Render vertices interpolate physical offsets from this grid.
struct FAuraClothPhysics
{
    static constexpr int32 Columns = 17, Rows = 21, Count = Columns * Rows;
    TArray<FVector> Rest, Position, Velocity, Guide, LastGuide;
    TArray<FAuraClothEdge> Edges;
    TArray<FAuraClothCapsule> LastBodies;
    bool Ready = false;
    int32 Contacts = 0, Substeps = 0, Resets = 0;
    float MaxOffset = 0, MaxPenetration = 0, MeanSpeed = 0;

    void BuildEdges()
    {
        Edges.Reset();
        for (int32 Y = 0; Y < Rows; ++Y) for (int32 X = 0; X < Columns; ++X)
        {
            const int32 I = Y * Columns + X;
            if (X+1 < Columns) Edges.Add({I,I+1,.000001f});
            if (Y+1 < Rows) Edges.Add({I,I+Columns,.000001f});
            if (X+1 < Columns && Y+1 < Rows)
            { Edges.Add({I,I+Columns+1,.000003f}); Edges.Add({I+1,I+Columns,.000003f}); }
            if (X+2 < Columns) Edges.Add({I,I+2,.0003f});
            if (Y+2 < Rows) Edges.Add({I,I+2*Columns,.0003f});
        }
    }

    void Reset(const TArray<FVector>& Targets, const TArray<FAuraClothCapsule>& Bodies)
    {
        Guide = LastGuide = Targets;
        Position = Targets;
        Velocity.Init(FVector::ZeroVector, Count);
        for (FVector& P : Position) P = AuraClothProject(P, Bodies);
        LastBodies = Bodies;
        Ready = true; ++Resets;
    }

    void Advance(const TArray<FVector>& Targets, const TArray<FAuraClothCapsule>& Bodies,
        float Dt, float Energy, float Clock, bool Running)
    {
        if (Targets.Num() != Count) return;
        Contacts = 0; Substeps = 0;
        if (!Ready || LastGuide.Num() != Count || (Targets[0]-LastGuide[0]).Size() > 50)
            Reset(Targets, Bodies);
        if (!Running || !FMath::IsFinite(Dt) || Dt <= 0) return;
        Guide = Targets;
        const float Time = FMath::Min(Dt, .05f);
        Substeps = FMath::Clamp(FMath::CeilToInt(Time * 120), 1, 6);
        const float H = Time / Substeps;
        const float Carry = .2f + .75f * Energy;
        TArray<FVector> Previous, StepGuide;
        Previous.SetNumUninitialized(Count); StepGuide.SetNumUninitialized(Count);
        TArray<float> Lambdas;
        Lambdas.SetNumUninitialized(Edges.Num());
        TArray<FAuraClothCapsule> StepBodies = Bodies;
        for (int32 Step = 0; Step < Substeps; ++Step)
        {
            const float Fraction = float(Step+1) / Substeps;
            if (LastBodies.Num() == Bodies.Num())
                for (int32 B = 0; B < Bodies.Num(); ++B)
                {
                    StepBodies[B].A = FMath::Lerp(LastBodies[B].A, Bodies[B].A, Fraction);
                    StepBodies[B].B = FMath::Lerp(LastBodies[B].B, Bodies[B].B, Fraction);
                    StepBodies[B].Prepare();
                }
            for (int32 I = 0; I < Count; ++I)
            {
                StepGuide[I] = FMath::Lerp(LastGuide[I], Guide[I], Fraction);
                Position[I] += (Guide[I]-LastGuide[I]) * (Carry/Substeps);
                Previous[I] = Position[I];
                if (I < Columns)
                { Position[I] = AuraClothProject(StepGuide[I], StepBodies, &Contacts); Velocity[I] = FVector::ZeroVector; }
                else
                {
                    // Low ambient air force; it is an acceleration, not an
                    // imposed vertex wave. Character movement supplies inertia.
                    const FVector Force(9*FMath::Sin(Clock*.7f), 5*FMath::Cos(Clock*.9f), -980);
                    Velocity[I] = Velocity[I] * FMath::Exp(-3.f*H) + Force * H;
                    Position[I] += Velocity[I] * H;
                }
            }
            for (float& L : Lambdas) L = 0;
            for (int32 Iteration = 0; Iteration < 5; ++Iteration)
            {
                for (int32 E = 0; E < Edges.Num(); ++E)
                {
                    const auto& Edge = Edges[E];
                    const float WA = Edge.A < Columns ? 0 : 1, WB = Edge.B < Columns ? 0 : 1;
                    if (WA+WB == 0) continue;
                    const FVector Delta = Position[Edge.B]-Position[Edge.A];
                    const float Length = Delta.Size();
                    if (Length < .00001f) continue;
                    const float RestLength = (StepGuide[Edge.B]-StepGuide[Edge.A]).Size();
                    const float Alpha = Edge.Compliance/(H*H);
                    const float DL = (-(Length-RestLength)-Alpha*Lambdas[E])/(WA+WB+Alpha);
                    Lambdas[E] += DL;
                    Position[Edge.A] -= Delta * (WA*DL/Length);
                    Position[Edge.B] += Delta * (WB*DL/Length);
                }
                for (int32 I = Columns; I < Count; ++I)
                {
                    const float V = float(I/Columns)/(Rows-1);
                    const float Limit = .15f + V*V*(7.f-5.f*Energy);
                    Position[I] = StepGuide[I] + (Position[I]-StepGuide[I]).GetClampedToMaxSize(Limit);
                    Position[I] = AuraClothProject(Position[I], StepBodies, &Contacts);
                }
            }
            for (int32 I = Columns; I < Count; ++I)
                Velocity[I] = ((Position[I]-Previous[I])/H).GetClampedToMaxSize(300);
        }
        LastGuide = Guide; LastBodies = Bodies;
        MaxOffset = MaxPenetration = MeanSpeed = 0;
        for (int32 I = 0; I < Count; ++I)
        {
            MaxOffset = FMath::Max(MaxOffset, float((Position[I]-Guide[I]).Size()));
            MeanSpeed += Velocity[I].Size()/Count;
            for (const auto& Body : Bodies) if (Body.MayContain(Position[I]))
                MaxPenetration = FMath::Max(MaxPenetration, -Body.Clearance(Position[I]));
        }
    }

    FVector Offset(FVector2D UV) const
    {
        if (!Ready) return FVector::ZeroVector;
        const float X = FMath::Clamp(float(UV.X),0.f,1.f)*(Columns-1);
        const float Y = FMath::Clamp(float(UV.Y),0.f,1.f)*(Rows-1);
        const int32 IX = FMath::Min(int32(X), Columns-2), IY = FMath::Min(int32(Y), Rows-2);
        const int32 I = IY*Columns+IX;
        auto D = [&](int32 V) { return Position[V]-Guide[V]; };
        return FMath::Lerp(FMath::Lerp(D(I),D(I+1),X-IX), FMath::Lerp(D(I+Columns),D(I+Columns+1),X-IX),Y-IY);
    }
};

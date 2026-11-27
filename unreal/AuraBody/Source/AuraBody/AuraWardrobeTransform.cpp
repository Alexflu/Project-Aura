#include "AuraWardrobeTransform.h"
#include "AuraGarmentDeform.h"
#include "KismetProceduralMeshLibrary.h"
#include "StaticMeshResources.h"
#include "AuraBehaviorComponent.h"
#include "AuraPaths.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"

namespace
{
struct FPart
{
    const TCHAR* Asset;
    const TCHAR* Bone;
    FVector Pivot;
    float Side;
    float Delay;
    FRotator Fold;
};
const FPart Outfit[] = {
    {TEXT("SM_Back"), TEXT("spine_04"), FVector(0,-8,123), 0, .02f, FRotator(0,0,50)},
    {TEXT("SM_Collar"), TEXT("spine_05"), FVector(0,-4,137), 0, 0, FRotator(0,0,-40)},
    {TEXT("SM_ShoulderL"), TEXT("clavicle_l"), FVector(20,0,132), 1, .04f, FRotator(45,30,40)},
    {TEXT("SM_ShoulderR"), TEXT("clavicle_r"), FVector(-20,0,132), -1, .04f, FRotator(-45,-30,40)},
    {TEXT("SM_Waist"), TEXT("pelvis"), FVector(0,0,97), 0, .08f, FRotator(0,35,25)},
    {TEXT("SM_TailL"), TEXT("pelvis"), FVector(12,-5,98), 1, .10f, FRotator(55,20,35)},
    {TEXT("SM_TailR"), TEXT("pelvis"), FVector(-12,-5,98), -1, .10f, FRotator(-55,-20,35)}
};
const FString Folder = TEXT("/Game/Aura/Wardrobe/MantleV2/");
}

UAuraWardrobeTransform::UAuraWardrobeTransform()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

void UAuraWardrobeTransform::Initialize(AActor* Character, USkeletalMeshComponent* Body, UAuraBehaviorComponent* InBehavior)
{
    Behavior = InBehavior;
    CollisionBody = Body;
    RequestPath = FPaths::Combine(AuraDataDirectory(), TEXT("wardrobe-request.json"));
    StatusPath = FPaths::Combine(AuraDataDirectory(), TEXT("wardrobe-status.json"));
    ReadRequest(true); // A leftover file must never initiate a transformation.
    if (!Character || !Body || !Body->GetSkeletalMeshAsset() ||
        !Body->GetSkeletalMeshAsset()->GetPathName().Contains(TEXT("/SK_FittedBodyReference.")) ||
        FParse::Param(FCommandLine::Get(), TEXT("AuraOriginalOutfit")))
    { Error = TEXT("Transformations need the fitted Stealth Striker outfit."); WriteStatus(); return; }
    // Validate all assets and sockets before adding any clothing.
    TArray<UStaticMesh*> Assets;
    for (const FPart& Part : Outfit)
    {
        auto* Mesh = LoadObject<UStaticMesh>(nullptr, *(Folder + Part.Asset), nullptr, LOAD_NoWarn);
        if (!Mesh || !Mesh->bAllowCPUAccess || !Mesh->GetRenderData() || Body->GetBoneIndex(Part.Bone) == INDEX_NONE)
        { Error = TEXT("Violet Mantle assets are unavailable."); WriteStatus(); return; }
        Assets.Add(Mesh);
    }
    auto* Ribbon = LoadObject<UStaticMesh>(nullptr, *(Folder + TEXT("SM_Ribbon")), nullptr, LOAD_NoWarn);
    if (!Ribbon) { Error = TEXT("Transformation ribbon is unavailable."); WriteStatus(); return; }
    const FReferenceSkeleton& Ref = Body->GetSkeletalMeshAsset()->GetRefSkeleton();
    TArray<FTransform> Reference = Ref.GetRefBonePose();
    for (int32 I = 0; I < Reference.Num(); ++I)
        if (Ref.GetParentIndex(I) != INDEX_NONE) Reference[I] *= Reference[Ref.GetParentIndex(I)];
    auto Add = [&](UStaticMesh* Mesh, const TCHAR* Bone, FVector Pivot, bool Effect)
    {
        const FTransform& BoneFrame = Reference[Ref.FindBoneIndex(Bone)];
        // Mesh axes are in the body's reference frame, with a local hinge at Pivot.
        FTransform Base(BoneFrame.GetRotation().Inverse(), BoneFrame.InverseTransformPosition(Pivot));
        if (Effect)
        {
            auto* Part = NewObject<UStaticMeshComponent>(Character);
            Character->AddInstanceComponent(Part);
            Part->SetupAttachment(Body, Bone);
            Part->SetStaticMesh(Mesh);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetCastShadow(false);
            Part->SetRelativeTransform(Base);
            Part->SetVisibility(false);
            Part->RegisterComponent();
            for (int32 I = 0; I < Part->GetNumMaterials(); ++I)
                if (auto* MID = Part->CreateDynamicMaterialInstance(I)) RibbonMaterials.Add(MID);
            Ribbons.Add(Part); RibbonBases.Add(Base);
        }
        else
        {
            auto* Part = NewObject<UProceduralMeshComponent>(Character);
            Character->AddInstanceComponent(Part);
            Part->SetupAttachment(Body, Bone);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetRelativeTransform(Base);
            Part->SetVisibility(false);
            Part->RegisterComponent();
            for (int32 S = 0; S < Mesh->GetNumSections(0); ++S)
            {
                FAuraGarmentSection Surface;
                Surface.Part = Parts.Num(); Surface.Section = S;
                UKismetProceduralMeshLibrary::GetSectionFromStaticMesh(Mesh, 0, S, Surface.Rest,
                    Surface.Triangles, Surface.Normals, Surface.UVs, Surface.Tangents);
                Surface.Positions = Surface.Rest;
                Part->CreateMeshSection(S, Surface.Rest, Surface.Triangles, Surface.Normals,
                    Surface.UVs, TArray<FColor>(), Surface.Tangents, false);
                Part->SetMaterial(S, Mesh->GetMaterial(Mesh->GetRenderData()->LODResources[0].Sections[S].MaterialIndex));
                if (auto* MID = Part->CreateDynamicMaterialInstance(S)) Materials.Add(MID);
                DeformingVertices += Surface.Rest.Num();
                Surfaces.Add(MoveTemp(Surface));
            }
            Parts.Add(Part); Bases.Add(Base);
        }
    };
    for (int32 I = 0; I < UE_ARRAY_COUNT(Outfit); ++I) Add(Assets[I], Outfit[I].Bone, Outfit[I].Pivot, false);
    Add(Ribbon, TEXT("pelvis"), FVector(0,0,95), true);
    Add(Ribbon, TEXT("pelvis"), FVector(0,0,95), true);
    AddTickPrerequisiteComponent(Body);
    AddTickPrerequisiteComponent(Behavior);
    Available = true;
    InitializePhysics();
    ApplyClothing();
    WriteStatus();
    UE_LOG(LogTemp, Display, TEXT("Aura wardrobe transformation: %d fitted modules ready"), Parts.Num());
}

void UAuraWardrobeTransform::InitializePhysics()
{
    // The generated fitted body preserves proportions/bones but has no physics
    // asset of its own. Read the original assembled character's fitted proxies.
    auto* Physics = LoadObject<UPhysicsAsset>(nullptr,
        TEXT("/Game/MetaHumans/AuraPrototype_Ada/Body/PHYS_AuraPrototype_Ada.PHYS_AuraPrototype_Ada"));
    if (!Physics || !CollisionBody) return;
    for (const auto& Setup : Physics->SkeletalBodySetups)
    {
        if (!Setup) continue;
        const int32 Bone = CollisionBody->GetBoneIndex(Setup->BoneName);
        if (Bone == INDEX_NONE) continue;
        const int32 Before = BodyBindings.Num();
        auto Add = [&](FVector A, FVector B, float R0, float R1)
        {
            if (R0 <= 0 || R1 <= 0) return;
            BodyBindings.Add({Bone,{A,B,R0 + .8f,R1 + .8f}});
        };
        for (const auto& Shape : Setup->AggGeom.SphylElems)
        {
            const FVector Half = Shape.Rotation.RotateVector(FVector(0,0,Shape.Length*.5f));
            Add(Shape.Center+Half, Shape.Center-Half, Shape.Radius, Shape.Radius);
        }
        for (const auto& Shape : Setup->AggGeom.TaperedCapsuleElems)
        {
            const FVector Half = Shape.Rotation.RotateVector(FVector(0,0,Shape.Length*.5f));
            Add(Shape.Center+Half, Shape.Center-Half, Shape.Radius0, Shape.Radius1);
        }
        for (const auto& Shape : Setup->AggGeom.SphereElems)
            Add(Shape.Center,Shape.Center,Shape.Radius,Shape.Radius);
        if (BodyBindings.Num() > Before) UE_LOG(LogTemp, Display, TEXT("Aura cloth collider: %s (%d shapes)"), *Setup->BoneName.ToString(), BodyBindings.Num()-Before);
    }
    if (BodyBindings.Num() < 8) return;
    for (int32 C = 0; C < 2; ++C)
    {
        Cloth[C].Rest.SetNumUninitialized(FAuraClothPhysics::Count);
        Cloth[C].BuildEdges();
        for (int32 Y = 0; Y < FAuraClothPhysics::Rows; ++Y)
        for (int32 X = 0; X < FAuraClothPhysics::Columns; ++X)
        {
            const FVector2D UV(float(X)/(FAuraClothPhysics::Columns-1), float(Y)/(FAuraClothPhysics::Rows-1));
            bool Found = false;
            for (const auto& Surface : Surfaces)
            {
                if (Surface.Part != C+5) continue;
                for (int32 T = 0; T < Surface.Triangles.Num(); T += 3)
                {
                    const int32 A = Surface.Triangles[T], B = Surface.Triangles[T+1], D = Surface.Triangles[T+2];
                    const FVector2D V0 = Surface.UVs[B]-Surface.UVs[A], V1 = Surface.UVs[D]-Surface.UVs[A], V2 = UV-Surface.UVs[A];
                    const double Det = V0.X*V1.Y-V0.Y*V1.X;
                    if (FMath::Abs(Det) < 1.e-10) continue;
                    const double WB = (V2.X*V1.Y-V2.Y*V1.X)/Det, WD = (V0.X*V2.Y-V0.Y*V2.X)/Det, WA = 1-WB-WD;
                    if (WA < -.0001 || WB < -.0001 || WD < -.0001) continue;
                    Cloth[C].Rest[Y*FAuraClothPhysics::Columns+X] = Surface.Rest[A]*WA + Surface.Rest[B]*WB + Surface.Rest[D]*WD;
                    Found = true; break;
                }
                if (Found) break;
            }
            if (!Found) { UE_LOG(LogTemp, Error, TEXT("Aura cloth: missing UV lattice sample")); return; }
        }
    }
    PhysicsReady = true;
    UE_LOG(LogTemp, Display, TEXT("Aura cloth: %d fitted bone-following collision shapes, %d physical particles"), BodyBindings.Num(), FAuraClothPhysics::Count*2);
}

void UAuraWardrobeTransform::UpdateCollisionShapes()
{
    CollisionShapes.Reset();
    if (!PhysicsReady || !CollisionBody) return;
    for (const auto& Binding : BodyBindings)
    {
        const FTransform Bone = CollisionBody->GetBoneTransform(Binding.Bone);
        const float Scale = Bone.GetScale3D().GetAbsMax();
        CollisionShapes.Add({Bone.TransformPosition(Binding.Local.A), Bone.TransformPosition(Binding.Local.B),
            Binding.Local.RadiusA*Scale, Binding.Local.RadiusB*Scale});
        CollisionShapes.Last().Prepare();
    }
}

void UAuraWardrobeTransform::ReadRequest(bool Prime)
{
    const int64 Size = IFileManager::Get().FileSize(*RequestPath);
    if (Size <= 0 || Size > 1024) return;
    FString Text;
    TSharedPtr<FJsonObject> Object;
    if (!FFileHelper::LoadFileToString(Text, *RequestPath) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Object) || !Object.IsValid()) return;
    FString Id, Session, Target;
    double Version;
    if (!Object->TryGetStringField(TEXT("id"), Id) || Id.IsEmpty() || Id.Len() > 64 || SeenRequests.Contains(Id)) return;
    SeenRequests.Add(Id);
    if (SeenRequests.Num() > 64) SeenRequests.RemoveAt(0);
    if (Prime) return;
    RequestId = Id;
    Result = TEXT("rejected");
    if (Object->Values.Num() != 4 || !Object->TryGetNumberField(TEXT("version"), Version) || Version != 1 ||
        !Object->TryGetStringField(TEXT("session"), Session) ||
        !Object->TryGetStringField(TEXT("target"), Target) ||
        !(Target == TEXT("stealth") || Target == TEXT("mantle")))
        Error = TEXT("Invalid outfit request.");
    else if (!Available) Error = TEXT("Violet Mantle assets are unavailable.");
    else if (!Behavior || !Behavior->bConnected || Session != Behavior->GetSessionId()) Error = TEXT("Outfit request needs the active connection.");
    else if (Behavior->bPaused) Error = TEXT("Resume Aura before transforming.");
    else if (Motion.Active) Error = TEXT("Let the current transformation finish.");
    else
    {
        const EAuraOutfit Next = Target == TEXT("mantle") ? EAuraOutfit::Mantle : EAuraOutfit::Stealth;
        Error.Empty();
        if (Next == Motion.Current) Result = TEXT("unchanged");
        else if (Motion.Start(Next, true, false)) { ActiveRequestId = Id; Result = TEXT("accepted"); }
    }
    LastStatus = 0;
}

void UAuraWardrobeTransform::ApplyClothing()
{
    if (!Available) return;
    const double Started = FPlatformTime::Seconds();
    const float Energy = Motion.Energy();
    MaxDeformation = 0; DeformationSignature = 0;
    RenderPenetration = 0; RenderContacts = 0;
    UpdateCollisionShapes();
    for (int32 I = 0; I < Parts.Num(); ++I)
    {
        const float Amount = Motion.Assembly(Outfit[I].Delay);
        Parts[I]->SetVisibility(Amount > .005f);
        Parts[I]->UpdateComponentToWorld();
    }
    if (PhysicsReady) for (int32 C = 0; C < 2; ++C)
    {
        const int32 Part = C+5;
        if (!Parts[Part]->IsVisible()) { Cloth[C].Ready = false; continue; }
        TArray<FVector> Targets;
        Targets.SetNumUninitialized(FAuraClothPhysics::Count);
        const FTransform Frame = Parts[Part]->GetComponentTransform();
        for (int32 V = 0; V < Targets.Num(); ++V)
        {
            const FVector2D UV(float(V%FAuraClothPhysics::Columns)/(FAuraClothPhysics::Columns-1),float(V/FAuraClothPhysics::Columns)/(FAuraClothPhysics::Rows-1));
            Targets[V] = Frame.TransformPosition(AuraDeformGarment(Part,Cloth[C].Rest[V],UV,
                Motion.Assembly(Outfit[Part].Delay),Energy,Motion.Progress(),ClothClock,Motion.Settle(),false));
        }
        Cloth[C].Advance(Targets,CollisionShapes,PhysicsDt,Energy,ClothClock,
            Behavior && Behavior->bConnected && !Behavior->bPaused);
    }
    for (FAuraGarmentSection& Surface : Surfaces)
    {
        if (!Parts[Surface.Part]->IsVisible()) continue;
        const float Amount = Motion.Assembly(Outfit[Surface.Part].Delay);
        const FTransform Frame = Parts[Surface.Part]->GetComponentTransform();
        for (int32 V = 0; V < Surface.Rest.Num(); ++V)
        {
            FVector P = AuraDeformGarment(Surface.Part, Surface.Rest[V], Surface.UVs[V],
                Amount, Energy, Motion.Progress(), ClothClock, Motion.Settle(), !PhysicsReady);
            if (PhysicsReady)
            {
                FVector World = Frame.TransformPosition(P);
                if (Surface.Part >= 5) World += Cloth[Surface.Part-5].Offset(Surface.UVs[V]);
                // Resolve each rendered vertex too: trim and interpolated cloth
                // must not slip inside a proxy between simulation nodes.
                World = AuraClothProject(World,CollisionShapes,&RenderContacts);
                for (const auto& Shape : CollisionShapes)
                    if (Shape.MayContain(World)) RenderPenetration = FMath::Max(RenderPenetration,-Shape.Clearance(World));
                P = Frame.InverseTransformPosition(World);
            }
            Surface.Positions[V] = P;
            Surface.Normals[V] = FVector::ZeroVector;
            MaxDeformation = FMath::Max(MaxDeformation, float((P - Surface.Rest[V]).Size()));
            DeformationSignature += P.X * .31 + P.Y * .73 + P.Z * .11;
        }
        // Linear-time normal rebuild; shared vertices preserve smooth cloth
        // shading through a bend without the library's quadratic overlap search.
        for (int32 T = 0; T < Surface.Triangles.Num(); T += 3)
        {
            const int32 A = Surface.Triangles[T], B = Surface.Triangles[T+1], C = Surface.Triangles[T+2];
            const FVector N = FVector::CrossProduct(Surface.Positions[C] - Surface.Positions[A], Surface.Positions[B] - Surface.Positions[A]);
            Surface.Normals[A] += N; Surface.Normals[B] += N; Surface.Normals[C] += N;
        }
        for (FVector& N : Surface.Normals) N = N.GetSafeNormal();
        Parts[Surface.Part]->UpdateMeshSection(Surface.Section, Surface.Positions, Surface.Normals,
            Surface.UVs, TArray<FColor>(), Surface.Tangents);
    }
    for (int32 I = 0; I < Ribbons.Num(); ++I)
    {
        Ribbons[I]->SetVisibility(Motion.Active && Energy > .01f);
        const float P = Motion.Progress();
        const float Direction = I ? -1.f : 1.f;
        const float Radius = (.65f + .5f * Energy) * (I ? .88f : 1.f);
        const FVector Scale(Radius, Radius, Energy);
        Ribbons[I]->SetRelativeTransform(FTransform(FRotator(12 * FMath::Sin(P * PI * 2), Direction * P * 680 + I * 110, 0),
            FVector(0,0,-30 + 65 * P + I * 6), Scale) * RibbonBases[I]);
    }
    for (const auto& MID : Materials) MID->SetScalarParameterValue(TEXT("TransformGlow"), .12f + 2.5f * Energy);
    for (const auto& MID : RibbonMaterials) MID->SetScalarParameterValue(TEXT("TransformGlow"), .4f + 2.5f * Energy);
    DeformationMicros = float((FPlatformTime::Seconds() - Started) * 1.e6);
}

void UAuraWardrobeTransform::WriteStatus()
{
    auto Data = MakeShared<FJsonObject>();
    Data->SetNumberField(TEXT("version"), 1);
    Data->SetBoolField(TEXT("available"), Available);
    Data->SetStringField(TEXT("outfit"), AuraOutfitName(Motion.Current));
    Data->SetStringField(TEXT("target"), AuraOutfitName(Motion.Target));
    Data->SetBoolField(TEXT("transitioning"), Motion.Active);
    Data->SetBoolField(TEXT("paused"), Behavior && Behavior->bPaused);
    Data->SetNumberField(TEXT("progress"), Motion.Progress());
    Data->SetNumberField(TEXT("serial"), Motion.Serial);
    int32 Visible = 0;
    for (const auto& Part : Parts) if (Part->IsVisible()) ++Visible;
    Data->SetNumberField(TEXT("visible_parts"), Visible);
    Data->SetNumberField(TEXT("assembly"), Motion.Assembly());
    Data->SetNumberField(TEXT("geometry_version"), 2);
    Data->SetNumberField(TEXT("deforming_vertices"), DeformingVertices);
    Data->SetNumberField(TEXT("max_deformation_cm"), MaxDeformation);
    Data->SetNumberField(TEXT("deformation_signature"), DeformationSignature);
    Data->SetNumberField(TEXT("deformation_us"), DeformationMicros);
    Data->SetNumberField(TEXT("cloth_clock"), ClothClock);
    Data->SetBoolField(TEXT("cloth_physics"), PhysicsReady);
    Data->SetNumberField(TEXT("cloth_particles"), PhysicsReady ? FAuraClothPhysics::Count*2 : 0);
    Data->SetNumberField(TEXT("cloth_colliders"), CollisionShapes.Num());
    Data->SetNumberField(TEXT("cloth_contacts"), RenderContacts+Cloth[0].Contacts+Cloth[1].Contacts);
    Data->SetNumberField(TEXT("cloth_max_penetration_cm"), RenderPenetration);
    Data->SetNumberField(TEXT("cloth_max_offset_cm"), FMath::Max(Cloth[0].MaxOffset,Cloth[1].MaxOffset));
    Data->SetNumberField(TEXT("cloth_mean_speed"), (Cloth[0].MeanSpeed+Cloth[1].MeanSpeed)*.5f);
    Data->SetNumberField(TEXT("cloth_substeps"), FMath::Max(Cloth[0].Substeps,Cloth[1].Substeps));
    Data->SetNumberField(TEXT("cloth_resets"), Cloth[0].Resets+Cloth[1].Resets);
    Data->SetStringField(TEXT("phase"), Motion.Phase());
    Data->SetStringField(TEXT("request_id"), RequestId);
    Data->SetStringField(TEXT("result"), Result);
    Data->SetStringField(TEXT("error"), Error);
    FString Text;
    FJsonSerializer::Serialize(Data, TJsonWriterFactory<>::Create(&Text));
    FFileHelper::SaveStringToFile(Text, *StatusPath);
}

void UAuraWardrobeTransform::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* Function)
{
    Super::TickComponent(Dt, TickType, Function);
    const double Now = FPlatformTime::Seconds();
    if (Now - LastRead >= .05) { LastRead = Now; ReadRequest(); }
    const bool WasActive = Motion.Active;
    const bool Connected = Behavior && Behavior->bConnected;
    PhysicsDt = Dt;
    if (Connected != LastConnected)
    {
        Cloth[0].Ready = Cloth[1].Ready = false;
        LastConnected = Connected;
    }
    if (Connected && !Behavior->bPaused && FMath::IsFinite(Dt)) ClothClock += FMath::Clamp(Dt, 0.f, .1f);
    Motion.Advance(Dt, Connected, !Behavior || Behavior->bPaused);
    if (WasActive && !Motion.Active)
    {
        if (RequestId == ActiveRequestId) Result = Connected ? TEXT("complete") : TEXT("cancelled");
        if (!Connected) Error = TEXT("Connection lost; kept the last complete outfit.");
        LastStatus = 0;
    }
    ApplyClothing();
    if (Now - LastStatus >= .1) { LastStatus = Now; WriteStatus(); }
}

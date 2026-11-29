#include "AuraDesktop.h"
#include "AuraRigActor.h"
#include "AuraMetaHuman.h"
#include "AuraWardrobeTransform.h"
#include "AuraBehaviorComponent.h"
#include "AuraPaths.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimInstance.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/SWindow.h"
#include "TextureResource.h"
#include "Misc/FileHelper.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ImageUtils.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"

struct FAuraDesktopNative
{
    HWND Window = nullptr;
    HDC DC = nullptr;
    HBITMAP Bitmap = nullptr;
    HGDIOBJ Previous = nullptr;
    uint8* Bytes = nullptr;
    static constexpr int Width = 480, Height = 720;
    static LRESULT CALLBACK Procedure(HWND Window, UINT Message, WPARAM W, LPARAM L)
    {
        if (Message == WM_NCHITTEST) return HTCAPTION;
        if (Message == WM_CLOSE || Message == WM_RBUTTONUP || Message == WM_NCRBUTTONUP)
        { FPlatformMisc::RequestExit(false); return 0; }
        return DefWindowProcW(Window, Message, W, L);
    }
    bool Open()
    {
        WNDCLASSW Class = {};
        Class.lpfnWndProc = Procedure;
        Class.hInstance = GetModuleHandleW(nullptr);
        Class.lpszClassName = L"AuraDesktopOverlay";
        Class.hCursor = LoadCursorW(nullptr, IDC_ARROW);
        RegisterClassW(&Class);
        RECT Work = {0, 0, GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN)};
        SystemParametersInfoW(SPI_GETWORKAREA, 0, &Work, 0);
        Window = CreateWindowExW(WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            Class.lpszClassName, L"Aura Desktop", WS_POPUP, Work.right - Width - 20,
            FMath::Max(Work.top, Work.bottom - Height), Width, Height, nullptr, nullptr, Class.hInstance, nullptr);
        DC = CreateCompatibleDC(nullptr);
        BITMAPINFO Info = {};
        Info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
        Info.bmiHeader.biWidth = Width;
        Info.bmiHeader.biHeight = -Height;
        Info.bmiHeader.biPlanes = 1;
        Info.bmiHeader.biBitCount = 32;
        Info.bmiHeader.biCompression = BI_RGB;
        Bitmap = CreateDIBSection(DC, &Info, DIB_RGB_COLORS, reinterpret_cast<void**>(&Bytes), nullptr, 0);
        if (!Window || !DC || !Bitmap) return false;
        Previous = SelectObject(DC, Bitmap);
        return true;
    }
    ~FAuraDesktopNative()
    {
        if (DC && Previous) SelectObject(DC, Previous);
        if (Bitmap) DeleteObject(Bitmap);
        if (DC) DeleteDC(DC);
        if (Window) DestroyWindow(Window);
    }
};
#endif

UAuraDesktop::UAuraDesktop()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
    PrimaryComponentTick.TickInterval = 1.f / 30.f;
}

void UAuraDesktop::BeginPlay()
{
    Super::BeginPlay();
#if PLATFORM_WINDOWS
    Native = new FAuraDesktopNative;
    if (!Native->Open())
    { UE_LOG(LogTemp, Error, TEXT("Aura desktop window could not be created")); SetComponentTickEnabled(false); return; }
    Target = NewObject<UTextureRenderTarget2D>(this);
    Target->ClearColor = FLinearColor(0, 0, 0, 1);
    Target->InitCustomFormat(Native->Width, Native->Height, PF_FloatRGBA, false);
    Capture = NewObject<USceneCaptureComponent2D>(GetOwner());
    GetOwner()->AddInstanceComponent(Capture);
    Capture->bCaptureEveryFrame = false;
    Capture->bCaptureOnMovement = false;
    Capture->CaptureSource = SCS_SceneColorHDR;
    Capture->TextureTarget = Target;
    Capture->FOVAngle = 25;
    Capture->ShowFlags.SetAtmosphere(false);
    Capture->ShowFlags.SetFog(false);
    Capture->RegisterComponent();
#endif
}

void UAuraDesktop::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Dt, TickType, TickFunction);
#if PLATFORM_WINDOWS
    if (!Native || !Capture) return;
    const auto* Meta = GetOwner()->FindComponentByClass<UAuraMetaHuman>();
    if (!Meta || !Meta->bReady) return;
    const FVector Origin = GetOwner()->GetActorLocation();
    static const bool Portrait = FParse::Param(FCommandLine::Get(), TEXT("AuraPortrait"));
    static const bool Bust = FParse::Param(FCommandLine::Get(), TEXT("AuraBust"));
    static const bool TattooCloseup = FParse::Param(FCommandLine::Get(), TEXT("AuraTattooCloseup"));
    const FVector Position = Origin + (Portrait ? FVector(95, 32, 166) :
        TattooCloseup ? FVector(125, -70, 147) : Bust ? FVector(130, 40, 153) : FVector(300, 140, 125));
    const float FocusHeight = Portrait ? 162 : TattooCloseup ? 135 : Bust ? 142 : 87;
    Capture->SetWorldLocationAndRotation(Position, (Origin + FVector(0, 0, FocusHeight) - Position).Rotation());
    Capture->CaptureScene();
    FReadSurfaceDataFlags Flags(RCM_MinMax);
    Flags.SetLinearToGamma(false);
    if (!Target->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Pixels, Flags) || Pixels.Num() != Native->Width * Native->Height) return;
    int32 Opaque = 0, Clear = 0;
    for (int32 I = 0; I < Pixels.Num(); ++I)
    {
        const float Alpha = FMath::Clamp(1.f - Pixels[I].A, 0.f, 1.f);
        if (Alpha > .9f) ++Opaque;
        if (Alpha < .01f) ++Clear;
        // HDR scene capture stores inverse opacity. Convert to a premultiplied
        // BGRA overlay with a simple display curve; no color-key transparency.
        auto Channel = [Alpha](float Value)
        {
            const float Straight = FMath::Max(0.f, Value) / FMath::Max(Alpha, .001f);
            const float Mapped = Straight / (1.f + Straight);
            return static_cast<uint8>(FMath::Clamp(FMath::Pow(Mapped, 1.f / 2.2f) * Alpha * 255.f, 0.f, 255.f));
        };
        Native->Bytes[I * 4] = Channel(Pixels[I].B);
        Native->Bytes[I * 4 + 1] = Channel(Pixels[I].G);
        Native->Bytes[I * 4 + 2] = Channel(Pixels[I].R);
        Native->Bytes[I * 4 + 3] = static_cast<uint8>(Alpha * 255);
    }
    RECT Rect;
    GetWindowRect(Native->Window, &Rect);
    POINT Destination = {Rect.left, Rect.top}, Source = {0, 0};
    SIZE Size = {Native->Width, Native->Height};
    BLENDFUNCTION Blend = {AC_SRC_OVER, 0, 255, AC_SRC_ALPHA};
    if (!UpdateLayeredWindow(Native->Window, nullptr, &Destination, &Size, Native->DC, &Source, 0, &Blend, ULW_ALPHA)) return;
    ++PresentedFrames;
    // Optional authoring capture from the actual overlay pixels, without the
    // user's desktop behind it. Normal launches do not write preview images.
    FString PreviewName;
    if (PresentedFrames == 180 && FParse::Param(FCommandLine::Get(), TEXT("AuraPreviewImage")))
        PreviewName = TEXT("appearance-preview.png");
    if (PreviewName.IsEmpty() && PresentedFrames > 30 && Meta->Face && Meta->Face->GetAnimInstance() &&
        FParse::Param(FCommandLine::Get(), TEXT("AuraBlinkPreview")))
    {
        const float Closure = Meta->Face->GetAnimInstance()->GetCurveValue(TEXT("CTRL_expressions_eyeBlinkL"));
        if (Closure > PreviewBlinkPeak)
        {
            PreviewBlinkPeak = Closure;
            PreviewName = TEXT("blink-preview.png");
            FFileHelper::SaveStringToFile(FString::Printf(TEXT("{\"closure\":%.6f}"), Closure),
                *FPaths::Combine(AuraDataDirectory(), TEXT("blink-preview.json")));
        }
    }
    if (FParse::Param(FCommandLine::Get(), TEXT("AuraTransformationPreview")))
    {
        const auto* Wardrobe = GetOwner()->FindComponentByClass<UAuraWardrobeTransform>();
        if (Wardrobe)
        {
            const bool Active = Wardrobe->IsTransforming();
            const int32 Serial = Wardrobe->GetTransformationSerial();
            if (Serial != PreviewSerial) { PreviewSerial = Serial; PreviewFrame = 0; }
            if ((Active && PresentedFrames % 2 == 0) || (bPreviewTransforming && !Active))
                PreviewName = FString::Printf(TEXT("outfit-%02d-%03d.png"), Serial, PreviewFrame++);
            bPreviewTransforming = Active;
            if (PreviewName.IsEmpty() && !Active && Serial >= 4 && PresentedFrames % 2 == 0 &&
                ClothPreviewFrame < 120 && FParse::Param(FCommandLine::Get(), TEXT("AuraClothPreview")))
                PreviewName = FString::Printf(TEXT("cloth-%03d.png"),ClothPreviewFrame++);
        }
    }
    if (PreviewName.IsEmpty() && HairPreviewFrame < 90 && PresentedFrames % 3 == 0 &&
        FParse::Param(FCommandLine::Get(), TEXT("AuraHairPreview")))
    {
        const auto* Behavior = GetOwner()->FindComponentByClass<UAuraBehaviorComponent>();
        if (Behavior && (HairPreviewFrame > 0 || Behavior->Gesture == TEXT("nod")))
            PreviewName = FString::Printf(TEXT("hair-%03d.png"), HairPreviewFrame++);
    }
    if (PreviewName.IsEmpty() && PresentedFrames > 180 && ConversationPreviewFrame < 240 && PresentedFrames % 6 == 0 &&
        FParse::Param(FCommandLine::Get(), TEXT("AuraConversationPreview")))
    {
        const auto* Behavior = GetOwner()->FindComponentByClass<UAuraBehaviorComponent>();
        if (Behavior && (ConversationPreviewFrame > 0 || Behavior->Mode != TEXT("idle")))
            PreviewName = FString::Printf(TEXT("conversation-%03d.png"), ConversationPreviewFrame++);
    }
    if (!PreviewName.IsEmpty())
    {
        TArray<FColor> StraightPixels;
        StraightPixels.SetNumUninitialized(Pixels.Num());
        for (int32 I = 0; I < Pixels.Num(); ++I)
        {
            const uint8* P = Native->Bytes + I * 4;
            auto Straight = [P](uint8 Value) { return static_cast<uint8>(P[3] ? FMath::Min(255, int32(Value) * 255 / P[3]) : 0); };
            StraightPixels[I] = FColor(Straight(P[2]), Straight(P[1]), Straight(P[0]), P[3]);
        }
        TArray64<uint8> PNG;
        FImageUtils::PNGCompressImageArray(Native->Width, Native->Height, StraightPixels, PNG);
        FFileHelper::SaveArrayToFile(PNG, *FPaths::Combine(AuraDataDirectory(), PreviewName));
    }
    if (!bPresented && Opaque > 100 && Clear > Pixels.Num() / 2)
    {
        if (!FParse::Param(FCommandLine::Get(), TEXT("AuraCaptureOnly"))) ShowWindow(Native->Window, SW_SHOWNOACTIVATE);
        if (GEngine && GEngine->GameViewport && GEngine->GameViewport->GetWindow())
            GEngine->GameViewport->GetWindow()->HideWindow();
        bPresented = true;
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("{\"opaque_pixels\":%d,\"clear_pixels\":%d,\"width\":480,\"height\":720}"), Opaque, Clear),
            *FPaths::Combine(AuraDataDirectory(), TEXT("desktop-ready.json")));
    }
    const double Now = FPlatformTime::Seconds();
    if (bPresented && Now - LastStatusAt >= 1)
    {
        LastStatusAt = Now;
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("{\"presented_frames\":%d,\"opaque_pixels\":%d,\"clear_pixels\":%d}"), PresentedFrames, Opaque, Clear),
            *FPaths::Combine(AuraDataDirectory(), TEXT("desktop-status.json")));
    }
#endif
}

void UAuraDesktop::EndPlay(const EEndPlayReason::Type Reason)
{
#if PLATFORM_WINDOWS
    delete Native;
    Native = nullptr;
#endif
    Super::EndPlay(Reason);
}

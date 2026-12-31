#include "Aviao.h"
#include "GameFramework/WorldSettings.h"
#include "Mundo.h"
#include "Visuais.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "EngineUtils.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

// -HzFilme=arquivo (com -HzEm): grava planos com avião e câmera ditados quadro a quadro, a 60 por segundo de jogo, em Saved/Filme/<plano>/.
// "# nome espera visual clima hora" abre um plano; cada linha seguinte é um quadro: avião x y z guinada arfagem rolagem, câmera idem, campo de visão, cabo, leme (metros e graus, eixos da Unreal).
// FApp::SetUseFixedTimeStep não pega na 5.8: o passo do filme é travado no mundo
static void Relogio(UWorld* W, float De, float Ate) { W->GetWorldSettings()->MinUndilatedFrameTime = De; W->GetWorldSettings()->MaxUndilatedFrameTime = Ate; }

bool AAviao::Filmar()
{
	struct FPlano { FString Nome; double Espera; int32 V, C, H; TArray<TArray<double>> Q; };
	static TArray<FPlano> Planos; static int32 P = 0, N = -1; static double Desde = 0; static int32 Passo = 1; static const bool bMatte = FParse::Param(FCommandLine::Get(), TEXT("HzMatte")); // -HzMatte: os mesmos planos só com a aeronave, sem luz e no preto, em <plano>_m: é o recorte para pôr letreiro atrás dela
	static const bool bLiga = [&]
	{
		FString Arq; TArray<FString> L; FParse::Value(FCommandLine::Get(), TEXT("HzPasso="), Passo); if (!FParse::Value(FCommandLine::Get(), TEXT("HzFilme="), Arq) || !FFileHelper::LoadFileToStringArray(L, *Arq)) return false; // -HzPasso=20: só um quadro em cada 20, para conferir o enquadramento
		for (const FString& X : L) { TArray<FString> S; X.ParseIntoArrayWS(S); if (S.Num() == 6 && S[0] == TEXT("#")) Planos.Add({ S[1], FCString::Atod(*S[2]), FCString::Atoi(*S[3]), FCString::Atoi(*S[4]), FCString::Atoi(*S[5]), {} }); else if (S.Num() == 15 && Planos.Num()) { TArray<double> Q; for (auto& Y : S) Q.Add(FCString::Atod(*Y)); Planos.Last().Q.Add(Q); } }
		if (auto* C = Cast<APlayerController>(GetController()); C && C->GetHUD()) C->GetHUD()->bShowHUD = false;
		return Planos.Num() > 0;
	}();
	if (!bLiga) // -HzGrava=de/ate com -HzDesafio=0: teclas de verdade fazem a decolagem e a tela inteira, com o painel, vai para Saved/Filme/grava
	{
		static double De = -1, Ate = 0, Tg = 0; static int32 K = 0; static const bool bGrava = [] { FString G, A, B; if (!FParse::Value(FCommandLine::Get(), TEXT("HzGrava="), G) || !G.Split(TEXT("/"), &A, &B)) return false; De = FCString::Atod(*A); Ate = FCString::Atod(*B); return true; }(); if (!bGrava || Espera > 0 || GetWorld()->TimeSeconds < 12) return false;
		if (Tg == 0) { Relogio(GetWorld(), 1.f / 60, 1.f / 60); } Tg += 1. / 60; auto Tecla = [&](const FKey& K1, bool bQuer, bool& bTem) { if (bQuer != bTem) { bTem = bQuer; Cast<APlayerController>(GetController())->InputKey(FInputKeyEventArgs::CreateSimulated(K1, bQuer ? IE_Pressed : IE_Released, 1)); } }; static bool bR = false, bS = false, bD = false; Tecla(EKeys::R, Tg > 1 && Motor < 1, bR); Tecla(EKeys::S, Rola > F.VRodar() && GetActorRotation().Pitch < 7 || !bSolo && GetActorRotation().Pitch < 5, bS); Tecla(EKeys::D, !bSolo && Altura > 45 && Inclinacao() < .35, bD); if (Tg > Ate) FPlatformMisc::RequestExit(false); else if (Tg > De && K++ % Passo == 0) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Filme/grava/%04d.png"), K / Passo), true, false); return false;
	}
	if (P >= Planos.Num()) return true;
	if (bMatte) { for (TActorIterator<AActor> I(GetWorld()); I; ++I) if (*I != this && !I->IsHidden()) I->SetActorHiddenInGame(true); static bool bUma = false; if (!bUma) { bUma = true; if (auto* C = Cast<APlayerController>(GetController())) C->ConsoleCommand(TEXT("viewmode unlit")); } }
	const FPlano& X = Planos[P]; const double Agora = FPlatformTime::Seconds();
	if (N < 0) // espera em tempo real: terreno, texturas, sombras e exposição assentam no primeiro quadro
	{
		if (Desde == 0)
		{
			Desde = Agora; Relogio(GetWorld(), .0005f, .4f); Visual->Escolher(X.V, X.C, X.H); Bateu = 0; bLuzes = bFarois = X.H > 6;
			for (const auto& [K, V] : { TPair<const TCHAR*, float>{ TEXT("r.ScreenPercentage"), 130 }, { TEXT("r.MotionBlurQuality"), 4 }, { TEXT("t.MaxFPS"), 0 } }) if (auto* W = IConsoleManager::Get().FindConsoleVariable(K)) W->Set(V, ECVF_SetByConsole);
			Cam->PostProcessSettings.bOverride_MotionBlurAmount = Cam->PostProcessSettings.bOverride_MotionBlurMax = Cam->PostProcessSettings.bOverride_MotionBlurTargetFPS = true; Cam->PostProcessSettings.MotionBlurAmount = .5f; Cam->PostProcessSettings.MotionBlurMax = 4; Cam->PostProcessSettings.MotionBlurTargetFPS = 0;
		}
		if (Agora - Desde > X.Espera && (Mundo->Detalhe(GetActorLocation()) >= 12 || Agora - Desde > 60)) { UE_LOG(LogTemp, Display, TEXT("HZ filme %s: %d quadros, chao em %.1f m"), *X.Nome, X.Q.Num(), Solo(GetActorLocation()).Get(-999)); N = 0; Relogio(GetWorld(), 1.f / 60, 1.f / 60); }
	}
	const TArray<double>& Q = X.Q[FMath::Max(N, 0)]; Vel = FVector::ZeroVector; Treme = 0; static const double Fogo = [] { double V = 0; FParse::Value(FCommandLine::Get(), TEXT("HzPos="), V); return V; }(); Pos = Fogo; Motor = Fogo > 0 ? 1 : .8; if (N > 0) { const TArray<double>& A = X.Q[N - 1]; Mach = FVector::Dist(FVector(A[0], A[1], A[2]), FVector(Q[0], Q[1], Q[2])) * 60 / 340; } bTrem = F.TremFixo || X.Nome.StartsWith(TEXT("pouso")); TremT = bTrem; Flaps = FlapT = X.Nome.StartsWith(TEXT("pouso")) ? .75 : 0; // a velocidade do plano forma o cone de vapor Cabo = Q[13]; Leme = Q[14]; Asa = 0; Mola = 0;
	SetActorLocationAndRotation(FVector(Q[0], Q[1], Q[2]) * 100, FRotator(Q[4], Q[3], Q[5])); Cam->SetWorldLocationAndRotation(FVector(Q[6], Q[7], Q[8]) * 100, FRotator(Q[10], Q[9], Q[11])); Cam->SetFieldOfView(Q[12]);
	if (N >= 0)
	{
		if (N % Passo == 0) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Filme/%s%s/%04d.png"), *X.Nome, bMatte ? TEXT("_m") : TEXT(""), N / Passo), false, false);
		N += Passo; if (N >= X.Q.Num()) { N = -1; Desde = 0; P++; if (P >= Planos.Num()) { UE_LOG(LogTemp, Display, TEXT("HZ filme pronto")); GetWorldTimerManager().SetTimerForNextTick([] { FPlatformMisc::RequestExit(false); }); } }
	}
	return true;
}

#include "Visuais.h"
#include "Engine/World.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Mundo.h"
#include "Som.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpression.h"
#include "Misc/CommandLine.h"
#include "UObject/UObjectIterator.h"

namespace
{
	struct FLinha
	{
		const TCHAR* Nome; float SolAlt, SolLux; FLinearColor SolCor; float Azul, Poeira, Ozonio; // sol e ar
		float Neblina, NeblinaQueda, NeblinaInicio, Cobertura, Densidade, Tempestade; // neblina e nuvens
		float EvMin, EvMax, Ev, Brilho, Sat, Contraste; FVector4 Sombras, Luzes; float Vinheta, Grao, Raios; // câmera
		FLinearColor Clima; // chão molhado, luzes acesas, água clara, neon
		float Chuva, Estrelas, Desenho, Risco; // lente (M_Visual)
	};
	const FVector4 Um(1, 1, 1, 1);
	const FLinha Tabela[] = {
		{ TEXT("Natural"), 3.6f, 60000, FLinearColor::White, .05f, .0025f, .0035f, .006f, .05f, 60000, -.2f, .008f, 0, 9, 14, .4f, .55f, 1, 1, Um, Um, .25f, 0, 0, FLinearColor(0, 1, 0, 0), 0, 0, 0, 0 },
		{ TEXT("Cinema"), 5, 60000, FLinearColor(1, .93f, .84f), .05f, .004f, .0035f, .010f, .06f, 40000, -.15f, .008f, 0, 9, 14, .15f, .9f, 1.04f, 1.12f, FVector4(.86, 1.02, 1.12, 1), FVector4(1.08, 1, .88, 1), .5f, .35f, .25f, FLinearColor(.15f, 1, 0, 0), 0, 0, 0, 1 },
		{ TEXT("Vívido"), 48, 100000, FLinearColor(1, .98f, .94f), .0331f, .0025f, .0019f, .003f, .08f, 90000, -.25f, .008f, 0, 11, 16, .35f, .4f, 1.28f, 1.05f, Um, Um, .1f, 0, 0, FLinearColor(0, 0, .5f, 0), 0, 0, 0, 0 },
		{ TEXT("Névoa dourada"), 8, 70000, FLinearColor(1, .86f, .66f), .045f, .012f, .0025f, .055f, .55f, 5000, -.35f, .006f, 0, 9, 14, .3f, .8f, 1.05f, .97f, FVector4(1.03, 1, .95, 1), FVector4(1.05, 1, .92, 1), .2f, 0, .6f, FLinearColor(.1f, .8f, 0, 0), 0, 0, 0, 0 },
		{ TEXT("Tempestade"), 26, 9000, FLinearColor(.78f, .88f, 1), .04f, .012f, .002f, .035f, .10f, 8000, .25f, .03f, 1, 8, 13, -.35f, .6f, .72f, 1.08f, FVector4(.95, 1, 1.06, 1), Um, .4f, .15f, 0, FLinearColor(1, 1, 0, 0), 1, 0, 0, 0 },
		{ TEXT("Noite neon"), 30, 900, FLinearColor(.62f, .42f, 1), .035f, .006f, .001f, .020f, .12f, 15000, -.3f, .006f, 0, 7.2f, 8.1f, 0, 1.3f, 1.2f, 1.08f, FVector4(1, .92, 1.15, 1), FVector4(1.02, .96, 1.08, 1), .35f, .15f, 0, FLinearColor(.85f, 1, 0, 1), 0, .7f, 0, .6f },
		{ TEXT("Luar"), 38, 1300, FLinearColor(.60f, .76f, 1), .0331f, .0025f, .001f, .010f, .10f, 30000, -.4f, .005f, 0, 9.f, 9.8f, 0, .9f, .92f, 1.05f, FVector4(.9, 1, 1.14, 1), Um, .35f, .1f, 0, FLinearColor(0, .8f, 0, 0), 0, 1, 0, 0 },
		{ TEXT("Desenho"), 40, 90000, FLinearColor(1, .97f, .90f), .0331f, .0025f, .0019f, .004f, .08f, 80000, -.25f, .010f, 0, 11, 16, .45f, .35f, 1.35f, 1.0f, Um, Um, 0, 0, 0, FLinearColor(0, 0, .7f, 0), 0, 0, 1, 0 },
	};
	struct FHora { const TCHAR* Nome; float Alt, Az, Lux; FLinearColor Cor; float Azul, Poeira, Ozonio, EvMin, EvMax, Ev, Estrelas, Luzes; }; // Az: de onde o sol (ou a lua) vem, em graus a partir do norte
	const FHora Horas[] = {
		{ TEXT("Do visual") }, { TEXT("Agora") },
		{ TEXT("Amanhecer"), 3.6f, 80, 60000, FLinearColor::White, .05f, .0025f, .0035f, 9, 14, .4f, 0, 1 },
		{ TEXT("Manhã"), 30, 60, 95000, FLinearColor(1, .97f, .92f), .0331f, .0025f, .0019f, 11, 16, .35f, 0, 0 },
		{ TEXT("Tarde"), 42, 305, 100000, FLinearColor(1, .98f, .94f), .0331f, .0025f, .0019f, 11, 16, .35f, 0, 0 },
		{ TEXT("Pôr do sol"), 3.2f, 278, 60000, FLinearColor(1, .95f, .88f), .05f, .0035f, .0035f, 9, 14, .4f, 0, 1 },
		{ TEXT("Crepúsculo"), -2.2f, 278, 60000, FLinearColor::White, .0331f, .003f, .0016f, 7, 14, .1f, .35f, 1 },
		{ TEXT("Noite"), 38, 60, 420, FLinearColor(.60f, .76f, 1), .0331f, .0025f, .001f, 7.6f, 8.4f, 0, 1, 1 },
		{ TEXT("Madrugada"), 18, 285, 300, FLinearColor(.58f, .72f, 1), .0331f, .0025f, .001f, 7.4f, 8.2f, -.1f, 1, .25f },
	};
	struct FClima { const TCHAR* Nome; float Cobertura, Densidade, Tempestade, Neblina, Queda, Inicio, Lux, Chuva, Molhado, Sat; bool bRaios; };
	const FClima Climas[] = {
		{ TEXT("Do visual") },
		{ TEXT("Céu limpo"), -.6f, .004f, 0, .003f, .08f, 90000, 1, 0, 0, 1, false },
		{ TEXT("Poucas nuvens"), -.25f, .008f, 0, .006f, .05f, 60000, 1, 0, 0, 1, false },
		{ TEXT("Nublado"), .20f, .020f, .35f, .016f, .09f, 20000, .30f, 0, 0, .85f, false },
		{ TEXT("Chuva"), .20f, .025f, .45f, .026f, .10f, 9000, .30f, .7f, 1, .78f, false },
		{ TEXT("Tempestade"), .28f, .034f, 1, .040f, .10f, 7000, .08f, 1, 1, .7f, true },
		{ TEXT("Nevoeiro"), -.2f, .008f, 0, .22f, .30f, 0, .4f, 0, .3f, .85f, false },
	};
	/** Sol de verdade no Rio neste minuto: altura e azimute em graus. */
	FVector2D SolAgora()
	{
		const FDateTime U = FDateTime::UtcNow(); const double D = U.GetDayOfYear() + U.GetTimeOfDay().GetTotalHours() / 24, B1 = 2 * PI * (D - 81) / 364, De = FMath::DegreesToRadians(23.45) * FMath::Sin(B1), Eq = 9.87 * FMath::Sin(2 * B1) - 7.53 * FMath::Cos(B1) - 1.5 * FMath::Sin(B1), Ho = FMath::DegreesToRadians(15 * (U.GetTimeOfDay().GetTotalHours() - 43.2 / 15 + Eq / 60 - 12)), La = FMath::DegreesToRadians(-22.95);
		const double Al = FMath::Asin(FMath::Sin(La) * FMath::Sin(De) + FMath::Cos(La) * FMath::Cos(De) * FMath::Cos(Ho)), Az = FMath::Atan2(-FMath::Sin(Ho) * FMath::Cos(De), FMath::Cos(La) * FMath::Sin(De) - FMath::Sin(La) * FMath::Cos(De) * FMath::Cos(Ho)); return FVector2D(FMath::RadiansToDegrees(Al), FMath::Fmod(FMath::RadiansToDegrees(Az) + 360, 360.));
	}
	constexpr double Escurece = .3, Espera = .35, Clareia = .45; // a espera cobre a nova captura do céu
	template <class C> C* Acha(const UWorld* W) { for (TObjectIterator<C> I; I; ++I) if (I->GetWorld() == W) return *I; return nullptr; }
}

UVisuais::UVisuais() { PrimaryComponentTick.bCanEverTick = true; }

bool UVisuais::LigaRelevo(UMaterial* M, UMaterialExpression* E)
{
#if WITH_EDITORONLY_DATA
	if (M && E) { M->GetEditorOnlyData()->Displacement.Connect(0, E); return true; }
#endif
	return false;
}

void UVisuais::BeginPlay()
{
	Super::BeginPlay(); auto* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Visual.M_Visual")); auto* Cam = GetOwner()->FindComponentByClass<UCameraComponent>();
	if (!M || !Cam) { UE_LOG(LogTemp, Error, TEXT("HZ sem M_Visual ou câmera")); return; }
	Lente = UMaterialInstanceDynamic::Create(M, this); Cam->PostProcessSettings.AddBlendable(Lente, 0);
	if (auto* N = Acha<UVolumetricCloudComponent>(GetWorld())) if (auto* Mn = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Nuvem.M_Nuvem"))) { Camada = N; Nuvem = UMaterialInstanceDynamic::Create(Mn, this); N->SetMaterial(Nuvem); N->SetLayerHeight(3.2f); N->SetViewSampleCountScale(2.5f); /* a altura do volume de nuvens.py */ }
	if (FParse::Value(FCommandLine::Get(), TEXT("HzVisual="), Qual)) Qual = FMath::Clamp(Qual, 0, int32(UE_ARRAY_COUNT(Tabela)) - 1);
	FParse::Value(FCommandLine::Get(), TEXT("HzClima="), Clima); FParse::Value(FCommandLine::Get(), TEXT("HzHora="), Hora); Clima = FMath::Clamp(Clima, 0, int32(UE_ARRAY_COUNT(Climas)) - 1); Hora = FMath::Clamp(Hora, 0, int32(UE_ARRAY_COUNT(Horas)) - 1);
	Aplicar();
}

TArray<FString> UVisuais::Nomes(int32 Lista) { TArray<FString> R; if (Lista == 0) for (auto& X : Tabela) R.Add(X.Nome); else if (Lista == 1) for (auto& X : Climas) R.Add(X.Nome); else for (auto& X : Horas) R.Add(X.Nome); return R; }
FString UVisuais::Proximo() { Escolher(Qual + 1, Clima, Hora); return FString(TEXT("Visual: ")) + Tabela[Qual].Nome; }

void UVisuais::Escolher(int32 V, int32 C, int32 H) { Qual = V % UE_ARRAY_COUNT(Tabela); Clima = C % UE_ARRAY_COUNT(Climas); Hora = H % UE_ARRAY_COUNT(Horas); if (Troca < 0) Troca = 0; else if (Troca > Escurece) Troca = Escurece * .99; }

void UVisuais::TickComponent(float Dt, ELevelTick Tipo, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Tipo, Fn);
	if (Abobada && Abobada->IsVisible()) if (const auto* Cv = UGameplayStatics::GetPlayerCameraManager(this, 0)) Abobada->SetWorldLocation(Cv->GetCameraLocation());
	Altura(false); Raios(Dt); Boreal();
	if (const auto* Cv = UGameplayStatics::GetPlayerCameraManager(this, 0)) if (Camada) // dentro da nuvem, o ar até a aeronave fica limpo: 80 m de vapor escondiam um A380
	{
		const FBoxSphereBounds B = GetOwner()->GetRootComponent()->Bounds; const float Km = FMath::Min(400., (FVector::Dist(Cv->GetCameraLocation(), B.Origin) + B.SphereRadius) / 100) / 1000; if (FMath::Abs(Km - Camada->TracingStartDistanceFromCamera) > .005f) Camada->SetTracingStartDistanceFromCamera(Km);
	}

	if (Chuva > 0 && (Troveja -= Dt) < 0) { if (auto* S = GetOwner()->FindComponentByClass<USom>()) S->Estronda(false, FMath::FRandRange(0., bRaios ? .8 : .25), 0); Troveja = bRaios ? FMath::FRandRange(7., 18.) : FMath::FRandRange(25., 60.); } // trovão de raio que ninguém viu
	if (Troca < 0) return; const double Antes = Troca; Troca += FMath::Min(Dt, .05f);
	auto* C = UGameplayStatics::GetPlayerCameraManager(this, 0); if (Antes < Escurece && Troca >= Escurece) { Aplicar(); if (C) C->SetGameCameraCutThisFrame(); }
	const double Volta = Troca - Escurece - Espera; if (C) C->SetManualCameraFade(Volta < 0 ? FMath::Min(1., Troca / Escurece) : FMath::Max(0., 1 - Volta / Clareia), FLinearColor::Black, false); if (Volta > Clareia) Troca = -1;
}

void UVisuais::Altura(bool bJa)
{
	if (bJa) Acima = -1; // se a câmera ou o mundo ainda não nasceram, o próximo quadro aplica
	const auto* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0); const auto* M = Acha<AMundo>(GetWorld()); auto* Cm = GetOwner()->FindComponentByClass<UCameraComponent>(); if (!Cam || !M || !Cm || !Lente) return;
	const double Teto = M->BaseNuvem + 3.2 * (.17 + 1.4 * (.16 + .22 * Tempesta)), A = SolCheio > SolBaixo || Chuva > 0 || bNoite && Clima != 1 ? FMath::SmoothStep(Teto - .7, Teto, Cam->GetCameraLocation().Z / 1e5) : 0; /* km; o mesmo manto de M_Nuvem */ if (FMath::Abs(A - Acima) < .01) return;
	Acima = A; Lente->SetScalarParameterValue(TEXT("Chuva"), Chovendo()); Cm->PostProcessSettings.WeightedBlendables.Array.Last().Weight = bLente || Chovendo() > .01 ? 1 : 0; // no Natural a passada nem roda
	EvMin = FMath::Lerp(OlhoBaixo, OlhoAlto, A); Ev = FMath::Lerp(EvBase, EvAlto, A); LuzCasco = bNoite || LuzCasco > 0 ? .8 * FMath::Pow(2., EvMin - Ev) : 0; /* a luz do casco acompanha a exposição */ Cm->PostProcessSettings.AutoExposureBias = Ev; if (auto* S = Acha<UDirectionalLightComponent>(GetWorld())) S->SetIntensity(FMath::Lerp(SolBaixo, bNoite ? SolCheio * .6 : SolCheio, A * A)); /* o mar de nuvens ao luar é escuro: com a lua cheia do jogo ele parecia dia */
}

// Aurora: só de noite e perto do oval que cerca cada polo magnético. Sempre há um véu; a cada um ou dois minutos ela explode e a borda de baixo fica rosa.
void UVisuais::Boreal()
{
	Aurora = 0; const auto* Cv = UGameplayStatics::GetPlayerCameraManager(this, 0); if (!Cv || !MatCeu || !Abobada || !Abobada->IsVisible()) return;
	const FVector2D L = AMundo::LatLon(Cv->GetCameraLocation()); const double La = FMath::DegreesToRadians(L.X), Dl = FMath::DegreesToRadians(-72.7 - L.Y), Lp = FMath::DegreesToRadians(80.7), Mag = FMath::RadiansToDegrees(FMath::Asin(FMath::Sin(La) * FMath::Sin(Lp) + FMath::Cos(La) * FMath::Cos(Lp) * FMath::Cos(Dl))), S = Mag < 0 ? -1 : 1;
	const FVector2D P = FVector2D(FMath::Sin(Dl) * FMath::Cos(Lp), -(FMath::Cos(La) * FMath::Sin(Lp) - FMath::Sin(La) * FMath::Cos(Lp) * FMath::Cos(Dl))).GetSafeNormal() * S; // x leste, y sul
	Aurora = Noturno * FMath::SmoothStep(52., 60., Mag * S) * (.45 + .85 * FMath::SmoothStep(-.1, .45, double(FMath::PerlinNoise1D(GetWorld()->TimeSeconds / 38 + .35))));
	MatCeu->SetScalarParameterValue(TEXT("Aurora"), Aurora); MatCeu->SetVectorParameterValue(TEXT("Polo"), FLinearColor(P.X, P.Y, Mag * S - 66, 0));
	if (auto* C = Acha<USkyLightComponent>(GetWorld())) if (const FLinearColor Cor = FMath::Lerp(FLinearColor::White, FLinearColor(.45f, 1, .62f), FMath::Min(1., Aurora) * .8); !C->GetLightColor().Equals(Cor, .02f)) C->SetLightColor(Cor); // o chão e o casco pegam o verde do céu
}

void UVisuais::Cair()
{
	static const int32 Fixo = [] { int32 V = -1; FParse::Value(FCommandLine::Get(), TEXT("HzRaio="), V); return FMath::Min(V, 5); }(); // para as fotos: sempre este tipo, à frente e aceso
	auto* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0); auto* M = Acha<AMundo>(GetWorld()); if (!Cam || !M) return;
	const double S = FMath::FRand(); const int32 Tipo = Fixo >= 0 ? Fixo : S < .24 ? 0 : S < .40 ? 1 : S < .47 ? 2 : S < .72 ? 3 : S < .97 ? 4 : 5; UStaticMesh* Malha = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Objetos/Raio%d.Raio%d"), Tipo, Tipo)); if (!Malha) return;
	if (!Feixe)
	{
		Feixe = NewObject<UStaticMeshComponent>(GetOwner()); Feixe->SetMobility(EComponentMobility::Movable); Feixe->SetCollisionEnabled(ECollisionEnabled::NoCollision); Feixe->SetCastShadow(false); Feixe->SetBoundsScale(1.5f); Feixe->RegisterComponent();
		Clarao = NewObject<UPointLightComponent>(GetOwner()); Clarao->SetMobility(EComponentMobility::Movable); Clarao->SetCastShadows(false); Clarao->SetAttenuationRadius(900000); Clarao->SetLightColor(FLinearColor(.70f, .78f, 1)); Clarao->SetSourceRadius(3000); Clarao->RegisterComponent();
	}
	const double Rumo = FMath::DegreesToRadians(Cam->GetCameraRotation().Yaw + (Fixo >= 0 ? 6 : FMath::FRand() < .7 ? FMath::FRandRange(-50., 50.) : FMath::FRandRange(0., 360.))), D = (Fixo >= 0 ? 4000 : FMath::FRandRange(2200., 10000.)) * (Tipo == 3 || Tipo == 4 ? 2.6 : 1); /* os da nuvem, mais longe: de perto ficariam acima do quadro */
	FVector P = Cam->GetCameraLocation() + FVector(FMath::Cos(Rumo), FMath::Sin(Rumo), 0) * D * 100; const double Chao = FMath::Max(0., M->Chao(P).Get(0)) * 100, Nuvens = (M->BaseNuvem + .25) * 1e5, Alto = FMath::Max(30000., Nuvens - Chao); const bool bDeitado = Tipo == 3 || Tipo == 4; const double Es = bDeitado ? FMath::FRandRange(1.2, 2.) : Alto / 150000;
	P.Z = bDeitado ? FMath::Max(Nuvens + FMath::FRandRange(-12000., 60000.), Chao + 30000) : Chao; /* os deitados correm por baixo ou por dentro da nuvem */ Feixe->SetStaticMesh(Malha); if (!MatFeixe) MatFeixe = UMaterialInstanceDynamic::Create(Malha->GetMaterial(0), this); Feixe->SetMaterial(0, MatFeixe); MatFeixe->SetScalarParameterValue(TEXT("Dentro"), bDeitado); { const FVector N(P.X, P.Y, FMath::Max(P.Z, Nuvens) + 20000); LuzNuvem = FLinearColor(N.X / 100, N.Y / 100, N.Z / 100, bDeitado ? 1 : .5f); } Feixe->SetWorldTransform(FTransform(FRotator(0, FMath::FRandRange(0., 360.), 0), P, FVector(Es))); Clarao->SetWorldLocation(P + FVector(0, 0, bDeitado ? -5000 : Alto * .4));
	const double Km = (P - Cam->GetCameraLocation()).Size() / 1e5, Ouve = FMath::Clamp(1.2 - Km / 12, .1, 1.) * (Acima > .5 ? .5 : 1), Som = .1 + Km * .32; if (auto* So = GetOwner()->FindComponentByClass<USom>()) { So->Estronda(true, Ouve, Som); So->Estronda(false, Ouve * .8, Som + FMath::FRandRange(1., 2.2)); } // shortcut: o som chega em um décimo do tempo real (3 s por km), senão ninguém liga o estalo ao raio
	Perto = FMath::Clamp(1.25 - D / 10000, .25, 1.); Raio = 0; Descida = bDeitado ? FMath::FRandRange(.25, .5) : FMath::FRandRange(.08, .16); Golpes = { Descida }; for (int32 N = Tipo == 2 ? FMath::RandRange(0, 1) : FMath::RandRange(1, 4); N > 0; N--) Golpes.Add(Golpes.Last() + FMath::FRandRange(.05, .14)); if (Fixo >= 0) { Descida = .01; Golpes = { 1e9 }; }
}

void UVisuais::Raios(double Dt)
{
	if (!bRaios) { if (Raio >= 0 && Feixe) { Feixe->SetVisibility(false); Clarao->SetVisibility(false); if (Nuvem) Nuvem->SetScalarParameterValue(TEXT("Acende"), 0); if (auto* Cm = GetOwner()->FindComponentByClass<UCameraComponent>()) Cm->PostProcessSettings.AutoExposureBias = Ev; } Raio = -1; return; }
	if (Raio < 0) { Raio = FMath::Min(Raio + Dt, 0.); if (Raio < 0) return; Cair(); if (!Feixe) { Raio = -3; return; } }
	Raio += Dt; double Fo = 0, Ga = 0; for (int32 I = 0; I < Golpes.Num(); I++) if (const double A = Raio - Golpes[I]; A >= 0) { const double B = FMath::Exp(-A / (I + 1 == Golpes.Num() ? .11 : .035)); Fo = FMath::Max(Fo, B); if (I == 0) Ga = B; } // só o primeiro golpe acende os galhos; os outros repetem o tronco
	const double Ceu = Raio >= Golpes[0] ? FMath::Exp(-(Raio - Golpes[0]) / .22) : Golpes[0] > 1e8 ? 1 : 0; /* um pulso só por raio: céu piscando faz mal a quem é sensível */ const bool bFixo = Golpes[0] > 1e8, bDesce = Raio < Descida, bFim = Raio > (bFixo ? 2 : Golpes.Last() + .6); if (bFixo) Fo = Ga = 1; else if (bDesce) Fo = Ga = .10;
	Feixe->SetVisibility(!bFim); Clarao->SetVisibility(!bFim); MatFeixe->SetScalarParameterValue(TEXT("Frente"), bDesce ? Raio / Descida : 1.1); MatFeixe->SetScalarParameterValue(TEXT("Tronco"), Fo); MatFeixe->SetScalarParameterValue(TEXT("Galho"), Ga); Clarao->SetIntensity(Ceu * 4e9); if (Nuvem) { Nuvem->SetVectorParameterValue(TEXT("Clarao"), LuzNuvem); Nuvem->SetScalarParameterValue(TEXT("Acende"), bFim ? 0 : Ceu * LuzNuvem.A); }
	if (auto* Cm = GetOwner()->FindComponentByClass<UCameraComponent>()) Cm->PostProcessSettings.AutoExposureBias = Ev + (bFim ? 0 : .9 * Ceu * Perto * (1 - Acima)); // o céu inteiro clareia junto, mais quando cai perto
	if (bFim) Raio = bFixo ? -.01 : -FMath::FRandRange(1.5, 6.);
}

void UVisuais::Aplicar()
{
	FLinha V = Tabela[Qual]; const UWorld* W = GetWorld(); double Az = 80; bRaios = Clima ? Climas[Clima].bRaios : V.Tempestade > 0;
	if (Hora)
	{
		FHora H = Horas[Hora]; if (Hora == 1) { const FVector2D S = SolAgora(); const bool bCedo = S.Y < 180; H = Horas[S.X > 12 ? (bCedo ? 3 : 4) : S.X > -1 ? (bCedo ? 2 : 5) : S.X > -9 ? 6 : bCedo && S.X < -20 ? 8 : 7]; if (S.X > -9) { H.Alt = S.X > -1 ? FMath::Max(2., S.X) : FMath::Max(-5., S.X); H.Az = S.Y; } }
		V.SolAlt = H.Alt; Az = H.Az; V.SolLux = H.Lux; V.SolCor = H.Cor; V.Azul = H.Azul; V.Poeira = H.Poeira; V.Ozonio = H.Ozonio; V.EvMin = H.EvMin; V.EvMax = H.EvMax; V.Ev = H.Ev; V.Estrelas = H.Estrelas; V.Clima.G = H.Luzes;
	}
	SolCheio = V.SolLux; bNoite = V.Estrelas > .3f && V.SolLux < 3000; if (Hora > 1 && Hora < 6) V.Estrelas = 0;
	OlhoAlto = V.EvMin; EvAlto = V.Ev;
	if (Clima)
	{
		const FClima& C = Climas[Clima]; V.Cobertura = C.Cobertura; V.Densidade = C.Densidade; V.Tempestade = C.Tempestade; V.Neblina = C.Neblina; V.NeblinaQueda = C.Queda; V.NeblinaInicio = C.Inicio; V.SolLux *= bNoite ? FMath::Max(C.Lux, .45f) : C.Lux; V.Chuva = C.Chuva; V.Clima.R = C.Molhado; V.Sat *= C.Sat;
		if (C.Lux < 1) { V.EvMin = FMath::Max(bNoite ? 4.f : 6.5f, V.EvMin - (bNoite ? 3.f : 1.5f)); V.Ev -= bNoite ? (C.bRaios ? .9f : .4f) : C.bRaios ? 1.75f : .75f; /* tempestade é escura; de noite o olho se acostuma e ainda separa céu, nuvem e chão */ V.Raios = 0; if (V.Clima.G == 0) V.Clima.G = C.Lux < .2f ? 1 : 0; }
	}
	LuzCasco = bNoite || V.Estrelas > 0 ? .8 * FMath::Pow(2.f, V.EvMin) : 0; /* acompanha o olho: acostumado ao escuro, precisa de menos luz */
	OlhoBaixo = EvMin = V.EvMin; EvMax = V.EvMax; if (!bNoite) { OlhoAlto = EvMin; EvAlto = FMath::Max(V.Ev, 0.f); } EvBase = Ev = V.Ev; SolBaixo = V.SolLux; Tempesta = V.Tempestade; Chuva = V.Chuva; bLente = V.Desenho + V.Risco > 0;
	if (auto* S = Acha<UDirectionalLightComponent>(W)) { FRotator R = S->GetComponentRotation(); R.Pitch = -V.SolAlt; const double Ar = FMath::DegreesToRadians(Az); R.Yaw = FMath::RadiansToDegrees(FMath::Atan2(FMath::Cos(Ar), -FMath::Sin(Ar))); S->SetWorldRotation(R); S->SetIntensity(V.SolLux); S->bCastCloudShadows = V.Cobertura > 0; S->CloudShadowExtent = 40; S->CloudShadowStrength = bNoite ? .55f : 1; S->MarkRenderStateDirty(); /* céu fechado barra o sol: some a sombra dura no chão */ S->SetLightColor(V.SolCor); S->SetEnableLightShaftBloom(V.Raios > 0); S->SetBloomScale(V.Raios); S->SetBloomTint(FColor(255, 214, 160)); }
	if (auto* A = Acha<USkyAtmosphereComponent>(W)) { A->SetRayleighScatteringScale(V.Azul); A->SetMieScatteringScale(V.Poeira); A->SetOtherAbsorptionScale(V.Ozonio); }
	if (auto* N = Acha<UExponentialHeightFogComponent>(W)) { N->SetFogDensity(V.Neblina); N->SetFogHeightFalloff(V.NeblinaQueda); N->SetStartDistance(V.NeblinaInicio); }
	if (Nuvem) { Nuvem->SetScalarParameterValue(TEXT("Cloud_GlobalCoverage"), V.Cobertura); Nuvem->SetScalarParameterValue(TEXT("Cloud_GlobalDensity"), V.Densidade); Nuvem->SetScalarParameterValue(TEXT("StormClouds"), V.Tempestade); }
	if (auto* M = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Materiais/MPC_Vento.MPC_Vento"))) if (auto* I = GetWorld()->GetParameterCollectionInstance(M)) I->SetVectorParameterValue(TEXT("Clima"), V.Clima);
	auto* Cam = GetOwner()->FindComponentByClass<UCameraComponent>(); if (!Cam || !Lente) return; FPostProcessSettings& P = Cam->PostProcessSettings;
	#define HZP(Campo, X) P.bOverride_##Campo = true; P.Campo = X;
	HZP(AutoExposureMinBrightness, V.EvMin) HZP(AutoExposureMaxBrightness, V.EvMax) HZP(AutoExposureBias, V.Ev) HZP(BloomIntensity, V.Brilho) HZP(ColorSaturation, FVector4(1, 1, 1, V.Sat)) HZP(ColorContrast, FVector4(1, 1, 1, V.Contraste)) HZP(ColorGainShadows, V.Sombras) HZP(ColorGainHighlights, V.Luzes) HZP(VignetteIntensity, V.Vinheta) HZP(FilmGrainIntensity, V.Grao)
	#undef HZP
	if (!Abobada && V.Estrelas > 0) if (auto* Mc = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Ceu.M_Ceu")))
	{
		Abobada = NewObject<UStaticMeshComponent>(GetOwner()); Abobada->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"))); Abobada->SetMobility(EComponentMobility::Movable); Abobada->SetCollisionEnabled(ECollisionEnabled::NoCollision); Abobada->SetCastShadow(false); Abobada->bVisibleInRealTimeSkyCaptures = false; Abobada->bVisibleInReflectionCaptures = false; Abobada->bAffectDistanceFieldLighting = false; Abobada->SetWorldScale3D(FVector(2e6)); Abobada->RegisterComponent(); MatCeu = UMaterialInstanceDynamic::Create(Mc, this); Abobada->SetMaterial(0, MatCeu);
	}
	if (Abobada) { Abobada->SetVisibility(V.Estrelas > 0); const double Ar = FMath::DegreesToRadians(Az), Al = FMath::DegreesToRadians(V.SolAlt); MatCeu->SetScalarParameterValue(TEXT("Estrelas"), V.Estrelas); MatCeu->SetScalarParameterValue(TEXT("Lua"), bNoite); MatCeu->SetVectorParameterValue(TEXT("LuaD"), FLinearColor(FMath::Sin(Ar) * FMath::Cos(Al), -FMath::Cos(Ar) * FMath::Cos(Al), FMath::Sin(Al))); }
	Lente->SetScalarParameterValue(TEXT("Desenho"), V.Desenho); Lente->SetScalarParameterValue(TEXT("Risco"), V.Risco);
	Noturno = FMath::Clamp(V.Estrelas, 0.f, 1.f); if (Noturno <= 0) if (auto* C = Acha<USkyLightComponent>(GetWorld())) C->SetLightColor(FLinearColor::White);
	Altura(true);
	UE_LOG(LogTemp, Display, TEXT("HZ visual %d %s"), Qual, V.Nome);
}

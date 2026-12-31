#include "Aviao.h"
#include "Visuais.h"
#include "Mundo.h"
#include "Som.h"
#include "Atualiza.h"
#include "Idioma.h"
#include "ProceduralMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ContentStreaming.h"
#include "Engine/Canvas.h"
#include "CanvasTypes.h"
#include "CanvasItem.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "TextureResource.h"
#include "Fonts/FontMeasure.h"
#include "Slate/SGameLayerManager.h"
#include "Widgets/SWindow.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "Framework/Application/SlateApplication.h"
#include "Engine/StaticMesh.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ConfigCacheIni.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"

namespace
{
	constexpr double G = 9.80665, Nos = .514444;
	const TCHAR* const Cameras[] = { TEXT("Cabine"), TEXT("Atrás"), TEXT("Asa"), TEXT("Passagem"), TEXT("Órbita"), TEXT("Torre") };
	const double Combs[] = { .1, .25, .6, 1 }, Cargas[] = { 0, .5, 1 }, Pots[] = { .8, 1, 1.25, 1.5 };
	const TPair<const TCHAR*, FLinearColor> Tintas[] = { { TEXT("Original"), FLinearColor(0, 0, 0, 0) }, { TEXT("Branco"), FLinearColor(.80f, .80f, .78f, 1) }, { TEXT("Grafite"), FLinearColor(.045f, .050f, .056f, 1) }, { TEXT("Vermelho"), FLinearColor(.42f, .018f, .014f, 1) }, { TEXT("Azul"), FLinearColor(.018f, .070f, .32f, 1) }, { TEXT("Verde"), FLinearColor(.020f, .16f, .060f, 1) }, { TEXT("Amarelo"), FLinearColor(.78f, .47f, .015f, 1) }, { TEXT("Laranja"), FLinearColor(.72f, .16f, .010f, 1) } };
	const TPair<const TCHAR*, FLinearColor> Fumos[] = { { TEXT("Branca"), FLinearColor(.9f, .9f, .9f) }, { TEXT("Verde"), FLinearColor(.03f, .55f, .12f) }, { TEXT("Amarela"), FLinearColor(.95f, .68f, .04f) }, { TEXT("Azul"), FLinearColor(.04f, .16f, .75f) }, { TEXT("Vermelha"), FLinearColor(.75f, .04f, .03f) } };
	const TCHAR* const Ventos[] = { TEXT("Calmo"), TEXT("Brisa"), TEXT("Forte"), TEXT("Vendaval") };
	double Ro(double H) { return H < 11000 ? 1.225 * FMath::Pow(1 - 2.25577e-5 * H, 4.2559) : .3639 * FMath::Exp((11000 - H) / 6341.6); }
	double Som(double H) { return FMath::Max(295., 340.3 - .0041 * H); }
	FString Pasta() { return FPaths::ProjectContentDir() / TEXT("Dados/"); }
	FVector Eixo3(const TArray<TSharedPtr<FJsonValue>>& V) { return FVector(-V[2]->AsNumber(), V[0]->AsNumber(), V[1]->AsNumber()) * 100; } // jogo (x direita, y cima, z cauda) -> Unreal
	TArray<double> Lista(const TArray<TSharedPtr<FJsonValue>>& V) { TArray<double> R; for (auto& X : V) R.Add(X->AsNumber()); return R; }
	TSharedPtr<FJsonObject> Json(const FString& Id) { FString T; TSharedPtr<FJsonObject> J; if (FFileHelper::LoadFileToString(T, *(Pasta() / Id + TEXT(".json")))) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), J); return J; }
	const TPair<FString, FString> Categorias[] = { { TEXT("geral"), TEXT("Aviação geral") }, { TEXT("planador"), TEXT("Planadores") }, { TEXT("exec"), TEXT("Executivos e transporte") }, { TEXT("linha"), TEXT("Linha aérea") }, { TEXT("caca"), TEXT("Militares") }, { TEXT("heli"), TEXT("Helicópteros") }, { TEXT("ficcao"), TEXT("Ficção") } };
	int32 Ordem(const FString& Cat) { for (int32 I = 0; I < 7; I++) if (Categorias[I].Key == Cat) return I; return 7; }
}

bool FFicha::Ler(const FString& Qual)
{
	const TSharedPtr<FJsonObject> J = Json(Qual); if (!J) return false;
	const TSharedPtr<FJsonObject> V = J->GetObjectField(TEXT("voo")); auto N = [&](const TCHAR* K, double D) { double X; return V->TryGetNumberField(K, X) ? X : D; };
	Id = Qual; Nome = J->GetStringField(TEXT("nome")); Tipo = J->GetStringField(TEXT("kind")); Cat = J->GetStringField(TEXT("cat")); Era = J->GetStringField(TEXT("era")); Desc = J->GetStringField(TEXT("desc")); Teto = J->GetNumberField(TEXT("ceil")); Cruzeiro = J->GetArrayField(TEXT("cruise"))[0]->AsNumber();
	const auto &Mi = J->GetArrayField(TEXT("bmin")), &Ma = J->GetArrayField(TEXT("bmax")); Apoio = -Mi[1]->AsNumber(); for (auto& X : J->GetArrayField(TEXT("moveis"))) if (X->AsObject()->GetStringField(TEXT("t")) == TEXT("trem")) Apoio = N(TEXT("hgt"), Apoio); Sentado = FMath::RadiansToDegrees(FMath::Abs(N(TEXT("sit"), 0))); Largura = Ma[0]->AsNumber() - Mi[0]->AsNumber(); Tamanho = Ma[2]->AsNumber() - Mi[2]->AsNumber();
	Massa = N(TEXT("mass"), 1000); S = N(TEXT("S"), 10); CLa = N(TEXT("CLa"), 5); CL0 = N(TEXT("CL0"), 0); CLmax = N(TEXT("CLmax"), 1.4); CD0 = N(TEXT("CD0"), .02); K = N(TEXT("K"), .05); Vs0 = Vs = N(TEXT("vs"), 30); Vsf0 = Vsf = N(TEXT("vsf"), Vs); MassaRef = Massa; Vazio = N(TEXT("empty"), Massa); CombMax = N(TEXT("fuelMax"), 0); CargaMax = N(TEXT("payMax"), 0); PodePairar = J->GetNumberField(TEXT("hover")) > 0 || Tipo == TEXT("hover"); { const auto &Ol = J->GetArrayField(TEXT("eye")), &Cg = J->GetArrayField(TEXT("cg")); Olho = FVector(Cg[1]->AsNumber() - Ol[2]->AsNumber(), Ol[0]->AsNumber(), Ol[1]->AsNumber() - Cg[0]->AsNumber()) * 100; } DCL = N(TEXT("dCL"), 0);
	Vmax = N(TEXT("vne"), N(TEXT("vmax"), 100)); /* helicópteros só trazem vmax */ NzMax = N(TEXT("gmax"), 3); NzMin = N(TEXT("gmin"), -1); RolMax = FMath::Clamp(N(TEXT("pmax"), .6), .25, 4.); Comp = N(TEXT("L"), 10); Env = N(TEXT("b"), 10);
	Paira = Tipo != TEXT("plane"); Pos = J->GetNumberField(TEXT("ab")) > 0; V0 = Paira ? Vmax * .5 : FMath::Clamp(N(TEXT("Vc"), 100) * .7, Vs * 1.6, 200.);
	Hs = Lista(J->GetArrayField(TEXT("hs"))); Ms = Lista(J->GetArrayField(TEXT("ms"))); Wave = Lista(J->GetArrayField(TEXT("wave")));
	TSeco.Reset(); TPos.Reset(); for (auto& X : J->GetArrayField(TEXT("seco"))) TSeco.Add(Lista(X->AsArray())); for (auto& X : J->GetArrayField(TEXT("pos"))) TPos.Add(Lista(X->AsArray()));
	return true;
}

double FFicha::Empuxo(double H, double M, bool bPos) const
{
	auto Acha = [](const TArray<double>& A, double X, int32& I, double& T) { I = 0; while (I < A.Num() - 2 && X > A[I + 1]) I++; T = FMath::Clamp((X - A[I]) / (A[I + 1] - A[I]), 0., 1.); };
	int32 I, J; double A, B; Acha(Hs, H, I, A); Acha(Ms, M, J, B); const auto& Q = bPos ? TPos : TSeco;
	return Mul * FMath::Lerp(FMath::Lerp(Q[I][J], Q[I][J + 1], B), FMath::Lerp(Q[I + 1][J], Q[I + 1][J + 1], B), A);
}
double FFicha::Onda(double M) const { const double X = FMath::Clamp(M * 10, 0., Wave.Num() - 1.001); const int32 I = int32(X); return FMath::Lerp(Wave[I], Wave[I + 1], X - I); }

double FFicha::NarizMax() const { return FMath::Min((CLmax - CL0) / CLa * .8, .23); }
double FFicha::VRodar() const { return Vs * FMath::Sqrt(CLmax / (CL0 + CLa * NarizMax())); }

ABosque::ABosque()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	for (int32 I = 0; I < 14; I++) { const bool bBaixo = I == 6 || I == 7 || I == 13; auto* C = CreateDefaultSubobject<UInstancedStaticMeshComponent>(*FString::Printf(TEXT("Grupo%d"), I)); C->SetupAttachment(RootComponent); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetMobility(EComponentMobility::Static); C->NumCustomDataFloats = 0; C->WorldPositionOffsetDisableDistance = bBaixo ? 50000 : 120000; if (bBaixo) { C->InstanceEndCullDistance = I == 7 ? 130000 : 220000; C->SetCastShadow(I != 7); } C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; Grupos.Add(C); } // 0 a 2 árvores, 3 e 4 barcos, 5 coqueiro, 6 arbusto, 7 capim, 8 a 12 dossel e palmeiras, 13 samambaiaçu; balança até 1,2 km (além disso o movimento é menor que um ponto da tela); a sombra fica parada, senão todas seriam refeitas a cada quadro
	RootComponent->SetMobility(EComponentMobility::Static);
}

AAviao::AAviao()
{
	PrimaryActorTick.bCanEverTick = true;
	Corpo = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Corpo")); RootComponent = Corpo; Corpo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Cam")); Cam->SetupAttachment(Corpo); Cam->SetUsingAbsoluteLocation(true); Cam->SetUsingAbsoluteRotation(true); Visual = CreateDefaultSubobject<UVisuais>(TEXT("Visual")); Caixa = CreateDefaultSubobject<USom>(TEXT("Som")); Caixa->SetupAttachment(Corpo);
}

UStaticMeshComponent* AAviao::Peca(const FString& Caminho)
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Caminho); if (!M) { UE_LOG(LogTemp, Error, TEXT("HZ sem malha %s"), *Caminho); return nullptr; }
	auto* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Corpo); C->RegisterComponent(); Soltas.Add(C); return C;
}

bool AAviao::Montar(const FString& Id)
{
	FFicha Nova; const TSharedPtr<FJsonObject> J = Json(Id); if (!J || !Nova.Ler(Id)) { UE_LOG(LogTemp, Error, TEXT("HZ sem ficha %s"), *Id); return false; }
	const FString P = FString::Printf(TEXT("/Game/Aeronaves/%s/"), *Id); auto Nome = [&](const FString& Parte) { return P + Parte + TEXT(".") + Parte; };
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Nome(TEXT("corpo"))); if (!M) { UE_LOG(LogTemp, Error, TEXT("HZ sem corpo %s"), *Id); return false; }
	for (auto& C : Soltas) if (C) C->DestroyComponent();
	Soltas.Reset(); Chama.Reset(); Luz.Reset(); Giros.Reset(); RaioChama.Reset(); Moveis.Reset(); Navs.Reset(); LuzCasco.Reset(); LuzDist.Reset(); Farol = nullptr; Trilha.Reset(); bPairar = false; MatChama = nullptr; F = Nova; Aeronave = Id; Corpo->SetStaticMesh(M); Corpo->EmptyOverrideMaterials();
	bTemTrem = false; F.TremFixo = true; TMap<FString, TPair<USceneComponent*, FVector>> No; No.Add(FString(), { Corpo, FVector::ZeroVector });
	auto Prende = [&](USceneComponent* C, const FVector& P3, const FString& Pai) { const auto& Q = No[Pai]; if (Q.Key != Corpo) C->AttachToComponent(Q.Key, FAttachmentTransformRules::KeepRelativeTransform); C->SetRelativeLocation(P3 - Q.Value); return P3 - Q.Value; };
	for (auto& X : J->GetArrayField(TEXT("moveis"))) // quem carrega vem sempre antes de quem é carregado
	{
		const TSharedPtr<FJsonObject> O = X->AsObject(); const FString M3 = O->GetStringField(TEXT("m")), Tp = O->GetStringField(TEXT("t")); USceneComponent* C = M3.IsEmpty() ? nullptr : Peca(Nome(M3)); if (!C) { C = NewObject<USceneComponent>(this); C->SetupAttachment(Corpo); C->RegisterComponent(); Soltas.Add(C); }
		const FVector P3 = Eixo3(O->GetArrayField(TEXT("p"))); FMovel E{ C, FName(Tp), FVector::RightVector, Prende(C, P3, O->GetStringField(TEXT("pai"))), 0, 0, 1, 1, false }; No.Add(O->GetStringField(TEXT("n")), { C, P3 }); O->TryGetNumberField(TEXT("s"), E.S);
		if (Tp == TEXT("ctl")) { E.T = FName(O->GetStringField(TEXT("k"))); E.Eixo = Eixo3(O->GetArrayField(TEXT("ax"))).GetSafeNormal(); E.Corda = O->GetNumberField(TEXT("c")); E.Mul = O->GetNumberField(TEXT("mul")); F.TemFlap |= E.T == TEXT("flap") || E.T == TEXT("flaperon"); }
		else if (Tp == TEXT("esp")) E.T = FName(O->GetStringField(TEXT("k")) + TEXT("_"));
		else if (Tp == TEXT("trem")) { bTemTrem = true; E.b = O->GetBoolField(TEXT("fix")); F.TremFixo &= E.b; const FString D = O->GetStringField(TEXT("dobra")); E.Eixo = D == TEXT("i") ? FVector(E.S < 0 ? 1 : -1, 0, 0) : FVector(0, D == TEXT("f") ? -1 : 1, 0); }
		else if (Tp == TEXT("perna")) E.b = O->GetBoolField(TEXT("vira")); else E.R = O->GetNumberField(TEXT("r"));
		Moveis.Add(E);
	}
	F.TemFlap &= !F.Paira;
	for (auto& X : J->GetObjectField(TEXT("giros"))->Values)
	{
		const TSharedPtr<FJsonObject> O = X.Value->AsObject(); UStaticMeshComponent* C = Peca(Nome(FString(X.Key))); if (!C) continue; Prende(C, Eixo3(O->GetArrayField(TEXT("p"))), O->GetStringField(TEXT("pai")));
		const FString Tipo = O->GetStringField(TEXT("tipo")); const double D = O->GetNumberField(TEXT("dir")); Giros.Add({ C, Tipo == TEXT("rotor") ? FVector::UpVector : Tipo == TEXT("cauda") ? FVector::RightVector : FVector::ForwardVector, D * (Tipo == TEXT("rotor") ? 1900 : 2900) });
	}
	const TArray<TSharedPtr<FJsonValue>>* Cor; FLinearColor CorChama(1.f, .5f, .2f); if (J->TryGetArrayField(TEXT("chama"), Cor)) CorChama = FLinearColor((*Cor)[0]->AsNumber(), (*Cor)[1]->AsNumber(), (*Cor)[2]->AsNumber());
	int32 Jt = 0; for (auto& X : J->GetArrayField(TEXT("jatos")))
	{
		const FString Pai = J->GetArrayField(TEXT("jatoPai"))[Jt++]->AsString(); const auto& A = X->AsArray(); UStaticMeshComponent* C = Peca(TEXT("/Game/Objetos/Chama.Chama")); if (!C) break; C->SetForceDisableNanite(true); Prende(C, Eixo3(A), Pai); C->SetCastShadow(false); RaioChama.Add(FVector2D(A[3]->AsNumber(), A[A.Num() > 4 ? 4 : 3]->AsNumber()) / .43); // largura e altura: há bocais retangulares
		 Chama.Add(C);
		if (!MatChama) { MatChama = UMaterialInstanceDynamic::Create(C->GetMaterial(0), this); MatChama->SetVectorParameterValue(TEXT("Cor"), CorChama); } C->SetMaterial(0, MatChama);
		auto* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(Corpo); L->SetRelativeLocation(Eixo3(A) - FVector(90, 0, 0)); L->SetLightColor(CorChama.Desaturate(.2f)); L->SetAttenuationRadius(900); L->SetCastShadows(false); L->SetIntensity(0); L->RegisterComponent(); Luz.Add(L); Soltas.Add(L);
	}
	TArray<TSharedPtr<FJsonValue>> Ls = J->GetArrayField(TEXT("luzes"));
	if (!Ls.ContainsByPredicate([](const TSharedPtr<FJsonValue>& X) { return X->AsObject()->GetStringField(TEXT("k")) == TEXT("land"); })) // modelo sem farol: um no nariz
	{
		const auto &Bi = J->GetArrayField(TEXT("bmin")), &Ba = J->GetArrayField(TEXT("bmax")); auto O = MakeShared<FJsonObject>(); O->SetStringField(TEXT("k"), TEXT("land")); O->SetArrayField(TEXT("p"), { MakeShared<FJsonValueNumber>(0), MakeShared<FJsonValueNumber>(FMath::Lerp(Bi[1]->AsNumber(), Ba[1]->AsNumber(), .3)), MakeShared<FJsonValueNumber>(Bi[2]->AsNumber() + .1) }); Ls.Add(MakeShared<FJsonValueObject>(O));
	}
	for (auto& X : Ls)
	{
		const TSharedPtr<FJsonObject> O = X->AsObject(); const FString K = O->GetStringField(TEXT("k")); const FVector P3 = Eixo3(O->GetArrayField(TEXT("p")));
		if (K == TEXT("land") && !Farol) { auto* L = NewObject<USpotLightComponent>(this); L->SetupAttachment(Corpo); L->SetRelativeLocationAndRotation(P3 + FVector(60, 0, 0), FRotator(-7, 0, 0)); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(400000); L->SetInnerConeAngle(9); L->SetOuterConeAngle(24); L->SetAttenuationRadius(60000); L->SetCastShadows(false); L->RegisterComponent(); Soltas.Add(L); Farol = L; }
		UStaticMeshComponent* C = Peca(TEXT("/Engine/BasicShapes/Sphere.Sphere")); if (!C) break; C->SetRelativeLocation(P3); C->SetRelativeScale3D(FVector(FMath::Clamp(F.Tamanho * .004, .07, .22))); C->SetCastShadow(false); auto* M2 = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Brilho.M_Brilho")), this);
		M2->SetVectorParameterValue(TEXT("Cor"), K == TEXT("green") ? FLinearColor(.05f, 1, .25f) : K == TEXT("red") || K == TEXT("beacon") ? FLinearColor(1, .04f, .02f) : FLinearColor(1, 1, .95f)); M2->SetScalarParameterValue(TEXT("Forca"), K == TEXT("land") ? 420 : K == TEXT("strobe") ? 260 : 70); C->SetMaterial(0, M2); Navs.Add({ C, K == TEXT("land") ? 3 : K == TEXT("strobe") ? 1 : K == TEXT("beacon") ? 2 : 0 });
	}
	if (!Farol) UE_LOG(LogTemp, Error, TEXT("HZ sem farol %s"), *Id);
	{ // refletores: os da deriva, os que mostram as asas e os que lavam a fuselagem por baixo e por cima. Canal 1: só a aeronave os recebe
		const double T1 = F.Tamanho * 100, Lg = F.Largura * 100; struct FRef { FVector De, Para; float Cone; }; for (int32 S : { -1, 1 }) for (const FRef& X : { FRef{ { -.40 * T1, .15 * Lg, .02 * T1 }, { -.42 * T1, 0, .13 * T1 }, 48 }, FRef{ { .16 * T1, .05 * T1, .03 * T1 }, { -.08 * T1, .34 * Lg, 0 }, 42 }, FRef{ { .06 * T1, .24 * Lg, -.13 * T1 }, { -.04 * T1, 0, 0 }, 66 }, FRef{ { .10 * T1, .24 * Lg, .16 * T1 }, { .02 * T1, 0, 0 }, 66 } })
		{
			const FVector De(X.De.X, X.De.Y * S, X.De.Z), Pa(X.Para.X, X.Para.Y * S, X.Para.Z); auto* L = NewObject<USpotLightComponent>(this); L->SetupAttachment(Corpo); L->SetRelativeLocationAndRotation(De, (Pa - De).Rotation()); L->SetIntensityUnits(ELightUnits::Candelas); L->SetInnerConeAngle(X.Cone * .3f); L->SetOuterConeAngle(X.Cone); L->SetAttenuationRadius(T1 + Lg); L->SetLightColor(FLinearColor(1, .95f, .86f)); L->SetCastShadows(false); L->SetVolumetricScatteringIntensity(0); L->SetLightingChannels(false, true, false); L->SetVisibility(false); L->RegisterComponent(); Soltas.Add(L); LuzCasco.Add(L); LuzDist.Add((Pa - De).Size() / 100);
		}
	}
	{ const auto &Bi = J->GetArrayField(TEXT("bmin")), &Ba = J->GetArrayField(TEXT("bmax")); Ponta = -Bi[2]->AsNumber(); TArray<FString> Arq; IFileManager::Get().FindFiles(Arq, *(Pasta() / TEXT("*.json")), true, false); Arq.Sort(); Borda = FVector4(Arq.IndexOfByKey(F.Id + TEXT(".json")), Ba[0]->AsNumber() * 1.1, Bi[1]->AsNumber(), Ba[1]->AsNumber() - Bi[1]->AsNumber()); } // o quadro da aeronave em T_Borda (borda.py)
	Cab = Manche = Manete = nullptr; Ck = FCab(); bDentro = false; const TSharedPtr<FJsonObject> Jc = Json(TEXT("mapa/cabines")); const TSharedPtr<FJsonObject>* Oc;
	if (Jc && Jc->TryGetObjectField(Id, Oc))
	{
		const auto& O = **Oc; Ck.Man = F.Olho + Eixo3(O.GetArrayField(TEXT("man"))); Ck.Pot = F.Olho + Eixo3(O.GetArrayField(TEXT("pot"))); Ck.bVolante = O.GetBoolField(TEXT("volante")); Ck.bPuxa = O.GetBoolField(TEXT("puxa")); Ck.bRelogio = O.GetBoolField(TEXT("relogio")); Ck.bHeli = O.GetBoolField(TEXT("heli")); Ck.bMadeira = O.GetBoolField(TEXT("madeira")); Ck.Casco = O.GetNumberField(TEXT("casco")) * 100; Ck.Frente = O.GetNumberField(TEXT("frente")) * 100; Ck.Casco += FMath::Min(FMath::Abs(F.Olho.Y), 100.); // o corte é medido do olho, que nem sempre está no meio
		// do olho para a frente some o casco todo: cortado no meio ele vira um tubo aberto. Fica a hélice do nariz, e ficam os abertos e os de capô comprido, em que se vê o nariz de verdade
		if (Id != TEXT("bis14") && Id != TEXT("fantasticar") && Id != TEXT("p51") && Id != TEXT("a29")) { Ck.Frente = 1e5; for (const auto& Gi : Giros) if (Gi.Eixo.X > .5 && FMath::Abs(Gi.C->GetRelativeLocation().Y) < 30) Ck.Frente = Gi.C->GetRelativeLocation().X - F.Olho.X - 35; }
		if (!TelaRT) { TelaRT = UKismetRenderingLibrary::CreateRenderTarget2D(this, 1024, 512, RTF_RGBA8_SRGB, FLinearColor::Black, true); HudRT = UKismetRenderingLibrary::CreateRenderTarget2D(this, 512, 512, RTF_RGBA8_SRGB, FLinearColor::Black, true); MatTela = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Tela.M_Tela")), this); MatHud = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Hud.M_Hud")), this); MatTela->SetTextureParameterValue(TEXT("Tela"), TelaRT); MatHud->SetTextureParameterValue(TEXT("Tela"), HudRT); }
		auto Parte = [&](const TCHAR* N, const FVector& Em) { UStaticMeshComponent* C = Peca(Nome(N)); if (!C) return C; C->SetRelativeLocation(Em); C->SetVisibility(false); const TArray<FName> Vs = C->GetMaterialSlotNames(); for (int32 I = 0; I < Vs.Num(); I++) if (Vs[I].ToString().StartsWith(TEXT("tela"))) C->SetMaterial(I, MatTela); else if (Vs[I].ToString().StartsWith(TEXT("hud"))) C->SetMaterial(I, MatHud); return C; };
		Cab = Parte(TEXT("cab"), F.Olho); Manche = Parte(TEXT("cabman"), Ck.Man); Manete = Parte(TEXT("cabpot"), Ck.Pot); Etiquetas();
	}
	else UE_LOG(LogTemp, Error, TEXT("HZ sem cabine %s"), *Id);
	Corpo->SetLightingChannels(true, true, false); for (auto& C : Soltas) if (auto* S = Cast<UStaticMeshComponent>(C)) S->SetLightingChannels(true, true, false);
	Pesar(); Pintar(); Caixa->Usa(TiposSom.FindRef(Id));
	Flaps = FlapT = FMath::Min(Flaps, F.TemFlap ? 1. : 0.); Animar(0);
	Corpo->PrestreamTextures(20, true); for (auto& C : Soltas) if (auto* S = Cast<UStaticMeshComponent>(C)) S->PrestreamTextures(20, true); IStreamingManager::Get().StreamAllResources(.4f); // sem isto a pintura fica borrada no primeiro segundo depois da troca
	Avisar(F.Nome, 4); return true;
}

void AAviao::BeginPlay()
{
	Super::BeginPlay(); Inicio = GetActorLocation(); InicioRot = GetActorRotation();
	bVarrer = FParse::Param(FCommandLine::Get(), TEXT("HzVarrer")); bTeste = bVarrer || FParse::Param(FCommandLine::Get(), TEXT("HzTeste")); FParse::Value(FCommandLine::Get(), TEXT("HzAviao="), Aeronave);
	TArray<FString> Arq; IFileManager::Get().FindFiles(Arq, *(Pasta() / TEXT("*.json")), true, false); for (const FString& X : Arq) { FFicha Fi; if (Fi.Ler(FPaths::GetBaseFilename(X))) Frota.Add({ Fi.Id, Fi.Nome, Fi.Cat }); }
	Frota.Sort([](const FVaga& A, const FVaga& B) { const int32 X = Ordem(A.Cat), Y = Ordem(B.Cat); return X != Y ? X < Y : A.Nome < B.Nome; }); Qual = FMath::Max(0, Frota.IndexOfByPredicate([&](const FVaga& X) { return X.Id == Aeronave; }));
	if (const TSharedPtr<FJsonObject> J = Json(TEXT("mapa/pistas")))
	{
		for (auto& X : J->GetArrayField(TEXT("pistas"))) { const auto O = X->AsObject(); const auto &I = O->GetArrayField(TEXT("ini")), &D = O->GetArrayField(TEXT("dir")); Pistas.Add({ O->GetStringField(TEXT("nome")), FVector(I[0]->AsNumber(), -I[1]->AsNumber(), O->GetNumberField(TEXT("z"))) * 100, FVector(D[0]->AsNumber(), -D[1]->AsNumber(), 0), O->GetNumberField(TEXT("L")), O->GetStringField(TEXT("nome")).StartsWith(TEXT("Gal")) ? TEXT("GIG") : TEXT("SDU") }); }
		const auto& K = J->GetArrayField(TEXT("hangar")); HangarP = FVector(K[0]->AsNumber(), -K[1]->AsNumber(), K[2]->AsNumber()) * 100; HangarRumo = FMath::RadiansToDegrees(FMath::Atan2(-K[4]->AsNumber(), K[3]->AsNumber()));
		for (int32 I = 0; I < 4; I++) // holofotes do teto, acesos só com o jogador lá dentro; dois fazem sombra
		{
			auto* L = NewObject<USpotLightComponent>(this); L->SetupAttachment(Corpo); L->SetUsingAbsoluteLocation(true); L->SetUsingAbsoluteRotation(true); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(I < 2 ? 2600000 : 1300000); L->SetLightColor(I < 2 ? FLinearColor(1, .93f, .82f) : FLinearColor(.80f, .90f, 1)); L->SetInnerConeAngle(25); L->SetOuterConeAngle(68); L->SetAttenuationRadius(12000); L->SetSourceRadius(60); L->SetCastShadows(I < 2); L->SetVisibility(false); L->RegisterComponent();
			const FVector Ld = FRotator(0, HangarRumo, 0).RotateVector(FVector(I < 2 ? 1800 : -2200, I % 2 ? 3000 : -3000, 2700)); L->SetWorldLocationAndRotation(HangarP + Ld, FRotator(-90, 0, 0)); Holofote.Add(L);
		}
	}
	else UE_LOG(LogTemp, Error, TEXT("HZ sem mapa/pistas.json"));
	Mundo = GetWorld()->SpawnActor<AMundo>(); DoMenu = Pistas.Num() + Mundo->DoMenu; for (const FAeroporto& X : Mundo->Aeroportos) Pistas.Add({ X.Cidade + TEXT(" ") + X.Sigla, X.Ini, (X.Fim - X.Ini).GetSafeNormal2D(), FVector::Dist2D(X.Ini, X.Fim) / 100, X.Sigla });
	FString Em; if (FParse::Value(FCommandLine::Get(), TEXT("HzEm="), Em)) { TArray<FString> V; Em.ParseIntoArray(V, TEXT("/")); if (V.Num() == 4) { bParado = true; Inicio = FVector(FCString::Atod(*V[0]), FCString::Atod(*V[1]), FCString::Atod(*V[2])) * 100; InicioRot = FRotator(0, FCString::Atod(*V[3]), 0); } } // -HzEm=x/y/z/rumo: fica parado ali, para fotos do cenário
	double Lado = 0; if (FParse::Value(FCommandLine::Get(), TEXT("HzLado="), Lado)) Olhar = FVector2D(Lado, 4); FParse::Value(FCommandLine::Get(), TEXT("HzAlto="), Olhar.Y);
	MpcVento = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Materiais/MPC_Vento.MPC_Vento")); if (!MpcVento) UE_LOG(LogTemp, Error, TEXT("HZ sem MPC_Vento"));
	if (FParse::Value(FCommandLine::Get(), TEXT("HzVento="), VentoFixo)) VentoForca = VentoFixo;
	if (const auto J = Json(TEXT("mapa/sons"))) for (const auto& X : J->Values) TiposSom.Add(FString(X.Key), X.Value->AsString()); else UE_LOG(LogTemp, Error, TEXT("HZ sem mapa/sons.json"));
	bCopiloto = FParse::Param(FCommandLine::Get(), TEXT("HzCopiloto")); FParse::Value(FCommandLine::Get(), TEXT("HzCam="), ModoCam); bMapa = FParse::Value(FCommandLine::Get(), TEXT("HzMapa="), MapaKm); bFumaca = FParse::Param(FCommandLine::Get(), TEXT("HzFumaca")); bRobo = bCopiloto || FParse::Param(FCommandLine::Get(), TEXT("HzPouso")); const bool bVerHangar = FParse::Param(FCommandLine::Get(), TEXT("HzHangar")); if (bRobo || bVerHangar) bTeste = true;
	bEstreia = FParse::Param(FCommandLine::Get(), TEXT("HzEstreia")) || !bTeste && !bParado && !GConfig->DoesSectionExist(TEXT("Horizonte"), GGameUserSettingsIni); // nada guardado ainda: primeira vez da pessoa
	if (!FParse::Value(FCommandLine::Get(), TEXT("HzIdioma="), Idioma::Qual)) Idioma::Qual = !FPlatformMisc::GetDefaultLocale().StartsWith(TEXT("pt")); Guardar(true); int32 Q0 = 0; if (FParse::Value(FCommandLine::Get(), TEXT("HzQualidade="), Q0)) Qualidade = FMath::Clamp(Q0, 0, 3); Graficos();
	Montar(Aeronave); Caixa->Start(); { FString Sg; if (FParse::Value(FCommandLine::Get(), TEXT("HzPista="), Sg)) { Pista = FMath::Max(0, Pistas.IndexOfByPredicate([&](const FPista& Q) { return Q.Sigla == Sg; })); } int32 Ds = -1; if (FParse::Value(FCommandLine::Get(), TEXT("HzDesafio="), Ds) && Desafios().IsValidIndex(Ds)) return Desafiar(Ds); }
	if ((UE_BUILD_SHIPPING && !bTeste) || FParse::Param(FCommandLine::Get(), TEXT("HzAtualiza"))) Atualiza::Procura();
	if (Pistas.Num() && (bVerHangar || !bTeste && !bParado)) Hangar(); else Comecar(2);
}

void AAviao::Trocar(int32 Passo)
{
	LimparDesafio(); Pil = FPiloto(); if (Frota.IsEmpty()) return; Qual = (Qual + Passo + Frota.Num()) % Frota.Num(); if (!Montar(Frota[Qual].Id)) return;
	Motor = .75; Pos = RolVel = 0; SegurarSubida.Reset();
	if (bHangar) return Hangar();
	if (bSolo) { Motor = Rola = 0; bGuincho = F.Cat == TEXT("planador"); bTrem = true; TremT = 1; SetActorLocationAndRotation(FVector(GetActorLocation().X, GetActorLocation().Y, Chao + AlturaRodas(0)), FRotator(F.Sentado, RumoSolo, 0)); }
	else Vel = Vel.GetSafeNormal() * F.V0;
}

bool AAviao::TremBaixado() const { return !bTemTrem || F.TremFixo || TremT > .9; }
// cm do centro ao chão; com o nariz alto o avião gira em volta das rodas, que ficam atrás do centro
double AAviao::AlturaRodas(double Arfagem) const { return 100 * (F.Apoio - Mola + (F.Paira ? 0 : .08 * F.Comp * FMath::Sin(FMath::DegreesToRadians(FMath::Max(0., Arfagem))))); }

// a luz do céu atravessa o telhado (não há iluminação indireta de verdade): lá dentro ela fica fraca e quem manda são os holofotes
void AAviao::Ceu(float Forca) { for (TObjectIterator<USkyLightComponent> I; I; ++I) if (I->GetWorld() == GetWorld()) I->SetIntensity(Forca); }

void AAviao::Hangar()
{
	if (Pistas.IsEmpty()) return; LimparDesafio(); Pil = FPiloto(); Acelera = 1; bMapa = false; if (F.Tipo == TEXT("plane")) F.Paira = false; Mundo->Foco = HangarP; Espera = 0; if (!bHangar) Olhar = FVector2D(-48, 0);
	bHangar = true; bSolo = false; Bateu = Motor = Pos = Rola = Cabo = Asa = Leme = RolVel = 0; Vel = FVector::ZeroVector; SetActorLocationAndRotation(HangarP + FVector(0, 0, AlturaRodas(0)), FRotator(F.Sentado, HangarRumo, 0));
	Corpo->SetVisibility(true); for (auto& C : Soltas) C->SetHiddenInGame(false); bTrem = true; TremT = 1; Flaps = FlapT = 0; for (auto& L : Holofote) L->SetVisibility(true); Ceu(.55f); Aviso = 0; Gira = 0;
	if (auto* C = Cast<APlayerController>(GetController())) if (C->PlayerCameraManager) C->PlayerCameraManager->SetGameCameraCutThisFrame();
}

void AAviao::Cobre(float Seg) { if (auto* C = Cast<APlayerController>(GetController()); C && C->PlayerCameraManager) C->PlayerCameraManager->StartCameraFade(1, 0, Seg, FLinearColor::Black); }

void AAviao::Comecar(int32 Como)
{
	if (Pistas.IsEmpty()) Como = 2; Comeco = Como; Pil = FPiloto(); bLigado = true; bAero = bPairar = bReverso = bFixo = false; Acelera = 1; Trilha.Reset(); if (F.Tipo == TEXT("plane")) F.Paira = false; bEstac = Como == 0; Termicas.Reset(); Falados.Reset(); bHangar = bSolo = bPousou = bGuincho = bFreio = false; for (auto& L : Holofote) L->SetVisibility(false); Ceu(1.6f);
	Cobre(1.2f); // esconde o terreno chegando depois do salto
	Pele = 288; Nevoa = Treme = 0; OndaT = 9; bVooNovo = true; Bateu = 0; Pos = Cabo = Asa = Leme = RolVel = Sobra = Rola = SegurarRol = 0; Altura = 1e9; Gira = 1; SegurarSubida.Reset(); Olhar = FVector2D::ZeroVector; FVector P = Inicio; FRotator R = InicioRot; double V = F.V0; Motor = F.Paira ? .5 : .75;
	if (Como == 2 && !bParado && Mundo->Belezas.IsValidIndex(Beleza)) { const FBeleza& Q = Mundo->Belezas[Beleza]; P = Q.Ini; R = (Q.Alvo - Q.Ini).Rotation(); }
	else if (Como == 2 && !bTeste && !bParado && Pista > 1 && Pistas.IsValidIndex(Pista)) { const FPista& Q = Pistas[Pista]; P = Q.Ini - Q.Dir * 400000 + FVector(0, 0, 80000); R = Q.Dir.Rotation(); }
	bTrem = Como < 2 || F.TremFixo || F.V0 < 75; TremT = bTrem; Flaps = FlapT = Como == 1 && F.TemFlap && F.Cat != TEXT("planador") ? .75 : 0; /* sem motor, o arrasto do flap não deixa chegar à pista */ Mola = MolaV = SplT = 0;
	if (Como < 2)
	{
		const FPista& Q = Pistas[bRobo ? 0 : Pista % Pistas.Num()]; R = Q.Dir.Rotation(); RumoSolo = R.Yaw;
		if (Como == 0) { Chao = Q.Ini.Z; R.Pitch = F.Sentado; P = Q.Ini + Q.Dir * (1500 + 60 * F.Tamanho) + FVector(0, 0, AlturaRodas(0)); V = Motor = 0; bSolo = true; bGuincho = F.Cat == TEXT("planador"); }
		else { V = F.Paira ? 18 : VsAgora() * 1.35; const double D = F.Paira ? 900 : FMath::Max(500., V * 45); R.Pitch = F.Paira ? 0 : -3; P = Q.Ini + (Q.Dir * (300 - D) + FVector(0, 0, D * .0524)) * 100 + FVector(0, 0, AlturaRodas(0)); Motor = F.Paira ? .5 : .35; }
	}
	Mundo->Foco = P; DetEm = -1; Espera = Mundo->NoRio(P) ? 0 : 15; Chao = Como < 2 ? Pistas[bRobo ? 0 : Pista % Pistas.Num()].Ini.Z : 0;
	SetActorLocationAndRotation(P, R); Vento = VentoEm(P); Vel = R.Vector() * V; if (Como < 2 && !F.Paira) Vel -= Vento; if (Como == 1 && !F.Paira) { R = Vel.Rotation(); SetActorRotation(R); } // já de nariz no vento, com o caminho na linha da pista
	CamQ = R.Quaternion(); Corpo->SetVisibility(true); for (auto& C : Soltas) C->SetHiddenInGame(false);
	if (auto* C = Cast<APlayerController>(GetController())) if (C->PlayerCameraManager) C->PlayerCameraManager->SetGameCameraCutThisFrame();
	if (Como == 0) Avisar(F.Paira ? FString(TEXT("Segure R para subir; solte e ele fica parado no ar")) : FString::Printf(TEXT("%s; puxe com S aos %.0f kt"), bGuincho ? TEXT("R liga o guincho") : TEXT("R acelera"), F.VRodar() / Nos), 9);
	if (Como == 1) Avisar(F.Paira ? FString(TEXT("Chegue devagar e segure F para descer")) : FString(TEXT("Siga a guia, puxe de leve com S perto do chão e freie com Espaço")), 9);
}

double AAviao::Termica(const FVector& P) const { double S = 0; for (const FVector& C : Termicas) S += 4.8 * FMath::Exp(-FVector::DistSquared2D(C, P) / FMath::Square(22000.)); return S; }

// Vento na altitude e no lugar: mais forte no alto, com redemoinhos que andam junto com o ar
FVector AAviao::VentoEm(const FVector& P) const
{
	const double Alt = FMath::Max(P.Z / 100, 2.), V = FMath::Min(VentoForca * FMath::Clamp(FMath::Pow(Alt / 10, .12), .8, 2.), !F.Paira && F.Vs < 15 ? F.Vs * .3 : 99.); /* o 14-Bis só voa com ar parado */ const FVector L = P / 100 - FVector(Desloc, 0);
	auto Rol = [&](double Fase) { return FMath::PerlinNoise3D(L / 420 + Fase) + .5 * FMath::PerlinNoise3D(L / 140 + Fase); };
	return FVector(VentoDir * V, 0) + FVector(Rol(3.7), Rol(41.3), .8 * Rol(87.1)) * V * FMath::Lerp(.2, .05, FMath::Min(1., Alt / 3000)) + FVector(0, 0, Termica(P));
}

void AAviao::Ventar(float Dt)
{
	static const double Niveis[] = { 2, 8, 15, 24 }; const double Tm = GetWorld()->TimeSeconds, An = .32 + .22 * FMath::Sin(Tm * .021); // alísio de leste, girando devagar
	const double Alvo = VentoFixo >= 0 ? VentoFixo : Niveis[NivelVento] * (1 + .15 * FMath::Sin(Tm * .11) + .1 * FMath::Sin(Tm * .047 + 1)); VentoForca = FMath::FInterpTo(VentoForca, Alvo, Dt, .7);
	VentoDir = FVector2D(-FMath::Cos(An), -FMath::Sin(An)); Desloc += VentoDir * VentoForca * Dt; Andou += VentoForca * Dt;
	if (!MpcVento) return; UMaterialParameterCollectionInstance* I = GetWorld()->GetParameterCollectionInstance(MpcVento); if (!I) return;
	I->SetVectorParameterValue(TEXT("Vento"), FLinearColor(VentoDir.X, VentoDir.Y, VentoForca, 0)); I->SetVectorParameterValue(TEXT("Desloc"), FLinearColor(Desloc.X, Desloc.Y, 0, Andou));
}

double AAviao::Inclinacao() const { return FMath::Atan2(-GetActorRightVector().Z, GetActorUpVector().Z); }

// Helicópteros e naves que pairam: o manche pede inclinação e o acelerador pede subida ou descida
void AAviao::PassoPaira(double H, double Puxar, double Rolar, double Pe)
{
	const FRotator R = GetActorRotation(); const bool bHeli = F.Tipo == TEXT("heli"); const double Lim = 32; const FVector P = GetActorLocation(); Mach = Vel.Size() / Som(P.Z / 100);
	const double Vf = FVector::DotProduct(Vel, FRotator(0, R.Yaw, 0).Vector()), Curva = FMath::RadiansToDegrees(G * FMath::Tan(FMath::DegreesToRadians(R.Roll)) / FMath::Max(FMath::Abs(Vf), 15.)) * FMath::Clamp(FMath::Abs(Vf) / 15, 0., 1.);
	const FRotator N(FMath::FInterpTo(R.Pitch, (bHeli && bPairar ? FMath::Clamp(Vf * .05, -.6, .6) : Puxar) * Lim, H, 1.8), R.Yaw + (Curva + Pe * 45) * H, FMath::FInterpTo(R.Roll, Rolar * (bHeli ? 45 : 60), H, 2.2));
	const FVector Fr = FRotator(0, N.Yaw, 0).Vector(), Di = FVector(-Fr.Y, Fr.X, 0); const double Vsob = FMath::Max((Mot() - .5) * 2 * (bHeli ? 11 : 45), -1.4 - FMath::Max(0., Altura) * .22) /* perto do chão a descida amansa sozinha */, Neutro = F.Tipo == TEXT("hover") && !bPairar ? .35 : 0, Alvo = (F.Tipo == TEXT("plane") ? 60 : F.Vmax) * FMath::Clamp(Neutro - Puxar * (1 - Neutro), -.2, 1.);
	FVector Quer = Fr * Alvo; Quer.Z = Vsob; FVector Dif = Quer - Vel; Dif -= Di * FVector::DotProduct(Dif, Di) * .4; FVector Ac = Dif.GetClampedToMaxSize(bHeli ? 25 : 90) * .28;
	if (bHeli && bPairar) Puxar = 0; if (bHeli && bPairar && FMath::Abs(Vf) < 1) bPairar = false;
	if (bHeli) // inclinado à frente o rotor puxa e o ar segura: ganha velocidade enquanto inclina, e nivelado quase não perde
	{
		const double Tg = G * FMath::Tan(FMath::DegreesToRadians(-N.Pitch)), Vd = FVector::DotProduct(Vel, Di), Arr = G * FMath::Tan(FMath::DegreesToRadians(Lim)) / FMath::Square(F.Vmax); double Af = Tg - (FMath::Abs(Puxar) > .03 || FMath::Abs(N.Pitch) > 3 ? Arr : Arr * .12) * Vf * FMath::Abs(Vf);
		if (Vf < 0) Af += FMath::Max(0., -12 - Vf) * 1.5; if (FMath::Abs(Puxar) < .03 && FMath::Abs(Vf) < 6) Af -= Vf * .8; /* quase parado: segura no lugar */ Ac = Fr * Af + Di * (-Vd * .5) + FVector(0, 0, FMath::Clamp((Vsob - Vel.Z) * 1.2, -7., 7.));
	}
	Vel += Ac * H; const FVector W = VentoEm(P); Vel += W - Vento; Vento = W; Nz = FMath::Sqrt(FMath::Square(1 + Ac.Z / G) + FMath::Square(Vf * FMath::DegreesToRadians(Curva) / G)); Pos = 0;
	SetActorLocationAndRotation(P + Vel * H * 100, N);
}

// Rodas no chão: anda no rumo da pista, o leme vira, o nariz sobe com velocidade e a sustentação decide a hora de sair
void AAviao::PassoSolo(double H, double Puxar, double Rolar, double Pe)
{
	const FVector P = GetActorLocation(); FRotator R = GetActorRotation(); Vento = VentoEm(P); const FVector D = FRotator(0, RumoSolo, 0).Vector(); const double Alt = P.Z / 100; Nz = 1;
	if (F.Paira)
	{
		Rola = FMath::Max(0., Rola - 4 * H); Mach = 0;
		if (Mot() > .53) { bSolo = false; Vel = D * Rola + FVector(0, 0, .3); return; }
	}
	else
	{
		const double Ar = FMath::Max(0., Rola - FVector::DotProduct(Vento, D)), QS = .5 * Ro(Alt) * Ar * Ar * F.S; Mach = Ar / Som(Alt);
		const double Quer = Ar > F.Vs * .7 && !bPousou ? FMath::Clamp(Puxar * 1.3, 0., 1.) * FMath::RadiansToDegrees(F.NarizMax()) : Ar < F.Vs * .5 ? F.Sentado : 0; R.Pitch = FMath::FInterpConstantTo(R.Pitch, Quer, H, 5);
		const double CL = F.CL0 + F.DCL * .75 * FlapT + F.CLa * FMath::DegreesToRadians(R.Pitch), Sus = QS * CL * (bPousou ? .25 : 1) / F.Massa; // depois do toque os freios de asa matam a sustentação
		Pos += ((F.Pos && Mot() > .88 ? (Mot() - .88) / .12 : 0) - Pos) * FMath::Min(1., H * 3); const double Seco = F.Empuxo(Alt, Mach, false); double Em = (Seco * FMath::Min(1., Mot() / (F.Pos ? .88 : 1.)) + (F.Empuxo(Alt, Mach, true) - Seco) * Pos) / F.Massa;
		if (bGuincho) Em = Mot() > .5 ? .5 * G : 0;
		const double Atrito = (bFreio ? .42 : .02) * FMath::Max(0., G - Sus), Arr = QS * (F.CD0 * F.Onda(Mach) + F.K * CL * CL + .055 * FlapT + (bPousou || bAero ? .05 : 0)) / F.Massa + (bReverso ? 2.2 : 0);
		Rola = Rola < .3 && Em < Atrito ? 0 : FMath::Max(0., Rola + (Em - Arr - Atrito) * H);
		if (Mot() > .6 || Rola < 3) { if (bPousou && Rola < 3) Avisar(TEXT("Pouso completo. Tab volta ao hangar"), 6); bPousou = false; }
		if (Sus + Em * FMath::Sin(FMath::DegreesToRadians(R.Pitch)) > G) { bSolo = false; SetActorRotation(R); Vel = D * Rola - Vento + FVector(0, 0, .6); SegurarSubida = .06; return; }
	}
	const double Vira = FMath::Clamp(Pe + Rolar, -1., 1.) * FMath::Min(Rola / (F.Comp * .4) * .7, .25 * G / FMath::Max(Rola, 1.)); RumoSolo += FMath::RadiansToDegrees(Vira * H);
	R.Yaw += FMath::FindDeltaAngleDegrees(R.Yaw, RumoSolo) * FMath::Min(1., H * 2.5); R.Roll = FMath::FInterpConstantTo(R.Roll, 0., H, 10); if (F.Paira) R.Pitch = FMath::FInterpConstantTo(R.Pitch, 0., H, 15);
	Vel = F.Paira ? D * Rola : D * Rola - Vento; const FVector N = P + D * Rola * H * 100; SetActorLocationAndRotation(FVector(N.X, N.Y, Chao + AlturaRodas(R.Pitch)), R);
}

void AAviao::Bater() { Bateu = 2.5; Pil = FPiloto(); Caixa->Toca(TEXT("batida")); Vibra(1, .9f); bSolo = false; Corpo->SetVisibility(false); for (auto& C : Soltas) C->SetHiddenInGame(true); }

void AAviao::Erguer()
{
	const FVector P = GetActorLocation(); const int32 De = Mundo->Detalhe(P); if (De == DetEm || bHangar) return; DetEm = De; const TOptional<double> S = Solo(P); if (!S) return; const double Ro1 = AlturaRodas(GetActorRotation().Pitch);
	if (P.Z - Ro1 < *S * 100 - 50) { if (bSolo) Chao = *S * 100; SetActorLocation(FVector(P.X, P.Y, *S * 100 + Ro1 + (bSolo ? 0 : 15000))); }
}

// -HzMorro=s com -HzEm=...: depois de s segundos lança o avião para todos os lados, devagar e depressa; em nenhum passo ele pode estar debaixo da terra
void AAviao::EnsaioMorro()
{
	int32 Bat = 0, Livre = 0, Ruim = 0; const FVector P0 = GetActorLocation(); bTrem = false; TremT = 0;
	for (int32 Az = 0; Az < 360; Az += 10) for (const double V : { 60., 280., 700. }) for (const double Sobe : { -4., 0., 5. })
	{
		const FRotator R(Sobe, Az, 0); Bateu = Sobra = 0; bSolo = false; SegurarSubida.Reset(); SetActorLocationAndRotation(P0, R); double Pior = 0;
		for (int32 N = 0; N < 1200 && Bateu <= 0; N++) { Vel = R.Vector() * V; Simular(1 / 60.); const FVector P = GetActorLocation(); if (Bateu <= 0) if (const auto S = Solo(P)) Pior = FMath::Max(Pior, *S - P.Z / 100); }
		if (Pior > 1) { Ruim++; UE_LOG(LogTemp, Display, TEXT("HZ morro FALHOU: rumo %d, %.0f m/s, %.0f graus, %.1f m debaixo da terra"), Az, V, Sobe, Pior); } else if (Bateu > 0) Bat++; else Livre++;
	}
	UE_LOG(LogTemp, Display, TEXT("HZ morro: %d falhas, %d batidas, %d passaram livres"), Ruim, Bat, Livre); FPlatformMisc::RequestExit(false);
}

// Física, chão e batida. As rodas só tocam se a descida, a inclinação, o trem e o terreno deixarem.
void AAviao::Simular(double Dt)
{
	Mover(Dt); bMoveu = true;
	Sobra = FMath::Min(Sobra + Dt, .1); constexpr double H = 1. / 120; const FVector A = GetActorLocation(); for (; Sobra >= H; Sobra -= H) Passo(H, Cabo, Asa, Leme);
	const FVector D = GetActorLocation(); const FRotator R = GetActorRotation(); FHitResult C; UWorld* W = GetWorld();
	if (W->LineTraceSingleByChannel(C, A, D + GetActorForwardVector() * 1000, ECC_Visibility) && C.ImpactNormal.Z < .8) { UE_LOG(LogTemp, Display, TEXT("HZ batida %s em %s, normal %.2f, ponto %s"), *F.Id, C.GetActor() ? *C.GetActor()->GetActorNameOrLabel() : TEXT("?"), C.ImpactNormal.Z, *(C.ImpactPoint / 100).ToString()); if (bSolo && Rola < 6) { Rola = 0; SetActorLocation(A); } else return Bater(); } // chão plano fica por conta das rodas
	if (!bSolo) for (const FVector& L : { FVector(F.Comp * 50, 0, 0), FVector(0, F.Env * 50, 0), FVector(0, -F.Env * 50, 0) }) // nariz e pontas das asas; raspar menos de 1,5 m no plano é pouso
	{
		const FVector Pt = D + R.RotateVector(L); const TOptional<double> Hc = Mundo->NoRio(Pt) ? TOptional<double>() : Mundo->Chao(Pt);
		if (Hc && FMath::Max(*Hc, 0.) * 100 - Pt.Z > 150 || W->LineTraceSingleByChannel(C, D, Pt, ECC_Visibility) && (C.ImpactNormal.Z < .8 || FVector::DotProduct(C.ImpactPoint - Pt, C.ImpactNormal) > 150)) return Bater();
	}
	const double Rodas = AlturaRodas(R.Pitch); double Novo = 0, Nivel = 1;
	if (Mundo->NoRio(D)) { const bool bTem = W->LineTraceSingleByChannel(C, FVector(D.X, D.Y, FMath::Max(A.Z, D.Z) + 50 + .75 * FVector::Dist2D(A, D)), FVector(D.X, D.Y, D.Z - 40000), ECC_Visibility); bAgua = !bTem || C.ImpactPoint.Z < 0; if (!bAgua) { Novo = C.ImpactPoint.Z; Nivel = C.ImpactNormal.Z; } }
	else { FVector Nm = FVector::UpVector; const TOptional<double> Hc = Mundo->Chao(D, &Nm); bAgua = Hc.IsSet() && *Hc < 0; Novo = bAgua ? 0 : Hc.IsSet() ? *Hc * 100 : FMath::Min(Chao, D.Z - Rodas); if (!bAgua) Nivel = Nm.Z; } // ainda carregando: vale o último chão conhecido
	Altura = (D.Z - Rodas - Novo) / 100;
	if (bSolo)
	{
		if (Altura > .6) { bSolo = false; SegurarSubida.Reset(); } else if (Altura < -1 || bAgua || Nivel < .85) return Bater(); // fim do chão: cai; degrau, água ou barranco: bate
		Chao = Novo; return;
	}
	Chao = Novo; const FVector V = VSolo(); if (Altura > 0 || V.Z > 0 && Nivel > .9 && Altura > -1) return;
	const double Rl = FMath::Abs(FMath::RadiansToDegrees(Inclinacao()));
	if (bAgua || !TremBaixado() || V.Z < -6 || Rl > 15 || R.Pitch < -8 || R.Pitch > 25 || Nivel < .96 || F.Paira && V.Size2D() > 12) { UE_LOG(LogTemp, Display, TEXT("HZ batida %s: descida %.1f m/s, inclinacao %.0f, nariz %.0f, trem %d, agua %d, nivel %.2f"), *F.Id, -V.Z, Rl, R.Pitch, TremBaixado(), bAgua, Nivel); return Bater(); }
	bSolo = bPousou = true; bGuincho = false; MolaV = FMath::Min(-V.Z, 4.) * .8; Rola = V.Size2D(); RumoSolo = Rola > 1 ? V.Rotation().Yaw : R.Yaw; SetActorLocation(FVector(D.X, D.Y, Chao + Rodas)); if (F.Paira) bPousou = false; Caixa->Toca(TEXT("toque")); Vibra(.6f, .2f);
	Avisar(FString::Printf(TEXT("%s: %.0f pés por minuto"), V.Z > -1.2 ? TEXT("Pouso suave") : V.Z > -3 ? TEXT("Bom pouso") : TEXT("Pouso duro"), -V.Z * 196.85), 4);
}

FString AAviao::Guia() const
{
	if (bSolo || bHangar || !TremBaixado()) return FString();
	for (const FPista& Q : Pistas) for (int32 S = 1; S > -2; S -= 2)
	{
		const FVector Di = Q.Dir * S, Toque = Q.Ini + Q.Dir * 100 * (S > 0 ? 300 : Q.L - 300), Rel = (Toque - GetActorLocation()) / 100; const double Ao = FVector::DotProduct(Rel, Di), La = FVector::DotProduct(Rel, FVector(-Di.Y, Di.X, 0)); // La > 0: a pista está à direita
		if (Ao < 60 || Ao > 15000 || FMath::Abs(La) > Ao * .6 || FVector::DotProduct(GetActorForwardVector(), Di) < .7) continue;
		const double An = FMath::RadiansToDegrees(FMath::Atan2(-Rel.Z - F.Apoio, Ao)), Az = FMath::RadiansToDegrees(FMath::Atan2(La, Ao)); const int32 Num = FMath::RoundToInt(FMath::Fmod(Di.Rotation().Yaw + 90 + 22 + 360, 360.) / 10); // 22: declinação magnética do Rio
		return FString::Printf(TEXT("%s %02d   %s km   %s%s"), *Q.Nome, Num, *FString::Printf(TEXT("%.1f"), Ao / 1000).Replace(TEXT("."), TEXT(",")), An > 3.8 ? TEXT("alto, desça") : An < 2.2 ? TEXT("baixo, suba") : TEXT("na rampa"), Az > 1.5 ? TEXT("   pista à direita") : Az < -1.5 ? TEXT("   pista à esquerda") : TEXT(""));
	}
	return FString();
}

void AAviao::Passo(double H, double Puxar, double Rolar, double Pe)
{
	if (bSolo) return PassoSolo(H, Puxar, Rolar, Pe);
	if (F.Paira) return PassoPaira(H, Puxar, Rolar, Pe);
	FQuat Q = GetActorQuat(); FVector P = GetActorLocation(); const FVector W = VentoEm(P); Vel += Vento - W; Vento = W; // o ar mudou, a inércia não: é isso que sacode
	const double Alt = P.Z / 100, V = FMath::Max(Vel.Size(), 1.), R = Ro(Alt), QS = .5 * R * V * V * F.S, AlfaMax = (F.CLmax - F.CL0) / F.CLa, Cl0 = F.CL0 + F.DCL * .75 * FlapT;
	const FVector Dir = Vel / V, B = Q.UnrotateVector(Dir); const double Alfa = FMath::Atan2(-B.Z, B.X), Beta = FMath::Asin(FMath::Clamp(B.Y, -1., 1.));
	const double Rol = Inclinacao(), Gama = FMath::Asin(FMath::Clamp(Dir.Z, -1., 1.)); Mach = V / Som(Alt);

	// manche solto: segura a trajetória e a inclinação, como um avião com comandos elétricos
	double NzC;
	if (FMath::Abs(Puxar) > .03) { SegurarSubida.Reset(); NzC = FMath::Cos(Gama) * FMath::Max(0., FMath::Cos(Rol)) + (Puxar > 0 ? Puxar * (F.NzMax - 1) : Puxar * (1 - F.NzMin) * .8); }
	else
	{
		if (!SegurarSubida.IsSet()) SegurarSubida = Gama;
		const double Cr = FMath::Cos(Rol); NzC = FMath::Cos(Gama) * (Cr > .3 ? 1 / Cr : Cr) + FMath::Clamp((SegurarSubida.GetValue() - Gama) * V * .55 / G, -.8, 1.) * FMath::Sign(Cr);
	}
	double RolC;
	if (FMath::Abs(Rolar) > .03) { RolC = Rolar * F.RolMax * FMath::Clamp(V / (F.Vs * 2), .3, 1.); SegurarRol = Rol; }
	else { if (FMath::Abs(SegurarRol) < .1) SegurarRol = 0; RolC = FMath::Clamp(FMath::FindDeltaAngleRadians(Rol, SegurarRol) * 1.8, -1., 1.); }
	RolVel += (RolC - RolVel) * FMath::Min(1., H * 5);
	const double AlfaC = FMath::Clamp((FMath::Clamp(NzC, F.NzMin, F.NzMax) * F.Massa * G / FMath::Max(QS, 1.) - Cl0) / F.CLa, -AlfaMax * .6, AlfaMax * .97);

	Pos += ((F.Pos && Mot() > .88 ? (Mot() - .88) / .12 : 0) - Pos) * FMath::Min(1., H * 3);
	const double Seco = F.Empuxo(Alt, Mach, false); double Empuxo = Seco * FMath::Min(1., Mot() / (F.Pos ? .88 : 1.)) + (F.Empuxo(Alt, Mach, true) - Seco) * Pos;
	if (bGuincho) { Empuxo = Mot() > .5 && V < F.Vs * 1.8 ? .5 * F.Massa * G : 0; if (Altura > 350 || Altura > 5 && Mot() < .5) { bGuincho = false; Avisar(TEXT("Cabo solto, bom voo")); } }
	const double Extra = (F.TremFixo ? 0 : .015 * TremT) + (bAero ? .10 : .06) * SplT + .055 * FlapT; // trem, freio aerodinâmico e flaps
	const double Est = AlfaMax * 1.15, CL = Cl0 + F.CLa * FMath::Clamp(Alfa, -Est, Est);
	const FVector Dir2 = Q.GetRightVector(), Sus = FVector::VectorPlaneProject(Q.GetUpVector(), Dir).GetSafeNormal();
	Nz = QS * CL / (F.Massa * G);
	const FVector Ac = (Q.GetForwardVector() * Empuxo + Sus * QS * CL - Dir * QS * (F.CD0 * F.Onda(Mach) + F.K * CL * CL + Extra) - Dir2 * QS * 1.1 * Beta) / F.Massa - FVector(0, 0, G);
	Vel += Ac * H; const FVector Nova = Vel.GetSafeNormal();

	Q = FQuat::FindBetweenNormals(Dir, Nova) * Q; // o nariz acompanha a trajetória; o resto são correções no eixo do avião
	Q = Q * FRotator(FMath::RadiansToDegrees((AlfaC - Alfa) * FMath::Min(1., H * 3.2)), FMath::RadiansToDegrees((Beta + Pe * .1) * FMath::Min(1., H * 2.5)), FMath::RadiansToDegrees(RolVel * H)).Quaternion();
	Q.Normalize(); SetActorLocationAndRotation(P + (Vel + W) * H * 100, Q);
}

double AAviao::Dens(double H) { return Ro(H); }
void AAviao::Pesar() { F.Massa = FMath::Max(100., F.Vazio + F.CombMax * Combs[Combustivel] + F.CargaMax * Cargas[Carga]); const double K = FMath::Sqrt(F.Massa / F.MassaRef); F.Vs = F.Vs0 * K; F.Vsf = F.Vsf0 * K; F.Mul = Pots[Potencia]; }
void AAviao::Vibra(float Forca, float Seg) { if (auto* C = Cast<APlayerController>(GetController()); C && bVibra && bControle) C->PlayDynamicForceFeedback(Forca, Seg, true, true, true, true); }
void AAviao::Escolhe(int32 Clima, int32 Hora) { Visual->Escolher(Visual->Qual, Clima, Hora); }

void AAviao::Pintar()
{
	static const float Fosco[] = { -1, .12f, .38f, .80f, .28f, .04f }, Metal[] = { -1, 0, 0, 0, .9f, 1 }; TArray<UStaticMeshComponent*> L = { Corpo }; for (auto& C : Soltas) if (auto* S = Cast<UStaticMeshComponent>(C)) L.Add(S);
	for (auto* C : L) for (int32 I = 0; I < C->GetNumMaterials(); I++) if (auto* M = C->GetMaterial(I)) { auto* D = Cast<UMaterialInstanceDynamic>(M); if ((D ? D->Parent->GetName() : M->GetName()) != TEXT("MI_") + F.Id) continue; if (!D) { if (!Tinta && !Acab) continue; D = C->CreateDynamicMaterialInstance(I, M); } D->SetVectorParameterValue(TEXT("Tinta"), Tintas[Tinta].Value); D->SetScalarParameterValue(TEXT("Pinta"), Tintas[Tinta].Value.A); D->SetScalarParameterValue(TEXT("Fosco"), Fosco[Acab]); D->SetScalarParameterValue(TEXT("Metal"), Metal[Acab]); }
}

void AAviao::Pairar(bool bLiga)
{
	if (F.Tipo == TEXT("heli")) { bPairar = true; Pil = FPiloto(); return Avisar(TEXT("Freando até ficar parado no ar"), 2.5); }
	if (!F.PodePairar) return Avisar(TEXT("Esta aeronave não paira"), 2);
	if (F.Tipo == TEXT("plane")) { if (bLiga == F.Paira) return; F.Paira = bLiga; if (!bSolo) Vel += bLiga ? Vento : -Vento; if (!bLiga && !bSolo && Vel.Size() < F.Vs * 1.2) Vel = GetActorForwardVector() * F.Vs * 1.25; Motor = bLiga ? (bSolo ? 0 : .5) : .85; SegurarSubida.Reset(); } bPairar = bLiga;
	Avisar(bLiga ? TEXT("Pairando: R sobe, F desce") : TEXT("Voo à frente"), 2.5);
}

void AAviao::Mapa(bool bAbre)
{
	bMapa = bAbre; MapaD = FVector2D::ZeroVector; auto* C = Cast<APlayerController>(GetController()); if (!C) return; C->SetShowMouseCursor(bAbre); if (bAbre) C->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock)); else C->SetInputMode(FInputModeGameOnly());
}

const TArray<AAviao::FCmd>& AAviao::Cmds()
{
	using K = EKeys; const FKey Nada; static const TArray<FCmd> L = {
		{ K::V, TEXT("V"), K::Gamepad_DPad_Right, false, TEXT("Direcional →"), TEXT("Copiloto voa e pousa"), [](AAviao& A) { A.Copiloto(A.Pil.Modo != 2); } },
		{ K::Z, TEXT("Z"), K::Gamepad_DPad_Left, false, TEXT("Direcional ←"), TEXT("Piloto automático"), [](AAviao& A) { A.Automatico(A.Pil.Modo == 0); } },
		{ K::G, TEXT("G"), K::Gamepad_FaceButton_Right, false, TEXT("B"), TEXT("Trem de pouso"), [](AAviao& A) { if (A.F.TremFixo) A.Avisar(TEXT("O trem desta aeronave é fixo"), 2); else if (A.bSolo) A.Avisar(TEXT("Trem travado: a aeronave está no chão"), 2); else { A.bTrem = !A.bTrem; A.Caixa->Toca(TEXT("trem")); A.Avisar(A.bTrem ? TEXT("Baixando o trem") : TEXT("Recolhendo o trem"), 2); } } },
		{ K::K, TEXT("K"), K::Gamepad_DPad_Down, false, TEXT("Direcional ↓"), TEXT("Baixar os flaps"), [](AAviao& A) { A.Flap(1); } },
		{ K::L, TEXT("L"), K::Gamepad_DPad_Up, false, TEXT("Direcional ↑"), TEXT("Recolher os flaps"), [](AAviao& A) { A.Flap(-1); } },
		{ K::N, TEXT("N"), K::Gamepad_FaceButton_Left, false, TEXT("X"), TEXT("Freio aerodinâmico"), [](AAviao& A) { A.bAero = !A.bAero; A.Avisar(A.bAero ? TEXT("Freio aerodinâmico aberto") : TEXT("Freio aerodinâmico fechado"), 2); } },
		{ K::B, TEXT("B"), K::Gamepad_LeftThumbstick, true, TEXT("View + L3"), TEXT("Freio de estacionamento"), [](AAviao& A) { A.bEstac = !A.bEstac; A.Avisar(A.bEstac ? TEXT("Freio de estacionamento puxado") : TEXT("Freio solto"), 2); } },
		{ K::H, TEXT("H"), K::Gamepad_LeftThumbstick, false, TEXT("L3"), TEXT("Pairar"), [](AAviao& A) { A.Pairar(A.F.Tipo == TEXT("plane") ? !A.F.Paira : !A.bPairar); } },
		{ K::X, TEXT("X"), K::Gamepad_RightThumbstick, true, TEXT("View + R3"), TEXT("Ligar e cortar o motor"), [](AAviao& A) { A.bLigado = !A.bLigado; A.Caixa->Toca(TEXT("clique")); A.Avisar(A.bLigado ? TEXT("Motor ligado") : TEXT("Motor cortado"), 2); } },
		{ K::T, TEXT("T"), K::Gamepad_FaceButton_Left, true, TEXT("View + X"), TEXT("Acelerar o tempo"), [](AAviao& A) { A.Acelera = A.Acelera >= 64 ? 1 : A.Acelera * 2; A.Avisar(A.Acelera > 1 ? FString::Printf(TEXT("Tempo %d× mais rápido longe do chão"), A.Acelera) : FString(TEXT("Tempo real")), 2); } },
		{ K::C, TEXT("C"), K::Gamepad_FaceButton_Top, false, TEXT("Y"), TEXT("Trocar de câmera"), [](AAviao& A) { A.TrocaCam((A.ModoCam + 1) % 6); } },
		{ K::Home, TEXT("Home"), K::Gamepad_RightThumbstick, false, TEXT("R3"), TEXT("Olhar à frente"), [](AAviao& A) { A.Olhar = FVector2D::ZeroVector; A.Zoom = 1; } },
		{ K::M, TEXT("M"), Nada, false, TEXT("View"), TEXT("Mapa grande"), [](AAviao& A) { A.Mapa(!A.bMapa); } },
		{ K::I, TEXT("I"), K::Gamepad_FaceButton_Right, true, TEXT("View + B"), TEXT("Fumaça colorida"), [](AAviao& A) { A.bFumaca = !A.bFumaca; A.Avisar(A.bFumaca ? TEXT("Fumaça ligada") : TEXT("Fumaça desligada"), 2); } },
		{ K::O, TEXT("O"), K::Gamepad_FaceButton_Bottom, true, TEXT("View + A"), TEXT("Luzes do avião"), [](AAviao& A) { A.bLuzes = !A.bLuzes; A.Caixa->Toca(TEXT("clique")); A.Avisar(A.bLuzes ? TEXT("Luzes acesas") : TEXT("Luzes apagadas"), 2); } },
		{ K::Seven, TEXT("7"), K::Gamepad_DPad_Up, true, TEXT("View + Direcional ↑"), TEXT("Faróis"), [](AAviao& A) { A.bFarois = !A.bFarois; A.Caixa->Toca(TEXT("clique")); A.Avisar(A.bFarois ? TEXT("Faróis ligados: acendem à noite e com o trem baixado") : TEXT("Faróis desligados"), 2.5); } },
		{ K::U, TEXT("U"), K::Gamepad_Special_Right, true, TEXT("View + Menu"), TEXT("Esconder o painel"), [](AAviao& A) { A.bPainel = !A.bPainel; } },
		{ K::P, TEXT("P"), K::Gamepad_FaceButton_Top, true, TEXT("View + Y"), TEXT("Foto"), [](AAviao& A) { FScreenshotRequest::RequestScreenshot(FPaths::Combine(FPlatformProcess::UserDir(), TEXT("../Pictures/Horizonte"), FDateTime::Now().ToString(TEXT("%Y-%m-%d %H-%M-%S.png"))), true, false); A.Avisar(TEXT("Foto em Imagens/Horizonte"), 2); } },
		{ K::J, TEXT("J"), Nada, false, TEXT("no menu"), TEXT("Trocar os efeitos visuais"), [](AAviao& A) { A.Avisar(A.Visual->Proximo()); A.Guardar(false); } },
		{ K::Y, TEXT("Y"), Nada, false, TEXT("no menu"), TEXT("Força do vento"), [](AAviao& A) { A.NivelVento = (A.NivelVento + 1) % 4; A.Avisar(TEXT("Vento: ") + FString(Ventos[A.NivelVento]).ToLower()); A.Guardar(false); } },
		{ K::Period, TEXT(". ,"), Nada, false, TEXT("no hangar"), TEXT("Trocar de aeronave"), [](AAviao& A) { A.Trocar(1); } },
		{ K::Tab, TEXT("Tab"), Nada, false, TEXT("no menu"), TEXT("Voltar ao hangar"), [](AAviao& A) { A.Hangar(); } },
		{ K::BackSpace, TEXT("Backspace"), Nada, false, TEXT("no menu"), TEXT("Recomeçar"), [](AAviao& A) { A.Repetir(); } },
	}; return L;
}

void AAviao::TrocaCam(int32 N) { ModoCam = N; Olhar = N == 4 ? FVector2D(-145, 2) : FVector2D::ZeroVector; Zoom = 1; bFixo = false; Avisar(FString(TEXT("Câmera: ")) + FString(Cameras[N]).ToLower(), 1.5); if (auto* C = Cast<APlayerController>(GetController()); C && C->PlayerCameraManager) C->PlayerCameraManager->SetGameCameraCutThisFrame(); }

void AAviao::Flap(int32 S) { if (!F.TemFlap || F.Paira) return Avisar(TEXT("Esta aeronave não tem flaps"), 2); const double A = Flaps; Flaps = FMath::Clamp(FMath::RoundToDouble((Flaps + S * .25) * 4) / 4, 0., 1.); if (A != Flaps) Caixa->Toca(TEXT("flap")); Avisar(FString::Printf(TEXT("Flaps %.0f%%"), Flaps * 100), 2); }

void AAviao::Comandos(float Dt)
{
	APlayerController* C = Cast<APlayerController>(GetController()); if (!C) return; auto Foi = [&](const FKey& Kb) { return C->WasInputKeyJustPressed(Kb); }; auto Esta = [&](const FKey& Kb) { return C->IsInputKeyDown(Kb); };
	for (const FKey& Kb : { EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_FaceButton_Left, EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_Special_Right, EKeys::Gamepad_Special_Left, EKeys::Gamepad_FaceButton_Top }) if (Foi(Kb)) bControle = true;
	for (const FKey& Kb : { EKeys::Left, EKeys::Right, EKeys::Up, EKeys::Down, EKeys::A, EKeys::D, EKeys::W, EKeys::S, EKeys::H }) if (Foi(Kb)) bControle = false;
	if (bMenu) return ComandosMenu(C); const bool bView = Esta(EKeys::Gamepad_Special_Left);
	if (Foi(EKeys::Escape) && bMapa) return Mapa(false); if (Foi(EKeys::Escape) || Foi(EKeys::Gamepad_Special_Right) && !bView) { Mapa(false); return Menu(true); }
	if (bHangar) return ComandosHangar(C);
	// com o piloto automático ligado, as setas e o direcional acertam o que ele segura
	const bool bAuto = Pil.Modo == 1; static double Rep = 0; const bool bPronto = (Rep -= Dt) <= 0; const int32 Ax = bAuto ? int32(Esta(EKeys::Right) || Esta(EKeys::Gamepad_RightShoulder)) - int32(Esta(EKeys::Left) || Esta(EKeys::Gamepad_LeftShoulder)) : 0, Ay = bAuto ? int32(Esta(EKeys::Up) || !bView && Esta(EKeys::Gamepad_DPad_Up)) - int32(Esta(EKeys::Down) || Esta(EKeys::Gamepad_DPad_Down)) : 0, Av = bAuto ? int32(Esta(EKeys::R) || Esta(EKeys::PageUp) || Esta(EKeys::Gamepad_RightTrigger)) - int32(Esta(EKeys::F) || Esta(EKeys::PageDown) || Esta(EKeys::Gamepad_LeftTrigger)) : 0; if (!(Ax || Ay || Av)) Rep = 0; else if (bPronto) { Ajustar(Ax, Ay, Av); Rep = .13; }
	if (Foi(EKeys::Gamepad_Special_Left)) bCombo = false;
	for (const FCmd& X : Cmds())
	{
		const bool bT = Foi(X.T); bool bG = X.G.IsValid() && X.bView == bView && Foi(X.G); if (bG && X.bView) bCombo = true;
		if (bG && bAuto && !bView) { if (X.G == EKeys::Gamepad_DPad_Up || X.G == EKeys::Gamepad_DPad_Down) bG = false; else if (X.G == EKeys::Gamepad_FaceButton_Left) { bG = false; Rota(); } else if (X.G == EKeys::Gamepad_LeftThumbstick) { bG = false; Copiloto(true); } }
		if (bT || bG) { X.Faz(*this); if (bHangar || bMenu) return; }
	}
	if (C->WasInputKeyJustReleased(EKeys::Gamepad_Special_Left) && !bCombo) Mapa(!bMapa); if (Foi(EKeys::Comma)) Trocar(-1);
	const FKey Nums[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six }; for (int32 I = 0; I < 6; I++) if (Foi(Nums[I])) TrocaCam(I);
	auto E = [&](const FKey& Kp, const FKey& Kp2, const FKey& Kn, const FKey& Kn2) { return double(Esta(Kp) || Esta(Kp2)) - double(Esta(Kn) || Esta(Kn2)); };
	auto Eixo = [&](const FKey& Kx) { const double X = C->GetInputAnalogKeyState(Kx), A = FMath::Abs(X); return A < .12 ? 0. : FMath::Sign(X) * FMath::Pow((A - .12) / .88, 1.5); };
	auto Ir = [&](double& X, double Alvo) { X = FMath::FInterpConstantTo(X, Alvo, Dt, Alvo == 0 ? 5 : 2.6); };
	const double Px = Eixo(EKeys::Gamepad_LeftX), Py = Eixo(EKeys::Gamepad_LeftY), Qc = FMath::Clamp((E(EKeys::S, bAuto ? EKeys::S : EKeys::Down, EKeys::W, bAuto ? EKeys::W : EKeys::Up) - Py) * (bInverte ? -1 : 1), -1., 1.), Qa = FMath::Clamp(E(EKeys::D, bAuto ? EKeys::D : EKeys::Right, EKeys::A, bAuto ? EKeys::A : EKeys::Left) + Px, -1., 1.);
	if (Pil.Modo) { Pil.Forte = FMath::Max(FMath::Abs(Qc), FMath::Abs(Qa)) > .55 ? Pil.Forte + Dt : 0; if (Pil.Forte > .3) Automatico(false); }
	bFreio = Esta(EKeys::SpaceBar) || Esta(EKeys::Gamepad_FaceButton_Bottom) && !bView || bSolo && bEstac;
	if (!Pil.Modo)
	{
		Ir(Cabo, Qc); Ir(Asa, Qa); Ir(Leme, FMath::Clamp(E(EKeys::E, EKeys::Gamepad_RightShoulder, EKeys::Q, EKeys::Gamepad_LeftShoulder), -1., 1.)); if (bPairar && FMath::Abs(Qc) > .1) bPairar = F.Tipo != TEXT("heli") && bPairar;
		const double Mp = FMath::Clamp(E(EKeys::R, EKeys::PageUp, EKeys::F, EKeys::PageDown) + C->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) - C->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis), -1., 1.);
		bReverso = bSolo && !F.Paira && Mp < -.3 && Motor < .02 && Rola > 3 && F.Cat != TEXT("planador"); // potência no zero e F ainda apertado
		if (F.Paira) Motor = FMath::FInterpConstantTo(Motor, FMath::Abs(Mp) > .05 ? .5 + Mp * .5 : bSolo ? 0 : .5, Dt, 2.4f); else Motor = FMath::Clamp(Motor + Dt * .45 * Mp, 0., 1.); // solto, o coletivo volta ao meio e a altura fica
		if (bEstac && bSolo && Motor > .35) { bEstac = false; Avisar(TEXT("Freio solto"), 1.5); }
	}
	if (Foi(EKeys::MouseScrollUp) || Foi(EKeys::MouseScrollDown)) { const double Kz = Foi(EKeys::MouseScrollUp) ? .87 : 1.15; if (bMapa) MapaKm = FMath::Clamp(MapaKm * Kz, 6., 20000.); else Zoom = FMath::Clamp(Zoom * Kz, .4, ModoCam == 0 ? 1.15 : 4.); }
	float Mx = 0, My = 0; C->GetInputMouseDelta(Mx, My); const double Rx = Eixo(EKeys::Gamepad_RightX), Ry = Eixo(EKeys::Gamepad_RightY);
	if (bMapa)
	{
		static FVector2D De; static bool bArrasta = false; float X, Y; if (C->GetMousePosition(X, Y) && MapaEs > 0)
		{
			const FVector2D M(X, Y); if (Foi(EKeys::LeftMouseButton)) { De = M; bArrasta = false; } else if (Esta(EKeys::LeftMouseButton) && (bArrasta || FVector2D::Distance(M, De) > 5)) { bArrasta = true; MapaD -= (M - De) * MapaEs; De = M; }
			if (C->WasInputKeyJustReleased(EKeys::LeftMouseButton) && !bArrasta) { int32 Me = -1; double Dm = 22 * MapaEs; for (int32 I = 0; I < Pistas.Num(); I++) { const double D = FVector2D::Distance(AMundo::Merc(Pistas[I].Ini + Pistas[I].Dir * Pistas[I].L * 50), MapaCe + (M - MapaM) * MapaEs); if (D < Dm) { Dm = D; Me = I; } } if (Me >= 0) { Destino = Destino == Me ? -1 : Me; Avisar(Destino < 0 ? FString(TEXT("Destino apagado")) : TEXT("Destino: ") + Pistas[Me].Nome, 2.5); } }
		}
		MapaD += FVector2D(Rx, -Ry) * MapaEs * 700 * Dt; return;
	}
	Olhar += FVector2D(Mx * 2.2 + Rx * 130 * Dt, My * 2.2 + Ry * 90 * Dt); Olhar.Y = FMath::Clamp(Olhar.Y, -70., 60.); if (ModoCam == 0) Olhar.X = FMath::Clamp(Olhar.X, -150., 150.);
	if (ModoCam < 3 && !bParado && !(ModoCam == 1 && bNivela) && FMath::Abs(Mx) + FMath::Abs(My) < .01 && Rx == 0 && Ry == 0) Olhar *= FMath::Exp(-Dt * 1.2); // volta sozinha para a frente
}

void AAviao::Rota() { if (!Pistas.IsValidIndex(Destino)) return Avisar(TEXT("Escolha um destino no mapa (M) ou no menu"), 2.5); if (Pil.Modo != 1) Automatico(true); if (Pil.Modo != 1) return; Pil.bRota = !Pil.bRota; Avisar(Pil.bRota ? TEXT("Rota: ") + Pistas[Destino].Nome : FString(TEXT("Rumo fixo")), 2.5); }

// rastro que sai da cauda e se espalha: uma fita virada para a câmera
void AAviao::Fumaca(float Dt)
{
	const double Agora = GetWorld()->TimeSeconds; const FVector P = GetActorLocation() - GetActorForwardVector() * F.Tamanho * 48; if (bFumaca && !bHangar && Bateu <= 0 && (Trilha.IsEmpty() || FVector::Dist(Trilha.Last().P, P) > FMath::Clamp(Vel.Size() * 8, 150., 3000.))) Trilha.Add({ P, GetActorForwardVector(), Agora });
	while (Trilha.Num() && Agora - Trilha[0].T > 14 || Trilha.Num() > 160) Trilha.RemoveAt(0); if (Trilha.Num() < 2) { if (Rastro) Rastro->SetVisibility(false); return; }
	if (!Rastro) { Rastro = NewObject<UProceduralMeshComponent>(this); Rastro->SetupAttachment(RootComponent); Rastro->SetUsingAbsoluteLocation(true); Rastro->SetUsingAbsoluteRotation(true); Rastro->SetUsingAbsoluteScale(true); Rastro->SetCollisionEnabled(ECollisionEnabled::NoCollision); Rastro->SetCastShadow(false); Rastro->RegisterComponent(); MatRastro = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Fumaca.M_Fumaca")), this); }
	MatRastro->SetVectorParameterValue(TEXT("Tom"), Fumos[CorFumaca].Value); const FVector O = P, Ca = Cam->GetComponentLocation(); TArray<FVector> V, Nm; TArray<FVector2D> U, U1; TArray<int32> Tr; double S = 0; const int32 N = Trilha.Num() + (bFumaca ? 1 : 0);
	for (int32 I = 0; I < N; I++) { const FNo X = I < Trilha.Num() ? Trilha[I] : FNo{ P, GetActorForwardVector(), Agora }; const double Id = Agora - X.T; const FVector Q = X.P + FVector(Vento.X, Vento.Y, 0) * Id * 60, L = FVector::CrossProduct(X.D, Ca - Q).GetSafeNormal() * (60 + F.Tamanho * 4 + Id * 210); S = X.P.Size2D() / 100; for (int32 K : { -1, 1 }) { V.Add(Q + L * K - O); Nm.Add((Ca - Q).GetSafeNormal()); U.Add(FVector2D(K, FMath::Fmod(X.T * 40, 4000.))); U1.Add(FVector2D(FMath::Clamp(1 - Id / 14, 0., 1.) * FMath::Min(1., I * .5 + .1), 0)); } if (I) { const int32 B = I * 2; Tr.Append({ B - 2, B - 1, B + 1, B - 2, B + 1, B }); } }
	Rastro->SetVisibility(true); Rastro->SetWorldLocation(O); Rastro->CreateMeshSection(0, V, Tr, Nm, U, U1, {}, {}, {}, {}, false); Rastro->SetMaterial(0, MatRastro);
}

void AAviao::Sons(float Dt)
{
	auto& S = Caixa->S; static const float Vs9[] = { 0, .25f, .5f, .7f, 1 }; S.Vol = Vs9[Volume]; Caixa->bVoz = bVoz; S.bAtivo = !bHangar && !bMenu && Bateu <= 0 && Espera <= 0; S.bDentro = ModoCam == 0; S.Rpm = !bLigado || bSolo && Motor < .01 && bHangar ? 0 : F.Paira ? .75 + .25 * Motor : .22 + .78 * Motor; S.Pot = Mot(); S.Pos = Pos; S.Vel = Vel.Size() * FMath::Sqrt(Ro(GetActorLocation().Z / 100) / 1.225); S.Agua = Mundo->Rugido; S.Chuva = FMath::Min(1., Visual->Chovendo() * 1.4);
	const TCHAR* Av = Alarme(); S.bBuzina = !FCString::Strcmp(Av, TEXT("ESTOL")) || !FCString::Strcmp(Av, TEXT("TREM")); if (UltAviso != Av) { UltAviso = Av; if (UltAviso == TEXT("SUBA")) Caixa->Fala(TEXT("Suba! Suba!")); else if (UltAviso == TEXT("TREM")) Caixa->Fala(TEXT("Trem de pouso")); else if (UltAviso == TEXT("VELOCIDADE")) Caixa->Fala(TEXT("Velocidade")); }
	static const TPair<int32, const TCHAR*> L[] = { { 500, TEXT("quinhentos") }, { 100, TEXT("cem") }, { 50, TEXT("cinquenta") }, { 40, TEXT("quarenta") }, { 30, TEXT("trinta") }, { 20, TEXT("vinte") }, { 10, TEXT("dez") } }; const double Pe = Altura / .3048; if (!F.Paira && !bSolo && !bHangar) for (const auto& X : L) { if (Pe > X.Key * 1.4 + 20) Falados.Remove(X.Key); else if (VSolo().Z < -.5 && Pe < X.Key && Pe > X.Key * .6 && !Falados.Contains(X.Key)) { Falados.Add(X.Key); Caixa->Fala(X.Value); break; } }
}

static double FixoK = 0; // kelvins, para as fotos: último campo de -HzCenas

void AAviao::Barreira(float Dt)
{
	static const double FixoM = [] { double V = 0; FParse::Value(FCommandLine::Get(), TEXT("HzMach="), V); return V; }(); // para as fotos
	const FVector P = GetActorLocation(); const double Alt = P.Z / 100, V = Vel.Size(), M = FixoM > 0 ? FixoM : Mach, Tam = F.Tamanho, Env = FMath::Min(F.Largura * .5, Tam * .42), Umido = (1 - FMath::SmoothStep(7000., 14000., Alt)) * .75 + .25; const bool bVoa = !bHangar && !bSolo && Bateu <= 0;
	// calor na borda de ataque: o que o ar freado entrega contra o que a pele irradia (Sutton-Graves), como no jogo antigo
	const double Ta = Alt < 11000 ? 288.15 - .0065 * Alt : Alt < 20000 ? 216.65 : 216.65 + .001 * (Alt - 20000), Tr = Ta * (1 + .18 * M * M), Qe = 1.74e-4 * FMath::Sqrt(Ro(Alt) / .05) * V * V * V; double Lo = Ta, Hi = FMath::Max(Tr, Ta);
	for (int32 I = 0; I < 24; I++) { const double X = (Lo + Hi) / 2; if (Qe * (1 - X / Tr) > 4.8e-8 * (X * X * X * X - Ta * Ta * Ta * Ta)) Lo = X; else Hi = X; }
	Pele = FixoK > 0 ? FixoK : !bVoa ? 288 : Pele + (Lo - Pele) * (1 - FMath::Exp(-Dt * Ritmo() / (Lo > Pele ? 5 : 11)));
	if (bVooNovo) { bVooNovo = false; bSupersonico = M >= 1; bCone = true; }
	const bool bParada = ModoCam == 3 || ModoCam == 5; const FVector Oc = (Cam->GetComponentLocation() - P) / 100, Vs = VSolo();
	if (bVoa && M >= 1 && !bSupersonico) { bSupersonico = true; OndaT = 0; Treme = bParada ? 0 : 1; if (Onda) Onda->SetWorldLocation(P); Avisar(TEXT("Mach 1: barreira do som rompida"), 3); if (!bParada) { Caixa->Toca(TEXT("estrondo")); Vibra(1, .5f); } }
	else if (bSupersonico && M < .97) { bSupersonico = false; if (bVoa) Avisar(TEXT("Abaixo de Mach 1"), 2); }
	if (bParada && bVoa) { const double S = FMath::Max(1., Vs.Size()), B = -FVector::DotProduct(Oc, Vs) / S, L2 = Oc.SizeSquared() - B * B; const bool bJa = M <= 1 || B > 0 && B * B > L2 * (M * M - 1); if (bJa && !bCone && Oc.Size() < 9000) { Caixa->Toca(TEXT("estrondo")); Vibra(1, .5f); Treme = FMath::Min(1., 260 / FMath::Max(90., Oc.Size())); } bCone = bJa; } else bCone = true; // parado no chão, o estrondo só chega quando o cone passa
	Treme *= FMath::Exp(-Dt * 3.2); OndaT += Dt; const double Quer = bVoa && !F.Paira ? (M < 1 ? FMath::SmoothStep(.925, .985, M) : 1 - FMath::SmoothStep(1.04, 1.16, M)) * Umido : 0; Nevoa += (Quer - Nevoa) * (1 - FMath::Exp(-Dt * 5));
	auto Nuvem = [&](TObjectPtr<UStaticMeshComponent>& C, bool bVe, double Raio, double Fundo, double Forca, bool bAnel)
	{
		if (!bVe) { if (C) C->SetVisibility(false); return; }
		if (!C) { C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetupAttachment(Corpo); if (bAnel) C->SetUsingAbsoluteLocation(true); C->SetTranslucentSortPriority(5); C->RegisterComponent(); C->SetWorldLocation(P); auto* D = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Vapor.M_Vapor")), this); D->SetScalarParameterValue(TEXT("Anel"), bAnel); C->SetMaterial(0, D); }
		C->SetVisibility(true); C->SetRelativeScale3D(FVector(2.6 * FMath::Max(Raio, Fundo))); auto* D = CastChecked<UMaterialInstanceDynamic>(C->GetMaterial(0)); D->SetScalarParameterValue(TEXT("Raio"), Raio); D->SetScalarParameterValue(TEXT("Fundo"), Fundo); D->SetScalarParameterValue(TEXT("Forca"), Forca);
	};
	const double Rv = Env * 1.5 * (1 + .02 * FMath::Sin(GetWorld()->TimeSeconds * 23)); Nuvem(Vapor, Nevoa > .01, Rv, Rv * .30, Nevoa, false); if (Vapor) Vapor->SetRelativeLocation(FVector(Tam * (.02 - .08 * FMath::SmoothStep(.95, 1.1, M)) * 100, 0, 0));
	const bool bPlasma = Pele > 970; if (bPlasma && !Plasma) { Plasma = NewObject<UStaticMeshComponent>(this); Plasma->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Plasma->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Plasma.M_Plasma"))); Plasma->SetCollisionEnabled(ECollisionEnabled::NoCollision); Plasma->SetCastShadow(false); Plasma->SetupAttachment(Corpo); Plasma->RegisterComponent(); }
	if (Plasma) { Plasma->SetVisibility(bPlasma); Plasma->SetRelativeLocation(FVector(Ponta - Tam * .47, 0, 0) * 100); Plasma->SetRelativeScale3D(FVector(Tam * 1.06, Borda.Y * 2, 1)); }
	const double To = OndaT / .9; Nuvem(Onda, To < 1, Env + OndaT * 150, 3 + OndaT * 14, FMath::Square(1 - To) * (.4 + .5 * Umido), true);
}

/** Por dentro o casco de fora some só em volta do piloto (quem recorta é o material); asas, nariz e hélices continuam à vista. */
void AAviao::Entrar(bool bEntra)
{
	if (bDentro != bEntra)
	{
		bDentro = bEntra; for (auto* C : { Cab.Get(), Manche.Get(), Manete.Get() }) if (C) C->SetVisibility(bEntra); Corpo->SetCastShadow(!bEntra); for (auto& X : Moveis) if (auto* S = Cast<UStaticMeshComponent>(X.C)) S->SetCastShadow(!bEntra); for (auto& X : Giros) X.C->SetCastShadow(!bEntra); // senão o casco taparia o sol
		GNearClippingPlane = bEntra ? 4 : 10;
	}
	Cam->PostProcessSettings.AutoExposureMinBrightness = bEntra && Cab ? FMath::Lerp(Visual->EvMin, Visual->EvMax, .45) : Visual->EvMin; // o olho do piloto se acostuma à paisagem, não ao painel escuro
	auto* I = MpcVento ? GetWorld()->GetParameterCollectionInstance(MpcVento) : nullptr; if (!I) return; const FVector Fr = GetActorForwardVector(), La = GetActorRightVector(); const FVector Pc = Cam->GetComponentLocation(), P = GetActorLocation(), Ol = P + GetActorQuat().RotateVector(F.Olho);
	I->SetVectorParameterValue(TEXT("Frente"), FLinearColor(Fr)); I->SetVectorParameterValue(TEXT("Lado"), FLinearColor(La)); I->SetVectorParameterValue(TEXT("Corte"), FLinearColor(Ck.Frente, Ck.Casco, bEntra && Cab, 0)); I->SetVectorParameterValue(TEXT("Calor"), FLinearColor(FMath::Clamp((Pele - 480) / 1400, 0., 1.6), Ponta + FVector::DotProduct(P - Pc, Fr) / 100, FMath::Max(1., F.Tamanho), FVector::DotProduct(P - Pc, La) / 100)); I->SetVectorParameterValue(TEXT("Borda"), FLinearColor(Borda.X, Borda.Y, FVector::DotProduct(P - Pc, GetActorUpVector()) / 100 + Borda.Z, Borda.W));
}

/** O aviso em vermelho do painel, que também fala e apita. */
const TCHAR* AAviao::Alarme() const
{
	if (bSolo || F.Paira || bHangar || Bateu > 0) return TEXT(""); const FVector V = VSolo(); const double Ar = Vel.Size() * FMath::Sqrt(Ro(GetActorLocation().Z / 100) / 1.225);
	return Ar < VsAgora() * .97 ? TEXT("ESTOL") : V.Z < -2 && Altura / -V.Z < 7 && !(TremBaixado() && V.Z > -8) ? TEXT("SUBA") : Ar > F.Vmax * 1.03 ? TEXT("VELOCIDADE") : !TremBaixado() && Altura < 160 && V.Z < -.5 && Ar < F.Vs * 1.7 ? TEXT("TREM") : TEXT("");
}

void AAviao::ComandosHangar(APlayerController* C)
{
	auto Foi = [&](std::initializer_list<FKey> L) { for (const FKey& Kb : L) if (C->WasInputKeyJustPressed(Kb)) return true; return false; };
	if (Foi({ EKeys::Right, EKeys::D, EKeys::N, EKeys::Gamepad_DPad_Right })) Trocar(1);
	if (Foi({ EKeys::Left, EKeys::A, EKeys::B, EKeys::Gamepad_DPad_Left })) Trocar(-1);
	const int32 Sobe = int32(Foi({ EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down })) - int32(Foi({ EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up }));
	if (Sobe) { const int32 Alvo = (Ordem(F.Cat) + Sobe + 7) % 7; const int32 I = Frota.IndexOfByPredicate([&](const FVaga& X) { return Ordem(X.Cat) == Alvo; }); if (I >= 0) Trocar(I - Qual); }
	if (Foi({ EKeys::T, EKeys::Gamepad_RightShoulder })) Avisar(Visual->Proximo());
	float Mx = 0, My = 0; C->GetInputMouseDelta(Mx, My); Olhar += FVector2D(Mx * 2.2 + C->GetInputAnalogKeyState(EKeys::Gamepad_RightX) * 2, My * 1.5 + C->GetInputAnalogKeyState(EKeys::Gamepad_RightY)); Olhar.Y = FMath::Clamp(Olhar.Y, -40., 14.);
	if (Foi({ EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom })) Comecar(0); else if (Foi({ EKeys::L, EKeys::Gamepad_FaceButton_Left })) Comecar(1); else if (Foi({ EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Top })) Comecar(2);
}

void AAviao::Camera(float Dt)
{
	if (bHangar) // gira devagar em volta da aeronave, deixando a coluna do texto livre
	{
		Olhar.X += Dt * 5; const FRotator B(Olhar.Y - 8, HangarRumo + 180 + Olhar.X, 0); const FVector P = HangarP + FVector(0, 0, FMath::Max(140., F.Apoio * 115)), Fr = B.Vector(), Di = FRotationMatrix(B).GetUnitAxis(EAxis::Y); const double Longe = 100 * FMath::Min(2.6 + 1.25 * FMath::Max(F.Tamanho, F.Largura * .95), 58.);
		FVector L = P - Fr * Longe - Di * Longe * .15; FHitResult H; if (GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 100), L, ECC_Visibility)) L = H.Location + H.Normal * 60; L.Z = FMath::Max(L.Z, HangarP.Z + 60); Cam->SetWorldLocationAndRotation(L, B); Cam->SetFieldOfView(66 + FMath::Clamp((F.Tamanho - 45) * .95, 0., 18.)); Entrar(false); return;
	}
	const FQuat Q = GetActorQuat(); const FVector P = GetActorLocation(); const double Longe = 100 * (2 + 1.05 * FMath::Max3(F.Comp, F.Env * .8, 5.)) * Zoom; FQuat Base; FVector L; double Fov = 72 + 10 * FMath::SmoothStep(F.V0, F.V0 * 2.5, Vel.Size());
	int32 Modo = ModoCam; FVector Tr = Fixo; if (Modo == 5) { int32 M = -1; double Dm = 1.5e6; for (int32 I = 0; I < Pistas.Num(); I++) { const double D = FVector::Dist2D(P, Pistas[I].Ini); if (D < Dm) { Dm = D; M = I; } } if (M < 0) Modo = 3; else { const FPista& X = Pistas[M]; Tr = X.Ini + X.Dir * X.L * 50 + FVector(-X.Dir.Y, X.Dir.X, 0) * 26000 + FVector(0, 0, 3400); } } // torre só perto de aeroporto
	if (Modo == 0) { Base = Q * FRotator(Olhar.Y - 11, Olhar.X, 0).Quaternion(); L = P + Q.RotateVector(F.Olho); Fov = 94 * Zoom; }
	else if (Modo == 2) { Base = Q * FRotator(Olhar.Y - 6, Olhar.X - 36, 0).Quaternion(); L = P + Q.RotateVector(FVector(-F.Tamanho * .13 - 2, FMath::Max(2.2, F.Largura * .51), FMath::Max(.8, F.Apoio * .5)) * 100); Fov = FMath::Min(110., 74 * Zoom); }
	else if (Modo == 3 || Modo == 5)
	{
		if (Modo == 3) { const FVector V = VSolo(); const double S = V.Size(), D = FVector::Dist(Fixo, P) / 100; if (!bFixo || D > FMath::Max(260., S * 4.2) && FVector::DotProduct(P - Fixo, V) > 0 || D > FMath::Max(2500., S * 9)) { const FVector Fr = S > 3 ? V.GetSafeNormal2D() : GetActorForwardVector(); const double R = F.Tamanho * .75 + 14; Fixo = P + (Fr * (FMath::Max(S, 8.) * 3.4 + F.Tamanho) + FVector(-Fr.Y, Fr.X, 0) * R * (FMath::RandBool() ? 1 : -1) + FVector(0, 0, V.Z * 3.4 + (FMath::FRand() - .3) * F.Tamanho * .5)) * 100; bFixo = true; if (const auto H = Solo(Fixo)) Fixo.Z = FMath::Max(Fixo.Z, *H * 100 + 200); } Tr = Fixo; }
		L = Tr; Base = (P - L).Rotation().Quaternion(); Fov = FMath::Clamp(2 * FMath::RadiansToDegrees(FMath::Atan(F.Tamanho * 110 / FMath::Max(1., (P - L).Size()))) * Zoom, 1.2, 80.);
	}
	else
	{
		if (Modo == 1 && !bNivela) { CamQ = FQuat::Slerp(CamQ, Q, 1 - FMath::Exp(-Dt * 3.2)); Base = CamQ * FRotator(Olhar.Y - 9, Olhar.X, 0).Quaternion(); } else Base = FRotator(Olhar.Y - 12, Olhar.X + (Modo == 1 ? GetActorRotation().Yaw : 0), 0).Quaternion();
		L = P - Base.GetForwardVector() * Longe + Base.GetUpVector() * Longe * .12; FHitResult H; if (GetWorld()->LineTraceSingleByChannel(H, P, L, ECC_Visibility)) L = H.Location + H.Normal * (Altura < 30 ? 40 : 150);
		L.Z = FMath::Max(L.Z, Altura < 30 ? 80. : 300.); if (const TOptional<double> Hc = Mundo->Chao(L)) L.Z = FMath::Max(L.Z, *Hc * 100 + (Altura < 30 ? 80 : 300));
	}
	if (Treme > .01) { const double Tm = GetWorld()->TimeSeconds; Base = Base * FRotator(FMath::Sin(Tm * 83) * Treme * .4, 0, FMath::Sin(Tm * 61) * Treme * .5).Quaternion(); }
	Cam->SetWorldLocationAndRotation(L, Base); Cam->SetFieldOfView(Fov); Entrar(Modo == 0);
}

// Trem, flaps e freios andam no relógio da simulação: com o tempo acelerado o avião chegava à pista antes de o trem descer.
void AAviao::Mover(double Dt)
{
	auto Vai = [&](double& X, double Alvo, double Taxa) { X = FMath::FInterpConstantTo(X, Alvo, Dt, Taxa); };
	Vai(FlapT, Flaps, .22); Vai(TremT, bTrem || F.TremFixo ? 1 : 0, .2); Vai(SplT, bFreio && !bSolo || bAero || bPousou && Rola > 5 ? 1 : 0, 1.4); Vai(Varre, F.Paira ? 0 : FMath::SmoothStep(170., 320., Vel.Size()), .2); Vai(ViraT, bSolo ? FMath::Clamp(Leme + Asa, -1., 1.) / (1 + Rola * .08) : 0, 2.5);
}

// O mesmo que o jogo antigo mexia, com os mesmos ângulos. Eixos do jogo antigo viram espelhados, por isso o giro entra com sinal trocado.
void AAviao::Animar(float Dt)
{
	if (!bMoveu) Mover(Dt); bMoveu = false;
	for (double S = FMath::Min(Dt, .1f); S > 0; S -= .008) { const double H = FMath::Min(S, .008); MolaV += (-90 * Mola - 9 * MolaV) * H; Mola = FMath::Clamp(Mola + MolaV * H, 0., .3 * F.Apoio); }
	RodaV = bSolo ? Rola : RodaV * FMath::Exp(-Dt * .4); RodaAng += RodaV * Dt; const double Te = TremT * TremT * (3 - 2 * TremT);
	for (const FMovel& E : Moveis)
	{
		static const FName Ail("ail"), Elev("elev"), Flap("flap"), Flaperon("flaperon"), Elevon("elevon"), Taileron("taileron"), Rud("rud"), Spl("spl"), Canard("canard"), Tr("trem"), Perna("perna"), Roda("roda"), Bis("canard_"), Nariz("nose_"), Bocal("bocal_"), Asas("varre_"), Xis("xis_");
		double A = 0; FVector P = E.P; FQuat Q; bool bPronto = true;
		if (E.T == Tr) { const double T1 = E.b ? 1 : Te; Q = FQuat(E.Eixo, (1 - T1) * 1.62); if (E.C->IsVisible() != (E.b || TremT > .03)) E.C->SetVisibility(E.b || TremT > .03, true); }
		else if (E.T == Perna) { P.Z += Mola * 100; Q = FQuat(FVector::UpVector, E.b ? ViraT * .6 : 0); }
		else if (E.T == Roda) Q = FQuat(FVector::RightVector, FMath::Fmod(RodaAng / E.R, 2 * PI));
		else if (E.T == Bis) Q = FQuat(FVector::RightVector, -Cabo * .3) * FQuat(FVector::UpVector, Leme * .3);
		else if (E.T == Nariz) Q = FQuat(FVector::RightVector, Te * .2);
		else if (E.T == Bocal) Q = FQuat(FVector::RightVector, Cabo * .3);
		else if (E.T == Asas) Q = FQuat(FVector::UpVector, -E.S * Varre * .82);
		else if (E.T == Xis) Q = FQuat(FVector::ForwardVector, (1 - Te) * .27 * E.S);
		else bPronto = false;
		if (!bPronto)
		{
			if (E.T == Ail) A = -Asa * .4 * E.S; else if (E.T == Elev) A = -Cabo * .42; else if (E.T == Flap) { A = FlapT * .62; P -= FVector(.35, 0, .12) * FlapT * E.Corda * 100; }
			else if (E.T == Flaperon) A = -Asa * .35 * E.S + FlapT * .35; else if (E.T == Elevon) A = -Asa * .3 * E.S - Cabo * .35; else if (E.T == Taileron) A = -Cabo * .32 - Asa * .12 * E.S; else if (E.T == Rud) A = Leme * .42;
			else if (E.T == Spl) A = -FMath::Max(SplT * .9, FMath::Max(0., Asa * E.S) * .35); else if (E.T == Canard) A = Cabo * .35;
			Q = FQuat(E.Eixo, -A * E.Mul);
		}
		E.C->SetRelativeLocationAndRotation(P, Q);
	}
	if (Manche) { if (Ck.bVolante) Manche->SetRelativeLocationAndRotation(Ck.Man - FVector(Cabo * 8, 0, 0), FQuat(FVector::ForwardVector, -Asa * .9)); else Manche->SetRelativeRotation(FQuat(FVector::RightVector, -Cabo * .24) * FQuat(FVector::ForwardVector, -Asa * .24)); }
	if (Manete) { if (Ck.bPuxa) Manete->SetRelativeLocation(Ck.Pot + FVector(-7 + Motor * 7, 0, 0)); else Manete->SetRelativeRotation(FQuat(FVector::RightVector, -(Ck.bHeli ? Motor * .3 - .12 : .5 - Motor))); }
}

// -HzTeclas (sem -HzTeste): aperta as teclas como o jogador faria e confere o que cada uma fez
void AAviao::Teclas()
{
	auto* C = Cast<APlayerController>(GetController()); static double Prox = 8; static int32 P = 0, Ruim = 0; static FKey Solta; const double Tm = GetWorld()->TimeSeconds; if (!C || Tm < Prox) return; Prox = Tm + .25;
	if (Solta.IsValid()) { C->InputKey(FInputKeyEventArgs::CreateSimulated(Solta, IE_Released, 0)); Solta = FKey(); return; }
	static double Al = 0, Ru = 0, Ve = 0; static int32 Cl = 0, Vt = 0, Vi = 0; // como estava antes de cada tecla
	struct FPasso { FKey K; const TCHAR* Que; TFunction<bool()> Certo; double Espera; };
	const FPasso L[] = {
		{ EKeys::Escape, TEXT("Esc no hangar abre o menu"), [&] { return bMenu && bHangar; }, 0 }, { EKeys::Escape, TEXT("Esc fecha"), [&] { return !bMenu; }, 0 },
		{ EKeys::SpaceBar, TEXT("Espaco sai voando"), [&] { return !bHangar && !bSolo; }, 1 },
		{ EKeys::K, TEXT("K baixa flaps"), [&] { return Flaps > .2; }, 2 },
		{ EKeys::K, TEXT("flap anda"), [&] { return FlapT > .3; }, 2 },
		{ EKeys::G, TEXT("G baixa o trem"), [&] { return bTrem; }, 6 },
		{ EKeys::G, TEXT("trem baixou e recolhe"), [&] { return !bTrem; }, 6 },
		{ EKeys::L, TEXT("trem recolhido"), [&] { return TremT < .01 && Flaps < .3; }, 0 },
		{ EKeys::Gamepad_DPad_Down, TEXT("controle baixa flaps"), [&] { return Flaps > .4; }, 0 },
		{ EKeys::Gamepad_Special_Right, TEXT("Menu abre o menu"), [&] { return bMenu; }, 0 },
		{ EKeys::Gamepad_RightShoulder, TEXT("RB troca de aba"), [&] { return Aba == 1; }, 0 },
		{ EKeys::Right, TEXT("seta troca o clima"), [&] { return Visual->Clima != Cl; }, 0 },
		{ EKeys::Left, TEXT("seta desfaz"), [&] { return Visual->Clima != Cl; }, 0 },
		{ EKeys::Escape, TEXT("Esc volta ao voo"), [&] { return !bMenu && !bHangar; }, 0 },
		{ EKeys::Z, TEXT("Z liga o automatico"), [&] { return Pil.Modo == 1; }, 0 },
		{ EKeys::Up, TEXT("seta sobe a altitude"), [&] { return Pil.Alt > Al; }, 0 },
		{ EKeys::Right, TEXT("seta muda o rumo"), [&] { return Pil.Rumo != Ru; }, 0 },
		{ EKeys::R, TEXT("R aumenta a velocidade"), [&] { return Pil.Vel > Ve; }, 0 },
		{ EKeys::Z, TEXT("Z desliga"), [&] { return Pil.Modo == 0; }, 0 },
		{ EKeys::V, TEXT("V chama o copiloto"), [&] { return Pil.Modo == 2; }, 1 },
		{ EKeys::V, TEXT("V devolve"), [&] { return Pil.Modo == 0; }, 0 },
		{ EKeys::M, TEXT("M abre o mapa"), [&] { return bMapa; }, 2 },
		{ EKeys::Escape, TEXT("Esc fecha o mapa"), [&] { return !bMapa && !bMenu; }, 0 },
		{ EKeys::C, TEXT("C troca a camera"), [&] { return ModoCam == 2; }, 0 },
		{ EKeys::Six, TEXT("6 vai para a torre"), [&] { return ModoCam == 5; }, 1 },
		{ EKeys::Two, TEXT("2 volta para tras"), [&] { return ModoCam == 1; }, 0 },
		{ EKeys::X, TEXT("X corta o motor"), [&] { return !bLigado; }, 0 },
		{ EKeys::X, TEXT("X liga o motor"), [&] { return bLigado; }, 0 },
		{ EKeys::N, TEXT("N abre o freio aerodinamico"), [&] { return bAero && SplT > .2; }, 1 },
		{ EKeys::N, TEXT("N fecha"), [&] { return !bAero; }, 0 },
		{ EKeys::T, TEXT("T acelera o tempo"), [&] { return Acelera == 2 && Ritmo() == (Altura < 600 ? 1 : 2); }, 1 },
		{ EKeys::I, TEXT("I solta fumaca"), [&] { return bFumaca && Trilha.Num() > 2; }, 2 },
		{ EKeys::I, TEXT("I para"), [&] { return !bFumaca; }, 0 },
		{ EKeys::O, TEXT("O apaga as luzes"), [&] { return !bLuzes; }, 0 },
		{ EKeys::Seven, TEXT("7 desliga os farois"), [&] { return !bFarois; }, 0 },
		{ EKeys::Seven, TEXT("7 liga os farois"), [&] { return bFarois; }, 0 },
		{ EKeys::B, TEXT("B puxa o freio"), [&] { return bEstac; }, 0 },
		{ EKeys::U, TEXT("U esconde o painel"), [&] { return !bPainel; }, 0 },
		{ EKeys::H, TEXT("H avisa que nao paira"), [&] { return !bPairar; }, 0 },
		{ EKeys::Y, TEXT("Y muda o vento"), [&] { return NivelVento != Vt; }, 0 },
		{ EKeys::J, TEXT("J muda o visual"), [&] { return Visual->Qual != Vi; }, 2 },
		{ EKeys::Gamepad_Special_Left, TEXT("View abre o mapa"), [&] { return bMapa; }, 0 },
		{ EKeys::Gamepad_Special_Left, TEXT("View fecha"), [&] { return !bMapa; }, 0 },
		{ EKeys::Tab, TEXT("Tab volta ao hangar"), [&] { return bHangar; }, 1 },
		{ EKeys::Enter, TEXT("Enter vai para a pista"), [&] { return !bHangar && bSolo; }, 1 },
		{ EKeys::B, TEXT("B solta o freio"), [&] { return !bEstac; }, 0 },
	};
	static bool bFalta = false; if (bFalta) { bFalta = false; const bool bOk = L[P].Certo(); Ruim += !bOk; UE_LOG(LogTemp, Display, TEXT("HZ tecla %s: %s"), L[P].Que, bOk ? TEXT("ok") : TEXT("FALHOU")); P++; }
	if (P >= UE_ARRAY_COUNT(L)) { UE_LOG(LogTemp, Display, TEXT("HZ teclas: %d falhas em %d"), Ruim, P); FPlatformMisc::RequestExit(false); return; }
	Al = Pil.Alt; Ru = Pil.Rumo; Ve = Pil.Vel; Cl = Visual->Clima; Vt = NivelVento; Vi = Visual->Qual; C->InputKey(FInputKeyEventArgs::CreateSimulated(L[P].K, IE_Pressed, 1)); Solta = L[P].K; bFalta = true; Prox += L[P].Espera;
}

/** Minimizar, maximizar e fechar, no lugar da barra branca do Windows. */
static TSharedRef<SWidget> BarraJanela()
{
	static const FSlateRoundedBoxBrush Quadro(FLinearColor::Transparent, 1.f, FLinearColor::White, 1.f); static const FSlateColorBrush Traco(FLinearColor::White), Claro(FLinearColor(1, 1, 1, .16f)), Aperta(FLinearColor(1, 1, 1, .28f)), Verm(FLinearColor(.80f, .03f, .02f)), Fundo(FLinearColor(.010f, .016f, .022f, .55f));
	static const FButtonStyle Comum = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(Claro).SetPressed(Aperta), Fecha = FButtonStyle(Comum).SetHovered(Verm).SetPressed(Verm);
	auto Botao = [](const FButtonStyle& E, const TCHAR* Nome, TSharedRef<SWidget> Icone, void (*Faz)(SWindow&)) { return SNew(SBox).WidthOverride(46).HeightOverride(34)[SNew(SButton).ButtonStyle(&E).IsFocusable(false).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(0).ToolTipText_Lambda([Nome] { return FText::FromString(Idioma::T(Nome)); }).OnClicked_Lambda([Faz] { if (auto J = GEngine->GameViewport ? GEngine->GameViewport->GetWindow() : nullptr) Faz(*J); return FReply::Handled(); })[Icone]]; };
	return SNew(SBox).HeightOverride(34).HAlign(HAlign_Right)[SNew(SBorder).BorderImage(&Fundo).Padding(0)[SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Botao(Comum, TEXT("Minimizar"), SNew(SBox).WidthOverride(11).HeightOverride(1)[SNew(SImage).Image(&Traco)], [](SWindow& J) { J.Minimize(); })]
		+ SHorizontalBox::Slot().AutoWidth()[Botao(Comum, TEXT("Maximizar ou restaurar"), SNew(SBox).WidthOverride(11).HeightOverride(11)[SNew(SImage).Image(&Quadro)], [](SWindow& J) { if (J.IsWindowMaximized()) J.Restore(); else J.Maximize(); })]
		+ SHorizontalBox::Slot().AutoWidth()[Botao(Fecha, TEXT("Fechar"), SNew(STextBlock).Text(FText::FromString(TEXT("\u00D7"))).Font(FCoreStyle::GetDefaultFontStyle("Regular", 17)).ColorAndOpacity(FLinearColor::White), [](SWindow& J) { J.RequestDestroyWindow(); })]]];
}

void AAviao::Tick(float Dt)
{
	Super::Tick(Dt);
	if (auto* C = Cast<APlayerController>(GetController()); C && GEngine->GameViewport) // janela sem a barra do Windows: arrastar e três botões aparecem junto com o cursor
		if (const bool bBarra = C->ShouldShowMouseCursor() && GEngine->GameViewport->GetWindow() && GEngine->GameViewport->GetWindow()->GetWindowMode() == EWindowMode::Windowed; bBarra != bComBarra) if (auto Camadas = GEngine->GameViewport->GetGameLayerManager()) { bComBarra = bBarra; Camadas->SetDefaultWindowTitleBarHeight(34); Camadas->SetWindowTitleBarState(BarraJanela(), EWindowTitleBarMode::Overlay, bBarra, false, bBarra); }
	if (Dt <= 0) return; if (static float Chega = 1; bEstreia && bHangar && Chega > 0 && (Chega -= Dt) <= 0) { Menu(true); Aba = 6; } /* o menu pausa tudo: antes disso a câmera ainda não está no lugar */ if (Atualiza::bAviso) { Atualiza::bAviso = false; Avisar(Atualiza::Parte > 100 ? FString::Printf(TEXT("Versão %s pronta: instale pelo menu (Esc)"), *Atualiza::Nova) : FString::Printf(TEXT("Versão %s disponível: baixe pelo menu (Esc)"), *Atualiza::Nova), 8); } static const bool bTeclas = FParse::Param(FCommandLine::Get(), TEXT("HzTeclas")); if (bTeclas) Teclas(); if (bMenu) { if (!bTeste) Comandos(Dt); if (bTeste) Teste(Dt); return; } /* em pausa: só o mar e as nuvens seguem */ Ventar(Dt);
	if (Bateu > 0) { Bateu -= Dt; if (Bateu <= 0) Repetir(); }
	else
	{
		if (bRobo) Robo(Dt); else if (bTeste) Teste(Dt); else Comandos(Dt); if (bMenu) return;
		if (Espera <= 0 && !bRobo) Erguer(); { static const float Mo = [] { float V = 0; FParse::Value(FCommandLine::Get(), TEXT("HzMorro="), V); return V; }(); if (Mo > 0 && GetWorld()->TimeSeconds > Mo) return EnsaioMorro(); }
		if (Espera > 0) { Espera = Mundo->Detalhe(GetActorLocation()) >= 12 ? 0 : Espera - Dt; if (Espera <= 0) Cobre(.8f); } else if (!bParado && !bHangar && !bRobo && Bateu <= 0) for (int32 N = Ritmo(); N > 0 && Bateu <= 0; N--) { const FVector A = GetActorLocation(); if (Pil.Modo) Pilotar(Dt); Simular(Dt); PassoDesafio(Dt, A); }
		if (Espera <= 0) DetEm = Mundo->Detalhe(GetActorLocation()); // o do lugar onde parou: se mudar até o próximo quadro, foi o terreno que mudou
		if (!F.Paira && !bSolo && !bHangar && !bTrem && !TremBaixado() && Altura < 150 && VSolo().Z < -1 && Vel.Size() < F.Vs * 1.8 && Aviso <= 0) Avisar(TEXT("Baixe o trem com G"), 1.5);
	}
	Animar(Dt);
	const float Fo = Bateu > 0 || bHangar || !bLigado ? 0 : float((bSolo ? .05 : .25) + .75 * Mot() + .8 * Pos), Tr = 1 + .05f * FMath::Sin(GetWorld()->TimeSeconds * 71) + .04f * FMath::Sin(GetWorld()->TimeSeconds * 113);
	for (int32 I = 0; I < Chama.Num(); I++) { const FVector2D W = RaioChama[I]; const double R = FMath::Sqrt(W.X * W.Y), K = W.X > W.Y * 1.2 ? .8 : 1; Chama[I]->SetRelativeScale3D(FVector(FMath::Max(.01, Fo * Tr * R * (K < 1 ? .65 : .45)), W.X * K, W.Y * K)); /* bocal retangular (Darkstar): feixe fino e comprido, sem tapar o bocal */ Luz[I]->SetIntensity(Fo * 60000 * R); }
	Gira = bHangar ? 0 : FMath::FInterpTo(Gira, !bLigado ? (F.Paira ? .5 : 0) : bSolo ? .35 + .65 * Motor : 1, Dt, 1.5); for (auto& X : Giros) { X.Ang = FMath::Fmod(X.Ang + FMath::DegreesToRadians(X.Vel * Gira * Dt), 2 * PI); const bool bRotor = X.Eixo.Z > .5; X.C->SetRelativeRotation((bRotor ? FQuat(FVector::RightVector, Cabo * .05) * FQuat(FVector::ForwardVector, -Asa * .05) : FQuat::Identity) * FQuat(X.Eixo, X.Ang)); } // o disco do rotor inclina com o manche
	Aviso = FMath::Max(0., Aviso - Dt); Mundo->Foco = GetActorLocation(); static const double Alc[] = { 1.3, 1.6, 2, 2.6 }; Mundo->Alcance = Alc[Qualidade];
	if (MatChama) MatChama->SetScalarParameterValue(TEXT("Forca"), RaioChama[0].X > RaioChama[0].Y * 1.2 ? Fo * .1f : Fo);
	{ static bool bViu = false; const bool bAu = Visual->Aurora > .3 && Visual->CeuAberto() && !bHangar && !bMenu; if (bAu && !bViu) Avisar(Mundo->LatLon(GetActorLocation()).X > 0 ? TEXT("Aurora boreal no céu") : TEXT("Aurora austral no céu"), 6); if (!bMenu) bViu = bAu || bViu && Visual->Aurora > .1; }
	{ const double Tl = GetWorld()->TimeSeconds; const bool bVe = bLuzes && Bateu <= 0 && !bHangar, bFr = bFarois && Bateu <= 0 && !bHangar && (TremBaixado() || Visual->LuzCasco > 0); for (const FLuzNav& X : Navs) X.C->SetVisibility(bVe && (X.Pisca == 0 || X.Pisca == 3 && bFr || X.Pisca == 1 && FMath::Fmod(Tl, 1.2) < .07 || X.Pisca == 2 && FMath::Fmod(Tl + .5, 1.1) < .16)); if (Farol) Farol->SetVisibility(bFr); for (int32 I = 0; I < LuzCasco.Num(); I++) { const bool bL = bVe && Visual->LuzCasco > 0; if (LuzCasco[I]->IsVisible() != bL) LuzCasco[I]->SetVisibility(bL); if (bL) LuzCasco[I]->SetIntensity(Visual->LuzCasco * FMath::Square(FMath::Max(1., LuzDist[I]))); } }
	Fumaca(Dt); Sons(Dt); Barreira(Dt); if (!Filmar()) Camera(Dt);
}

// -HzPouso: decola e pousa sozinho com cada aeronave, usando só os comandos do jogador. Acelerado 60 vezes; com -HzReal, uma só em tempo normal e com fotos.
void AAviao::Robo(double Dt)
{
	static const bool bReal = FParse::Param(FCommandLine::Get(), TEXT("HzReal")); T += Dt; if (T < 6) return; const FPista& Q = Pistas[0]; auto Tira = [&](int32 N) { if (bReal && Foto == N) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/f%d.png"), Foto++), true, false); };
	if (Fase < 0) { FString So; if (!bReal && FParse::Value(FCommandLine::Get(), TEXT("HzFrota="), So, false)) { TArray<FString> V; So.ParseIntoArray(V, TEXT(",")); Frota.RemoveAll([&](const FVaga& X) { return !V.Contains(X.Id); }); } if (!bReal) { Qual = 0; Montar(Frota[0].Id); } Fase = 0; TFase = 0; Comecar(0); }
	if (bReal) Quadros.Add(FApp::GetDeltaTime() * 1000);
	for (int32 K = 0; K < (bReal ? 1 : 60); K++)
	{
		const double H = bReal ? Dt : 1. / 60; TFase += H; const FVector P = GetActorLocation(), Rel = (P - Q.Ini) / 100; const double Ao = FVector::DotProduct(Rel, Q.Dir), La = FVector::DotProduct(Rel, FVector(-Q.Dir.Y, Q.Dir.X, 0)); const FVector V = VSolo(); const FRotator R = GetActorRotation(); // La > 0: à direita do eixo
		const double Erro = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(bSolo || V.Size2D() < 2 ? RumoSolo : V.Rotation().Yaw, Q.Dir.Rotation().Yaw)) - FMath::Clamp(La * .008, -.3, .3), Rl = Inclinacao(), Gama = FMath::Atan2(V.Z, V.Size2D()); FString Fim;
		if (bCopiloto) // o copiloto faz o voo inteiro, por qualquer uma das duas pontas da pista
		{
			if (!Fase) { Pousos = 0; Destino = 0; Copiloto(true); Maior = 0; } const int32 Vt = Pil.Voltas; if (Pil.Modo == 2) Pilotar(H); Maior = FMath::Max(Maior, Altura < 1e8 ? Altura : 0); if (Pousos) Fim = TEXT("ok"); else if (Vt > 3) Fim = TEXT("ARREMETEU DEMAIS"); Fase = 1;
		}
		else if (Fase == 0) // decolagem
		{
			if (!bReal && F.Tipo == TEXT("heli") && TFase <= H) // nariz para baixo tem de ganhar velocidade, solto tem de manter, para trás tem de frear
			{
				auto Voa = [&](double S, double Pu) { for (; S > 0; S -= H) Passo(H, Pu, 0, 0); return FVector::DotProduct(Vel, FRotator(0, GetActorRotation().Yaw, 0).Vector()); }; bSolo = false; Vel = FVector::ZeroVector; Motor = .5;
				const double V5 = Voa(5, -1), V60 = Voa(55, -1), Vs = Voa(10, 0), Vt = Voa(8, 1); const bool bVai = V5 > 10 && V60 > F.Vmax * .8 && Vs > V60 * .7 && Vt < Vs * .75; Ruins += !bVai;
				UE_LOG(LogTemp, Display, TEXT("HZ heli %s %s: 5 s %.0f km/h, 60 s %.0f, solto %.0f, puxando %.0f, maxima %.0f"), *F.Id, bVai ? TEXT("ok") : TEXT("FALHOU"), V5 * 3.6, V60 * 3.6, Vs * 3.6, Vt * 3.6, F.Vmax * 3.6); Comecar(0);
			}
			Leme = bSolo ? FMath::Clamp(Erro * 6, -1., 1.) : 0; Asa = bSolo ? 0 : FMath::Clamp((FMath::Clamp(Erro * 2.2, -.4, .4) - Rl) * 2.5, -1., 1.); if (FMath::Abs(Asa) < .035) Asa = 0; Cabo = 0;
			Motor = FMath::Min(1., Motor + H * .45); bFreio = false; if (F.Paira) Asa = Leme = 0; else if (bSolo) { Cabo = Rola > F.VRodar() ? .8 : 0; Usou = Ao; } else Cabo = Gama < .12 ? .25 : 0;
			if (TFase > 2) Tira(0); if (!bSolo && Altura > 1.5) Tira(1); if (!bSolo && Altura > FMath::Min(60., F.Teto * .06)) { Tira(2); UE_LOG(LogTemp, Display, TEXT("HZ decola %s ok, saiu do chao com %.0f m"), *F.Id, Usou); Fase = 1; TFase = 0; Comecar(1); continue; }
		}
		else { if (!bSolo && Altura < 60) Tira(3); if (bSolo) Tira(4); if (Final(H, Q, 1)) { Tira(5); Fim = TEXT("ok"); } }
		static const bool bSemTrem = FParse::Param(FCommandLine::Get(), TEXT("HzSemTrem")); if (bSemTrem && Fase && !bCopiloto) { bTrem = false; TremT = 0; } // tem de bater
		Simular(H); if (Bateu > 0) Fim = TEXT("BATEU"); else if (TFase > (bCopiloto ? 2400 : 150) || !Fase && TFase > 25 && Rola < 1 && bSolo) Fim = TEXT("DEMOROU"); if (Fim.IsEmpty()) continue; if (bCopiloto) UE_LOG(LogTemp, Display, TEXT("HZ copiloto %s: subiu a %.0f m, ponta %d, %d arremetidas"), *F.Id, Maior, Pil.Sent, Pil.Voltas);
		const bool bOk = Fim == TEXT("ok"); Ruins += !bOk; UE_LOG(LogTemp, Display, TEXT("HZ %s %s %s, parou em %.0f m, %.0f m do eixo, %.0f s"), Fase ? TEXT("pousa") : TEXT("decola"), *F.Id, *Fim, Ao, La, TFase); Bateu = 0;
		if (!Fase && !bOk) { Fase = 1; TFase = 0; Comecar(1); continue; }
		if (bReal || Qual + 1 >= Frota.Num()) { double S = 0; for (float X : Quadros) S += X; UE_LOG(LogTemp, Display, TEXT("HZ robo terminou: %d falhas em %d aeronaves, %.1f FPS"), Ruins, bReal ? 1 : Frota.Num(), S > 0 ? 1000 * Quadros.Num() / S : 0); Fase = 9; bRobo = false; bParado = true; if (!bReal) FPlatformMisc::RequestExit(false); T = 25; return; }
		Usou = 0; Montar(Frota[++Qual].Id); Fase = 0; TFase = 0; Comecar(0);
	}
}

// Roteiro fixo para comparar imagem e FPS: jogo.exe -HzTeste
void AAviao::Teste(float Dt)
{
	static double Chega = 0; if (Espera > 0) { Chega += Dt; return; } if (Chega > 0) { UE_LOG(LogTemp, Display, TEXT("HZ terreno em %.1f s, detalhe %d"), Chega, Mundo->Detalhe(GetActorLocation())); Chega = 0; }
	T += Dt; if (T > 6 && !bVarrer) Quadros.Add(FApp::GetDeltaTime() * 1000);
	static const bool bGira = FParse::Param(FCommandLine::Get(), TEXT("HzGira")); if (bGira && T > 8) // -HzGira: custo do quadro olhando para cada lado; o que está fora da vista não pode pesar
	{
		static int32 Lado = 0; static TArray<float> V; const double Ti = T - 8 - Lado * 6; if (Lado > 3) { FPlatformMisc::RequestExit(false); return; }
		Olhar = FVector2D(Lado * 90, 4); if (Ti > 1.5 && Ti < 5.5) V.Add(FApp::GetDeltaTime() * 1000); if (Ti > 5.5 && V.Num()) { double S = 0; for (float X : V) S += X; UE_LOG(LogTemp, Display, TEXT("HZ gira rumo %.0f: %.2f ms"), FMath::Fmod(InicioRot.Yaw + 450 + Lado * 90, 360.), S / V.Num()); V.Reset(); GEngine->Exec(GetWorld(), TEXT("ProfileGPU")); }
		if (Ti > 6) Lado++; return;
	}
	if (bHangar) // -HzHangar: seis aeronaves de tamanhos diferentes
	{
		static const TCHAR* Ver[] = { TEXT("c172"), TEXT("a380"), TEXT("darkstar"), TEXT("r44"), TEXT("f22"), TEXT("concorde") }; const int32 N = int32((T - 7) / 2.5); if (T < 7) return; if (N < 6 && N + 100 > Fase) { Fase = N + 100; const int32 I = Frota.IndexOfByPredicate([&](const FVaga& X) { return X.Id == Ver[N]; }); Trocar(I - Qual); Olhar = FVector2D(-48 + N * 14, 0); }
		if (N < 6 && Foto == N && FMath::Fmod(T - 7, 2.5) > 2) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/f%d.png"), Foto++), bEstreia, false); if (N >= 7) T = 1e6;
	}
	static const bool bAnima = FParse::Param(FCommandLine::Get(), TEXT("HzAnima")); if (bAnima) // -HzAnima com -HzEm: neutro, flaps, trem no meio do curso, curva, cabrada com leme, freios
	{
		const int32 N = T < 7 ? 0 : int32((T - 7) / 1.2); bParado = true; static const FVector2D Olha = [] { double L = -150, V = 12; FParse::Value(FCommandLine::Get(), TEXT("HzLado="), L); FParse::Value(FCommandLine::Get(), TEXT("HzAlto="), V); return FVector2D(L, V); }(); Olhar = Olha; Asa = N == 3 ? 1 : 0; Cabo = N == 4 ? 1 : 0; Leme = N == 4 ? 1 : 0; Flaps = FlapT = N == 1 && F.TemFlap ? 1 : 0; TremT = N == 1 ? 1 : N == 2 ? .5 : 0; bTrem = TremT > .4; bFreio = N == 5; SplT = N == 5; Varre = N == 5; Motor = .7;
		if (N < 6 && Foto == N && T - 7 - N * 1.2 > .8) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/f%d.png"), Foto++), true, false); if (N > 6) FPlatformMisc::RequestExit(false); return;
	}
	static const bool bPoses = FParse::Param(FCommandLine::Get(), TEXT("HzPoses")); if (bPoses) // -HzPoses com -HzEm: cada aeronave com tudo mexido de uma vez, uma foto por aeronave
	{
		const int32 N = T < 6 ? -1 : int32((T - 6) / 1.1); bParado = true; if (N < 0) return; if (N >= Frota.Num()) { FPlatformMisc::RequestExit(false); return; }
		if (F.Id != Frota[N].Id) Montar(Frota[N].Id); Olhar = ModoCam == 0 ? FVector2D(0, -5) : FVector2D(-152, -8); Asa = Leme = 1; Cabo = .7; Flaps = FlapT = F.TemFlap; TremT = .6; bTrem = true; bFreio = true; SplT = 1; Motor = .5;
		if (Foto == N && T - 6 - N * 1.1 > .8) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/p%02d.png"), Foto++), false, false); return;
	}
	static const TArray<FString> Cenas = [] { FString C; TArray<FString> R; FParse::Value(FCommandLine::Get(), TEXT("HzCenas="), C); C.ParseIntoArray(R, TEXT("/")); return R; }(); if (Cenas.Num()) // -HzCenas=clima:hora:metros:lado:alto[:variável=valor ou kelvins do casco]/... com -HzEm: uma foto de cada céu, sem reabrir o jogo
	{
		const int32 N = T < 6 ? -1 : int32((T - 6) / 4); if (N < 0) return; if (N >= Cenas.Num()) { FPlatformMisc::RequestExit(false); return; }
		TArray<FString> V; Cenas[N].ParseIntoArray(V, TEXT(":")); check(V.Num() > 4); if (Fase != N) { Fase = N; Quadros.Reset(); Visual->Escolher(0, FCString::Atoi(*V[0]), FCString::Atoi(*V[1])); FVector P = GetActorLocation(); P.Z = FCString::Atod(*V[2]) * 100; SetActorLocation(P); if (V.Num() > 5 && V[5].IsNumeric()) FixoK = FCString::Atod(*V[5]); else if (V.Num() > 5) GEngine->Exec(GetWorld(), *V[5].Replace(TEXT("="), TEXT(" "))); }
		Olhar = FVector2D(FCString::Atod(*V[3]), FCString::Atod(*V[4])); if (Foto == N && T - 10 - N * 4 > -.4) { double S = 0; for (int32 I = Quadros.Num() / 2; I < Quadros.Num(); I++) S += Quadros[I]; UE_LOG(LogTemp, Display, TEXT("HZ cena %02d %s: %.2f ms"), N, *Cenas[N], S / FMath::Max(1, Quadros.Num() - Quadros.Num() / 2)); FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/c%02d.png"), Foto++), false, false); }
		return;
	}
	int32 QualMenu = 0; if (FParse::Value(FCommandLine::Get(), TEXT("HzMenu="), QualMenu) && T > 6) // -HzMenu=0: uma foto de cada aba, depois mexe em todas as escolhas
	{
		if (!bMenu) Menu(true); const int32 N = int32((T - 6) / 1.5); Aba = FMath::Min(N, 7); if (N == 3) bTeclasControle = QualMenu > 0; if (Foto == N && N < 8 && T - 6 - N * 1.5 > 1.1) { Item = FMath::Min(1, Itens().Num() - 1); FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/f%d.png"), Foto++), true, false); }
		if (N > 7) { int32 K = 0; for (Aba = 0; Aba < 8; Aba++) for (int32 I = 0; I < Itens().Num(); I++) { const FItem X = Itens()[I]; for (int32 O = 0; O < X.Ops.Num(); O++) { Itens()[I].Muda(O); check(Itens()[I].Atual == O); K++; } if (X.Ops.Num()) Itens()[I].Muda(X.Atual); } UE_LOG(LogTemp, Display, TEXT("HZ menu ok, %d escolhas, som %s"), K, USom::Prova() ? TEXT("ok") : TEXT("RUIM")); FPlatformMisc::RequestExit(false); } return;
	}
	Asa = T > 8 && T < 8.5 ? .6 : T > 15 && T < 15.7 ? -.9 : 0; Motor = T > 12 ? 1 : .8;
	static const double Voo[] = { 7, 10.5, 14, 18, 24, 30 }, Pose[] = { 7, 7.6, 8.2, 8.8, 9.4, 10 }; const double* Hora = bParado ? Pose : Voo; static const float Demora = [] { float D = 0; FParse::Value(FCommandLine::Get(), TEXT("HzDemora="), D); return D; }(); // -HzDemora=s: espera a foto de satélite chegar pela rede
	if (!bVarrer && !bHangar && Foto < 6 && T > Hora[Foto] + Demora) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Teste/f%d.png"), Foto++), true, false);
	if (bVarrer && T > 7) // uma foto de cada aeronave
	{
		const double N = (T - 7) / 1.2; const int32 I = int32(N); if (I >= Frota.Num()) { FPlatformMisc::RequestExit(false); return; }
		if (I != Foto - 100) { Foto = 100 + I; Qual = I; const bool bOk = Montar(Frota[I].Id); Recomecar(); Olhar = ModoCam ? FVector2D(-140, 8) : FVector2D::ZeroVector; UE_LOG(LogTemp, Display, TEXT("HZ varre %s %d"), *Frota[I].Id, bOk); }
		else if (FMath::Frac(N) > .8) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Teste") / Frota[I].Id + TEXT(".png"), false, false); }
		return;
	}
	static float Fim = 32; static const bool bFim = FParse::Value(FCommandLine::Get(), TEXT("HzFim="), Fim); if (T > Fim)
	{
		Quadros.Sort(); double S = 0; for (float X : Quadros) S += X; const int32 N = Quadros.Num();
		UE_LOG(LogTemp, Display, TEXT("HZ media %.2f ms (%.1f FPS) | 1%% pior %.2f ms | quadros %d"), S / N, 1000 * N / S, Quadros[N * 99 / 100], N);
		UE_LOG(LogTemp, Display, TEXT("HZ flora %s"), *Mundo->Vegetacao(GetActorLocation()));
		const FVector P = GetActorLocation() / 100; UE_LOG(LogTemp, Display, TEXT("HZ fim em %.0f %.0f %.0f m | vento %.1f m/s (%.1f %.1f %.1f)"), P.X, P.Y, P.Z, VentoForca, Vento.X, Vento.Y, Vento.Z);
		FPlatformMisc::RequestExit(false);
	}
}

namespace { const TCHAR* const Abas[] = { TEXT("Voo"), TEXT("Clima e hora"), TEXT("Gráficos"), TEXT("Comandos"), TEXT("Opções"), TEXT("Aeronave"), TEXT("Desafios"), TEXT("Idioma") }; const TCHAR* const Ini = TEXT("Horizonte"); }

void AAviao::Menu(bool bAbre)
{
	bMenu = bAbre; Item = 0; auto* C = Cast<APlayerController>(GetController()); if (!C) return; C->SetShowMouseCursor(bAbre); C->FlushPressedKeys();
	if (bAbre) C->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock)); else { C->SetInputMode(FInputModeGameOnly()); Guardar(false); }
}

/** As palavras gravadas nos painéis da cabine, no idioma escolhido. */
void AAviao::Etiquetas()
{
	UTexture* X = LoadObject<UTexture>(nullptr, Idioma::Qual ? TEXT("/Game/TexAvioes/T_ChavesEn.T_ChavesEn") : TEXT("/Game/TexAvioes/T_Chaves.T_Chaves")); if (!X) { UE_LOG(LogTemp, Error, TEXT("HZ sem etiquetas da cabine")); return; }
	for (UStaticMeshComponent* C : { Cab.Get(), Manche.Get(), Manete.Get() }) if (C) for (int32 I = 0; I < C->GetNumMaterials(); I++) if (C->GetMaterialSlotNames()[I].ToString().StartsWith(TEXT("cabine"))) if (auto* M = C->CreateDynamicMaterialInstance(I)) M->SetTextureParameterValue(TEXT("TCha"), X); // devolve a mesma se já for dinâmica
}

TArray<AAviao::FItem> AAviao::Itens()
{
	TArray<FItem> L; const TArray<FString> SimNao = { TEXT("Não"), TEXT("Sim") }; auto Liga = [&](const TCHAR* N, bool& B) { L.Add({ N, SimNao, B, [&B](int32 O) { B = O > 0; } }); };
	auto Botao = [&](const FString& N, TFunction<void()> Fz, const FString& Nota = FString()) { L.Add({ N, {}, 0, [this, Fz](int32) { Menu(false); Fz(); }, Nota }); }; auto Escolha = [&](const TCHAR* N, TArray<FString> Ops, int32& V, bool bPesa = false) { L.Add({ N, Ops, V, [this, &V, bPesa](int32 O) { V = O; if (bPesa) Pesar(); } }); };
	// o que foi escolhido no mapa pode estar fora da lista curta: entra no fim dela
	auto Lugares = [&](const TCHAR* N, int32& V, bool bNenhum) { FItem X{ N, {}, 0, [this, &V, bNenhum](int32 O) { O -= bNenhum; if (O < DoMenu) V = O; } }; if (bNenhum) X.Ops.Add(TEXT("Nenhum")); for (int32 I = 0; I < DoMenu; I++) X.Ops.Add(Pistas[I].Nome); if (V >= DoMenu) X.Ops.Add(Pistas[V].Nome); X.Atual = FMath::Min(V, DoMenu) + bNenhum; L.Add(X); };
	if (Aba == 0)
	{
		Botao(TEXT("Continuar"), [] {}); Botao(bHangar ? TEXT("Voar") : TEXT("Recomeçar"), [this] { Repetir(); }); if (!bHangar) { Botao(Pil.Modo ? TEXT("Assumir o comando") : TEXT("Passar ao copiloto"), [this] { Copiloto(Pil.Modo == 0); }); Botao(TEXT("Voltar ao hangar"), [this] { Hangar(); }); }
		Escolha(TEXT("Começar"), { TEXT("Na pista"), TEXT("Na final"), TEXT("No ar") }, Comeco); if (Pistas.Num()) { Lugares(TEXT("Aeroporto de partida"), Pista, false); Lugares(TEXT("Destino"), Destino, true); }
		FItem Bz{ TEXT("Belezas naturais"), { TEXT("Escolher") }, Beleza + 1, [this](int32 O) { Beleza = O - 1; } }; for (const FBeleza& X : Mundo->Belezas) Bz.Ops.Add(X.Nome); L.Add(Bz); if (Mundo->Belezas.IsValidIndex(Beleza)) Botao(TEXT("Voar até lá"), [this] { Comeco = 2; if (Mundo->Belezas[Beleza].Nome.StartsWith(TEXT("Aurora"))) Escolhe(2, 8); /* de dia não há aurora */ Repetir(); });
		if (Atualiza::Nova.Len()) L.Add({ Atualiza::Parte < 0 ? FString::Printf(TEXT("Baixar versão %s (%s GB)"), *Atualiza::Nova, *FString::Printf(TEXT("%.1f"), Atualiza::Bytes / 1e9).Replace(TEXT("."), TEXT(","))) : Atualiza::Parte > 100 ? FString::Printf(TEXT("Instalar %s e reiniciar"), *Atualiza::Nova) : Atualiza::Parte == 100 ? FString::Printf(TEXT("Conferindo %s"), *Atualiza::Nova) : FString::Printf(TEXT("Baixando %s: %d%%"), *Atualiza::Nova, Atualiza::Parte), {}, 0, [this](int32) { if (Atualiza::Parte < 0) Atualiza::Baixa(); else if (Atualiza::Parte > 100 && Atualiza::Instala()) { Guardar(false); UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(GetController()), EQuitPreference::Quit, false); } } });
		L.Add({ TEXT("Sair do jogo"), {}, 0, [this](int32) { Guardar(false); UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(GetController()), EQuitPreference::Quit, false); } });
	}
	else if (Aba == 1)
	{
		L.Add({ TEXT("Tempo"), UVisuais::Nomes(1), Visual->Clima, [this](int32 O) { Escolhe(O, Visual->Hora); if (O) NivelVento = O == 5 ? 3 : O == 4 ? 2 : O == 6 ? 0 : 1; } });
		L.Add({ TEXT("Hora do dia"), UVisuais::Nomes(2), Visual->Hora, [this](int32 O) { Escolhe(Visual->Clima, O); } }); FItem V{ TEXT("Vento"), {}, NivelVento, [this](int32 O) { NivelVento = O; } }; for (const TCHAR* N : Ventos) V.Ops.Add(N); L.Add(V);
	}
	else if (Aba == 2)
	{
		L.Add({ TEXT("Qualidade gráfica"), { TEXT("Baixa"), TEXT("Média"), TEXT("Alta"), TEXT("Ultra") }, Qualidade, [this](int32 O) { Qualidade = O; Graficos(); } });
		L.Add({ TEXT("Pacote de efeitos visuais"), UVisuais::Nomes(0), Visual->Qual, [this](int32 O) { Visual->Escolher(O, Visual->Clima, Visual->Hora); } });
		L.Add({ TEXT("Nitidez"), { TEXT("Suave"), TEXT("Normal"), TEXT("Forte") }, Nitidez, [this](int32 O) { Nitidez = O; Graficos(); } });
		L.Add({ TEXT("Limite de quadros"), { TEXT("Livre"), TEXT("120"), TEXT("60"), TEXT("30") }, Limite, [this](int32 O) { Limite = O; Graficos(); } });
		if (!bTeste) if (auto* U = GEngine->GetGameUserSettings()) L.Add({ TEXT("Janela"), { TEXT("Tela cheia"), TEXT("Janela") }, U->GetFullscreenMode() == EWindowMode::Windowed ? 1 : 0, [U](int32 O) { const FIntPoint D = U->GetDesktopResolution(); U->SetFullscreenMode(O ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen); U->SetScreenResolution(O ? D * 3 / 4 : D); U->ApplyResolutionSettings(false); U->SaveSettings(); } });
		Liga(TEXT("Mostrar quadros por segundo"), bFps);
	}
	else if (Aba == 3) L.Add({ TEXT("Mostrar"), { TEXT("Teclado e mouse"), TEXT("Controle") }, bTeclasControle, [this](int32 O) { bTeclasControle = O > 0; } });
	else if (Aba == 4)
	{
		L.Add({ TEXT("Unidades"), { TEXT("Aviação (kt, ft)"), TEXT("Métricas (km/h, m)") }, bMetrico, [this](int32 O) { bMetrico = O > 0; } });
		FItem K{ TEXT("Câmera"), {}, ModoCam, [this](int32 O) { TrocaCam(O); Aviso = 0; } }; for (const TCHAR* N : Cameras) K.Ops.Add(N); L.Add(K); L.Add({ TEXT("Câmera de trás"), { TEXT("Acompanha a inclinação"), TEXT("Nivelada") }, bNivela, [this](int32 O) { bNivela = O > 0; } });
		Escolha(TEXT("Volume"), { TEXT("Mudo"), TEXT("Baixo"), TEXT("Médio"), TEXT("Alto"), TEXT("Máximo") }, Volume); Liga(TEXT("Avisos falados"), bVoz); Liga(TEXT("Vibração do controle"), bVibra); Liga(TEXT("Inverter o nariz (W sobe)"), bInverte); Liga(TEXT("Mostrar o painel de voo"), bPainel);
	}
	else if (Aba == 5)
	{
		FItem Pt{ TEXT("Pintura"), {}, Tinta, [this](int32 O) { Tinta = O; Pintar(); } }; for (const auto& X : Tintas) Pt.Ops.Add(X.Key); L.Add(Pt); L.Add({ TEXT("Acabamento"), { TEXT("De fábrica"), TEXT("Brilhante"), TEXT("Acetinado"), TEXT("Fosco"), TEXT("Metálico"), TEXT("Cromado") }, Acab, [this](int32 O) { Acab = O; Pintar(); } });
		Escolha(TEXT("Combustível"), { TEXT("10%"), TEXT("25%"), TEXT("60%"), TEXT("100%") }, Combustivel, true); Escolha(TEXT("Carga"), { TEXT("Vazia"), TEXT("Metade"), TEXT("Cheia") }, Carga, true); Escolha(TEXT("Força do motor"), { TEXT("80%"), TEXT("100%"), TEXT("125%"), TEXT("150%") }, Potencia, true);
		FItem S{ TEXT("Cor da fumaça"), {}, CorFumaca, [this](int32 O) { CorFumaca = O; } }; for (const auto& X : Fumos) S.Ops.Add(X.Key); L.Add(S);
	}
	else if (Aba == 7) L.Add({ TEXT("Idioma"), { TEXT("Português"), TEXT("English") }, Idioma::Qual, [this](int32 O) { Idioma::Qual = O; Etiquetas(); } });
	else for (int32 I = 0; I < Desafios().Num(); I++) { const FDesafio& X = Desafios()[I]; Botao(X.Nome, [this, I] { Desafiar(I); }, X.Sub); }
	return L;
}

void AAviao::ComandosMenu(APlayerController* C)
{
	auto Foi = [&](std::initializer_list<FKey> L) { for (const FKey& Kb : L) if (C->WasInputKeyJustPressed(Kb)) return true; return false; };
	if (Foi({ EKeys::Escape, EKeys::Gamepad_Special_Right, EKeys::Gamepad_FaceButton_Right })) return Menu(false);
	const int32 Tr = int32(Foi({ EKeys::E, EKeys::Tab, EKeys::Gamepad_RightShoulder })) - int32(Foi({ EKeys::Q, EKeys::Gamepad_LeftShoulder })); if (Tr) { Aba = (Aba + Tr + UE_ARRAY_COUNT(Abas)) % UE_ARRAY_COUNT(Abas); Item = 0; if (Aba == 3) bTeclasControle = bControle; return; }
	TArray<FItem> L = Itens(); Item = FMath::Clamp(Item, 0, L.Num() - 1);
	const int32 Dy = int32(Foi({ EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_LeftStick_Down })) - int32(Foi({ EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_LeftStick_Up })); if (Dy) Item = (Item + Dy + L.Num()) % L.Num();
	const int32 Dx = int32(Foi({ EKeys::Right, EKeys::D, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_LeftStick_Right })) - int32(Foi({ EKeys::Left, EKeys::A, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_LeftStick_Left })); const FItem& X = L[Item];
	if (X.Ops.Num() && Dx) X.Muda((X.Atual + Dx + X.Ops.Num()) % X.Ops.Num());
	if (Foi({ EKeys::Enter, EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom })) return X.Muda(X.Ops.Num() ? (X.Atual + 1) % X.Ops.Num() : 0);
	float Mx, My; if (!C->GetMousePosition(Mx, My)) return; static FVector2D Antes; const FVector2D M(Mx, My); const bool bMexeu = !M.Equals(Antes, 1), bClica = Foi({ EKeys::LeftMouseButton }); Antes = M; if (!bMexeu && !bClica) return;
	for (const FAlvo& A : Alvos) if (A.R.IsInside(M)) { if (A.Item < 0) { if (bClica) { Aba = A.Aba; Item = 0; } return; } if (!L.IsValidIndex(A.Item)) return; Item = A.Item; if (bClica && (A.Op >= 0 || !L[Item].Ops.Num())) L[Item].Muda(FMath::Max(0, A.Op)); return; }
}

void AAviao::Graficos()
{
	// baixa, média, alta (a de sempre), ultra
	static const struct { const TCHAR* N; float V[4]; } Lista[] = { { TEXT("r.ScreenPercentage"), { 58, 70, 85, 100 } }, { TEXT("r.Nanite.DicingRate"), { 12, 7, 4, 3 } }, { TEXT("r.Nanite.MaxPixelsPerEdge"), { 2.5f, 1.5f, 1, 1 } }, { TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), { 1, .25f, -.5f, -1 } }, { TEXT("r.Streaming.PoolSize"), { 1500, 2200, 3000, 3600 } }, { TEXT("r.MaxAnisotropy"), { 2, 4, 8, 16 } } }; if (auto* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Tonemapper.Sharpen"))) V->Set(Nitidez * .6f, ECVF_SetByConsole);
	for (const auto& X : Lista) if (auto* V = IConsoleManager::Get().FindConsoleVariable(X.N)) V->Set(X.V[Qualidade], ECVF_SetByConsole); else UE_LOG(LogTemp, Error, TEXT("HZ sem %s"), X.N);
	static const float Q[] = { 0, 120, 60, 30 }; if (auto* V = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"))) V->Set(Q[Limite], ECVF_SetByConsole);
	static const float Al[] = { .45f, .7f, 1, 1.5f }; for (TObjectIterator<ABosque> I; I; ++I) if (I->GetWorld() == GetWorld()) for (int32 K : { 6, 7, 13 }) I->Grupos[K]->SetCullDistances(0, int32((K == 7 ? 130000 : 220000) * Al[Qualidade])); // arbustos e capim
}

void AAviao::Guardar(bool bLer)
{
	if (bTeste || bParado || FParse::Param(FCommandLine::Get(), TEXT("HzTeclas"))) return; int32 V = Visual->Qual, C = Visual->Clima, H = Visual->Hora; auto N = [&](const TCHAR* K, int32& X, int32 Max) { if (bLer) { GConfig->GetInt(Ini, K, X, GGameUserSettingsIni); X = FMath::Clamp(X, 0, Max); } else GConfig->SetInt(Ini, K, X, GGameUserSettingsIni); }; auto B = [&](const TCHAR* K, bool& X) { int32 I = X; N(K, I, 1); X = I > 0; };
	N(TEXT("Visual"), V, UVisuais::Nomes(0).Num() - 1); N(TEXT("Clima"), C, UVisuais::Nomes(1).Num() - 1); N(TEXT("Hora"), H, UVisuais::Nomes(2).Num() - 1); N(TEXT("Vento"), NivelVento, 3); N(TEXT("Qualidade"), Qualidade, 3); N(TEXT("Limite"), Limite, 3); N(TEXT("Cam"), ModoCam, 5); N(TEXT("Volume"), Volume, 4); N(TEXT("Nitidez"), Nitidez, 2); N(TEXT("Fumaca"), CorFumaca, UE_ARRAY_COUNT(Fumos) - 1); N(TEXT("Tinta"), Tinta, UE_ARRAY_COUNT(Tintas) - 1); N(TEXT("Acabamento"), Acab, 5); B(TEXT("Nivela"), bNivela); B(TEXT("Voz"), bVoz); B(TEXT("Vibra"), bVibra); if (Des.Qual < 0) { N(TEXT("Combustivel"), Combustivel, 3); N(TEXT("Carga"), Carga, 2); N(TEXT("Potencia"), Potencia, 3); } for (const FDesafio& X : Desafios()) N(*(TEXT("Nota_") + X.Id), Notas.FindOrAdd(X.Id), 3); N(TEXT("Idioma"), Idioma::Qual, 1); B(TEXT("Metrico"), bMetrico); B(TEXT("Inverte"), bInverte); B(TEXT("Fps"), bFps); B(TEXT("Painel"), bPainel);
	if (bLer) return Visual->Escolher(V, C, H); GConfig->Flush(false, GGameUserSettingsIni);
}

AHorizonteModo::AHorizonteModo() { DefaultPawnClass = AAviao::StaticClass(); HUDClass = APainel::StaticClass(); }

namespace
{
	FSlateFontInfo Letra(float Px, const TCHAR* Peso = TEXT("Regular")) { static UFont* F = [] { UFont* X = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto")); if (X) X->AddToRoot(); return X; }(); return FSlateFontInfo(F, Px * .75f, Peso); }
	float Mede(const FString& S, const FSlateFontInfo& L) { return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Idioma::T(S), L).X; }
	void Escreve(UCanvas* C, const FString& S, const FSlateFontInfo& L, FLinearColor Cor, float X, float Y) { FCanvasTextItem I(FVector2D(X, Y), FText::FromString(Idioma::T(S)), L, Cor); I.EnableShadow(FLinearColor(0, 0, 0, .45f * Cor.A)); C->DrawItem(I); }
	void Faixa(UCanvas* C, FLinearColor Cor, float X, float Y, float L, float A) { FCanvasTileItem I(FVector2D(X, Y), FVector2D(L, A), Cor); I.BlendMode = SE_BLEND_Translucent; C->DrawItem(I); }
	FString Dec(double V, const TCHAR* U, int32 Casas = 1) { return FString::Printf(TEXT("%.*f %s"), Casas, V, U).Replace(TEXT("."), TEXT(",")); }
	FString Milhar(double V) { FString S = FString::FromInt(FMath::RoundToInt(V)); for (int32 I = S.Len() - 3; I > 0; I -= 3) S.InsertAt(I, TEXT(".")); return S; }
	const FLinearColor Branco(1, 1, 1), Fraco(1, 1, 1, .62f), Ambar(1, .62f, .16f);
}

void APainel::DesenhaHangar(const AAviao* A)
{
	const float E = Canvas->SizeY / 1080.f, X0 = 64 * E; const FFicha& F = A->F; auto Pt = [&](float V) { return FMath::FloorToFloat(V * E); }; // em pontos inteiros: sobra de meio ponto vira risca
	for (int32 I = 0; I < 96; I++) Faixa(Canvas, FLinearColor(0, 0, 0, .68f * FMath::Square(1 - I / 96.f)), Pt(I * 9), 0, Pt(I * 9 + 9) - Pt(I * 9), Canvas->SizeY); for (int32 I = 0; I < 48; I++) Faixa(Canvas, FLinearColor(0, 0, 0, .5f * FMath::Square(I / 48.f)), 0, Pt(856 + I * 5), Canvas->SizeX, Pt(861 + I * 5) - Pt(856 + I * 5));
	float Y = 64 * E; for (const auto& K : Categorias) { const bool bEsta = K.Key == F.Cat; if (bEsta) Faixa(Canvas, Ambar, X0, Y + 5 * E, 4 * E, 24 * E); Escreve(Canvas, K.Value, Letra(22 * E, bEsta ? TEXT("Bold") : TEXT("Regular")), bEsta ? Branco : Fraco, X0 + 18 * E, Y); Y += 36 * E; }
	Y = 380 * E; float Px = 62 * E; while (Px > 30 * E && Mede(F.Nome, Letra(Px, TEXT("Bold"))) > 640 * E) Px -= 2 * E; Escreve(Canvas, F.Nome, Letra(Px, TEXT("Bold")), Branco, X0, Y); Y += Px * 1.25f + 4 * E;
	Escreve(Canvas, F.Era, Letra(22 * E), Ambar, X0, Y); Y += 44 * E;
	TArray<FString> Pal; Idioma::T(F.Desc).ParseIntoArray(Pal, TEXT(" ")); FString Linha; const FSlateFontInfo Ld = Letra(23 * E); for (const FString& P : Pal) { const FString N = Linha.IsEmpty() ? P : Linha + TEXT(" ") + P; if (Mede(N, Ld) > 540 * E) { Escreve(Canvas, Linha, Ld, Branco, X0, Y); Y += 32 * E; Linha = P; } else Linha = N; } Escreve(Canvas, Linha, Ld, Branco, X0, Y); Y += 56 * E;
	const TPair<FString, FString> L[] = { { TEXT("Cruzeiro"), FString::Printf(TEXT("%s kt   %s km/h"), *Milhar(F.Cruzeiro), *Milhar(F.Cruzeiro * 1.852)) }, { TEXT("Teto"), FString::Printf(TEXT("%s ft"), *Milhar(F.Teto)) }, { TEXT("Envergadura"), Dec(F.Largura, TEXT("m")) }, { TEXT("Comprimento"), Dec(F.Tamanho, TEXT("m")) }, { TEXT("Peso"), FString::Printf(TEXT("%s kg"), *Milhar(F.Massa)) }, { TEXT("Sai do chão"), F.Paira ? FString(TEXT("na vertical")) : FString::Printf(TEXT("%.0f kt"), F.VRodar() / Nos) } };
	for (const auto& P : L) { if (F.Paira && P.Key == TEXT("Envergadura")) continue; Escreve(Canvas, P.Key, Letra(21 * E), Fraco, X0, Y); Escreve(Canvas, P.Value, Letra(21 * E, TEXT("Bold")), Branco, X0 + 190 * E, Y); Y += 33 * E; }
	const int32 N = A->Frota.Num(), Q = A->Qual; int32 De = 0, Em = 0; for (int32 I = 0; I < N; I++) if (A->Frota[I].Cat == F.Cat) { De++; if (I <= Q) Em++; }
	Y = Canvas->SizeY - 146 * E; Escreve(Canvas, FString::Printf(TEXT("%d de %d    antes: %s    depois: %s"), Em, De, *A->Frota[(Q + N - 1) % N].Nome, *A->Frota[(Q + 1) % N].Nome), Letra(20 * E), Fraco, X0, Y);
	const TPair<FString, FString> K1[] = { { TEXT("Setas"), TEXT("trocar") }, { TEXT("Enter"), TEXT("decolar") }, { TEXT("L"), TEXT("pousar") }, { TEXT("Espaço"), TEXT("já voando") }, { TEXT("T"), TEXT("visual") }, { TEXT("Mouse"), TEXT("girar") }, { TEXT("Esc"), TEXT("menu") } }, K2[] = { { TEXT("Direcional"), TEXT("trocar") }, { TEXT("A"), TEXT("decolar") }, { TEXT("X"), TEXT("pousar") }, { TEXT("Y"), TEXT("já voando") }, { TEXT("RB"), TEXT("visual") }, { TEXT("Analógico direito"), TEXT("girar") }, { TEXT("Start"), TEXT("menu") } };
	float X = X0; Y += 48 * E; for (int32 I = 0; I < 7; I++) { const auto& P = A->bControle ? K2[I] : K1[I]; const FSlateFontInfo B = Letra(21 * E, TEXT("Bold")), R = Letra(21 * E); const float La = Mede(P.Key, B) + 20 * E; Faixa(Canvas, I == 1 ? Ambar : FLinearColor(1, 1, 1, .16f), X, Y - 4 * E, La, 34 * E); FCanvasTextItem It(FVector2D(X + 10 * E, Y), FText::FromString(Idioma::T(P.Key)), B, I == 1 ? FLinearColor(.02f, .015f, .01f) : Branco); Canvas->DrawItem(It); Escreve(Canvas, P.Value, R, Branco, X + La + 9 * E, Y); X += La + Mede(P.Value, R) + 38 * E; }
}

namespace
{
	using FPts = TArray<FVector2D>;
	const FLinearColor Vidro(.012f, .022f, .030f, .72f), Verde(.22f, .85f, .42f), Alerta(.95f, .13f, .09f);
	/** Polígono convexo com a borda suavizada em um ponto; com textura, Uv diz de onde ela vem. */
	void Forma(UCanvas* C, const FPts& P, FLinearColor Cor, const FTexture* Tex = nullptr, TFunctionRef<FVector2D(FVector2D)> Uv = [](FVector2D) { return FVector2D::ZeroVector; })
	{
		const int32 N = P.Num(); if (N < 3) return; FVector2D M(0, 0); for (const FVector2D& Q : P) M += Q / N; FPts D, F; D.SetNum(N); F.SetNum(N);
		double Area = 0; for (int32 I = 0; I < N; I++) Area += FVector2D::CrossProduct(P[I] - M, P[(I + 1) % N] - M); const double Lado = Area > 0 ? .5 : -.5;
		for (int32 I = 0; I < N; I++) { const FVector2D A = (P[I] - P[(I + N - 1) % N]).GetSafeNormal(), B = (P[(I + 1) % N] - P[I]).GetSafeNormal(); FVector2D V(A.Y + B.Y, -A.X - B.X); V = V.GetSafeNormal() * Lado / FMath::Max(.4, FMath::Sqrt((1 + FVector2D::DotProduct(A, B)) / 2)); F[I] = P[I] + V; D[I] = P[I] - V; }
		FLinearColor Nada = Cor; Nada.A = 0; TArray<FCanvasUVTri> T; auto Tri = [&](FVector2D A, FLinearColor Ca, FVector2D B, FLinearColor Cb, FVector2D Q, FLinearColor Cq) { FCanvasUVTri U; U.V0_Pos = A; U.V1_Pos = B; U.V2_Pos = Q; U.V0_UV = Uv(A); U.V1_UV = Uv(B); U.V2_UV = Uv(Q); U.V0_Color = Ca; U.V1_Color = Cb; U.V2_Color = Cq; T.Add(U); };
		for (int32 I = 0; I < N; I++) { const int32 K = (I + 1) % N; Tri(M, Cor, D[I], Cor, D[K], Cor); Tri(D[I], Cor, F[I], Nada, F[K], Nada); Tri(D[I], Cor, F[K], Nada, D[K], Cor); }
		FCanvasTriangleItem It(T, Tex ? Tex : GWhiteTexture); It.BlendMode = SE_BLEND_Translucent; C->DrawItem(It);
	}
	void Traco(UCanvas* C, FVector2D A, FVector2D B, float W, FLinearColor Cor) { FVector2D D = (B - A).GetSafeNormal() * W * .5; D = FVector2D(-D.Y, D.X); Forma(C, { A + D, B + D, B - D, A - D }, Cor); }
	FPts Placa(float X, float Y, float L, float A, float R) { FPts P; for (int32 I = 0; I < 36; I++) { const int32 K = I / 9; const double T = (I % 9 / 8. + K) * PI / 2; P.Add(FVector2D(K == 1 || K == 2 ? X + R : X + L - R, K < 2 ? Y + A - R : Y + R) + FVector2D(FMath::Cos(T), FMath::Sin(T)) * R); } return P; }
	/** A parte do polígono do lado para onde N aponta a partir de O. */
	FPts Corta(const FPts& P, FVector2D O, FVector2D N) { FPts R; for (int32 I = 0; I < P.Num(); I++) { const FVector2D A = P[I], B = P[(I + 1) % P.Num()]; const double a = FVector2D::DotProduct(A - O, N), b = FVector2D::DotProduct(B - O, N); if (a >= 0) R.Add(A); if (a * b < 0) R.Add(A + (B - A) * a / (a - b)); } return R; }
	/** Al: 0 começa em X, .5 centrado, 1 termina em X. Y é o meio da letra. */
	void Rotulo(UCanvas* C, const FString& S, float Px, FLinearColor Cor, float X, float Y, float Al = .5f, bool bForte = false) { const FSlateFontInfo L = Letra(Px, bForte ? TEXT("Bold") : TEXT("Regular")); Escreve(C, S, L, Cor, FMath::RoundToFloat(X - Mede(S, L) * Al), FMath::RoundToFloat(Y - Px * .59f)); }
	FLinearColor Com(FLinearColor C, float A) { C.A *= A; return C; }
}

// O mesmo instrumento do jogo antigo: horizonte, fitas de velocidade e altitude, rumo, vetor de voo, subida e avisos
void APainel::Instrumento(const AAviao* A, float E, float X0, float Y0, float H)
{
	UCanvas* C = Canvas; const float L = 330 * E, Tw = 62 * E, Cx = X0 + L / 2, Cy = Y0 + H * .45f, Hy = Y0 + H - 38 * E, Ppd = H / 46;
	const FRotator Ro3 = A->GetActorRotation(); const double Alt = A->GetActorLocation().Z / 100, Ar = A->bSolo ? A->Rola : A->Vel.Size() * FMath::Sqrt(Ro(Alt) / 1.225), Kt = Ar / Nos, Uk = A->bMetrico ? 3.6 : 1 / Nos, Ua = A->bMetrico ? 1 : 1 / .3048, Chao = A->Altura / .3048, Rumo = FMath::Fmod(Ro3.Yaw + 90 + 720, 360.); /* X é leste */ const FVector V = A->VSolo(); const double Sobe = A->bSolo ? 0 : V.Z * 196.85;
	const double Rl = FMath::DegreesToRadians(-Ro3.Roll), Co = FMath::Cos(Rl), Se = FMath::Sin(Rl); auto Gir = [&](double X, double Y) { return FVector2D(Cx + X * Co - Y * Se, Cy + X * Se + Y * Co); };
	const FPts Moldura = Placa(X0, Y0, L, H, 14 * E); const FVector2D Baixo(-Se, Co); const double Ph = Ro3.Pitch * Ppd;
	Forma(C, Moldura, FLinearColor(.030f, .135f, .300f, .90f)); for (int32 I = 12; I > 0; I--) Forma(C, Corta(Moldura, Gir(0, Ph - I * 11 * E), Baixo), FLinearColor(.16f, .40f, .60f, .055f)); /* clareia perto do horizonte */ Forma(C, Corta(Moldura, Gir(0, Ph), Baixo), FLinearColor(.105f, .058f, .028f, .95f)); for (int32 I = 1; I < 11; I++) Forma(C, Corta(Moldura, Gir(0, Ph + I * 11 * E), Baixo), FLinearColor(.02f, .010f, .006f, .09f));
	{ const FPts B = Corta(Corta(Moldura, Gir(0, Ph - .8 * E), Baixo), Gir(0, Ph + .8 * E), -Baixo); if (B.Num() > 2) Forma(C, B, Com(Branco, .95f)); }
	for (int32 G5 = -90; G5 <= 90; G5 += 5) { const double Y = Ph - G5 * Ppd; if (!G5 || FMath::Abs(Y) > H * .27) continue; const float W = (G5 % 10 ? 13 : 30) * E, Al = FMath::Clamp((H * .27 - FMath::Abs(Y)) / (16 * E), 0., .9); Traco(C, Gir(-W, Y), Gir(W, Y), 1.4f * E, Com(Branco, Al)); if (G5 % 10 == 0) for (int32 S : { -1, 1 }) { const FVector2D P = Gir(S * (W + 13 * E), Y); Rotulo(C, FString::FromInt(FMath::Abs(G5)), 12 * E, Com(Branco, Al), P.X, P.Y); } }
	const float R = H * .36f; for (int32 G5 : { -60, -45, -30, -20, -10, 0, 10, 20, 30, 45, 60 }) { const FVector2D D(FMath::Sin(FMath::DegreesToRadians(double(G5))), -FMath::Cos(FMath::DegreesToRadians(double(G5)))); if (FMath::Abs(D.X) * (R + 9 * E) < L / 2 - Tw - 3 * E) Traco(C, FVector2D(Cx, Cy) + D * R, FVector2D(Cx, Cy) + D * (R + (G5 % 30 ? 5 : 9) * E), 1.5f * E, Com(Branco, .8f)); }
	{ const double Q = FMath::DegreesToRadians(FMath::Clamp(-Ro3.Roll, -40., 40.)); const FVector2D D(FMath::Sin(Q), -FMath::Cos(Q)), N(-D.Y, D.X), O(Cx, Cy); Forma(C, { O + D * (R - 1.5 * E), O + D * (R - 11 * E) + N * 6 * E, O + D * (R - 11 * E) - N * 6 * E }, Ambar); }
	// fitas: os números somem aos poucos nas pontas
	auto Fita = [&](bool bDir, double Val, int32 Passo, int32 Num, double Cabe, TArrayView<const TTuple<double, double, FLinearColor>> Zonas)
	{
		const float X = bDir ? X0 + L - Tw : X0, Bo = bDir ? X : X + Tw, S = bDir ? 1 : -1, Me = Cy - Y0, Px = 2 * Me / Cabe; const FPts Fundo = Corta(Corta(Moldura, FVector2D(Bo, Cy), FVector2D(S, 0)), FVector2D(Cx, Hy), FVector2D(0, -1)); Forma(C, Fundo, FLinearColor(.008f, .015f, .021f, .74f)); const float Fim = Hy - Cy;
		auto Al = [&](double Dy) { return float(FMath::Clamp((Dy < 0 ? Me - 6 * E + Dy : Fim - 4 * E - Dy) / (22 * E), 0., 1.)); };
		for (const auto& Z : Zonas) { const float Ya = FMath::Clamp(float(Cy - (Z.Get<1>() - Val) * Px), Y0 + 14 * E, Hy), Yb = FMath::Clamp(float(Cy - (Z.Get<0>() - Val) * Px), Y0 + 14 * E, Hy); if (Yb - Ya > 1) Faixa(C, Z.Get<2>(), bDir ? Bo : Bo - 3 * E, Ya, 3 * E, Yb - Ya); }
		for (int32 Q = FMath::FloorToInt((Val - Cabe / 2) / Passo) * Passo; Q <= Val + Cabe / 2 + Passo; Q += Passo) { const double Dy = -(Q - Val) * Px; const float T = Al(Dy); if (T <= 0 || Q < 0 && !bDir) continue; const bool bNum = Q % Num == 0; Traco(C, FVector2D(Bo + S * 4 * E, Cy + Dy), FVector2D(Bo + S * (bNum ? 11 : 8) * E, Cy + Dy), 1.2f * E, Com(Fraco, T)); if (bNum && FMath::Abs(Dy) > 20 * E) Rotulo(C, FString::FromInt(Q), 13 * E, Com(Fraco, T), Bo + S * 15 * E, Cy + Dy, bDir ? 0 : 1); }
		const float Xa = bDir ? Bo + 4 * E : X, Xb = Xa + Tw - 4 * E; Forma(C, Placa(Xa, Cy - 15 * E, Xb - Xa, 30 * E, 6 * E), FLinearColor(.004f, .008f, .011f, .96f)); const float Pt = bDir ? Xa : Xb; Forma(C, { FVector2D(Pt - S * 5 * E, Cy), FVector2D(Pt + S * .5 * E, Cy - 5 * E), FVector2D(Pt + S * .5 * E, Cy + 5 * E) }, Ambar);
		const FString N = Milhar(Val); Rotulo(C, N, (N.Len() > 6 ? 13 : N.Len() > 4 ? 15.5f : 19) * E, Branco, (Xa + Xb) / 2, Cy, .5f, true);
	};
	const double Es = A->F.Paira ? 0 : A->VsAgora() * Uk, Mx = A->F.Vmax * Uk; const TTuple<double, double, FLinearColor> Zonas[] = { { 0., Es, Alerta }, { Es, Es * 1.12, Ambar }, { Mx, Mx * 2, Alerta } };
	if (A->bMetrico) { Fita(false, Ar * Uk, 20, 40, 170, Zonas); Fita(true, Alt, 50, 100, 300, {}); } else { Fita(false, Kt, 10, 20, 90, Zonas); Fita(true, Alt * Ua, 100, 200, 900, {}); }
	// avião e para onde ele vai de verdade
	for (int32 S : { -1, 1 }) { Traco(C, FVector2D(Cx + S * 20 * E, Cy), FVector2D(Cx + S * 52 * E, Cy), 3.4f * E, Ambar); Traco(C, FVector2D(Cx + S * 21.5 * E, Cy), FVector2D(Cx + S * 21.5 * E, Cy + 9 * E), 3.4f * E, Ambar); } Forma(C, Placa(Cx - 2.5f * E, Cy - 2.5f * E, 5 * E, 5 * E, 2.4f * E), Ambar);
	if (Kt > 20 && !A->bSolo) { const double Gama = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(V.Z / FMath::Max(1., V.Size()), -1., 1.))); const FVector2D O(Cx, Cy - FMath::Clamp(Gama - Ro3.Pitch, -14., 14.) * Ppd); for (int32 I = 0; I < 14; I++) { const double a = I * PI / 7, b = a + PI / 7; Traco(C, O + FVector2D(FMath::Cos(a), FMath::Sin(a)) * 5.5 * E, O + FVector2D(FMath::Cos(b), FMath::Sin(b)) * 5.5 * E, 1.6f * E, Verde); } for (const FVector2D D : { FVector2D(-1, 0), FVector2D(1, 0), FVector2D(0, -1) }) Traco(C, O + D * 5.5 * E, O + D * 12 * E, 1.6f * E, Verde); }
	{ const float Vy = FMath::Clamp(Sobe / 3000, -1., 1.) * H * .3f, Xs = X0 + L - 4 * E; if (FMath::Abs(Vy) > 1) Faixa(C, Verde, Xs, Vy > 0 ? Cy - Vy : Cy, 4 * E, FMath::Abs(Vy)); }
	// rumo
	Forma(C, Corta(Moldura, FVector2D(Cx, Hy), FVector2D(0, 1)), FLinearColor(.008f, .015f, .021f, .88f)); const float Me = L / 2 - Tw, Pg = Me / 35;
	for (int32 G5 = FMath::CeilToInt((Rumo - 35) / 5) * 5; G5 <= Rumo + 35; G5 += 5) { const float Dx = (G5 - Rumo) * Pg, Al = FMath::Clamp((Me - FMath::Abs(Dx)) / (16 * E), 0.f, 1.f); Traco(C, FVector2D(Cx + Dx, Hy + 2 * E), FVector2D(Cx + Dx, Hy + (G5 % 10 ? 6 : 9) * E), 1.2f * E, Com(Fraco, Al)); if (G5 % 10 == 0) { const int32 Q = (G5 + 720) % 360; const bool bCardeal = Q % 90 == 0; static const TCHAR* Nome[2][4] = { { TEXT("N"), TEXT("L"), TEXT("S"), TEXT("O") }, { TEXT("N"), TEXT("E"), TEXT("S"), TEXT("W") } }; Rotulo(C, bCardeal ? FString(Nome[Idioma::Qual][Q / 90]) : FString::FromInt(Q / 10), (bCardeal ? 15 : 13) * E, Com(bCardeal ? Branco : Fraco, Al), Cx + Dx, Hy + 21 * E, .5f, bCardeal); } }
	Forma(C, { FVector2D(Cx, Hy + 3 * E), FVector2D(Cx - 6 * E, Hy - 6 * E), FVector2D(Cx + 6 * E, Hy - 6 * E) }, Ambar);
	Rotulo(C, A->Mach > .4 ? TEXT("M ") + Dec(A->Mach, TEXT(""), 2) : FString(A->bMetrico ? TEXT("km/h") : TEXT("kt")), 13 * E, Fraco, X0 + Tw / 2, Hy + 19 * E); Rotulo(C, A->bMetrico ? TEXT("m") : TEXT("ft"), 13 * E, Fraco, X0 + L - Tw / 2, Hy + 19 * E);
	if (Chao < 2500 && !A->bSolo) Rotulo(C, FString::FromInt(FMath::Max(0, FMath::RoundToInt(Chao * .3048 * Ua))), 18 * E, Chao < 200 ? Ambar : Branco, Cx, Hy - 24 * E, .5f, true);
	const TCHAR* Av = A->Alarme();
	if (*Av) { Forma(C, Placa(Cx - 58 * E, Cy - H * .25f, 116 * E, 25 * E, 6 * E), Alerta); Rotulo(C, Av, 15 * E, Branco, Cx, Cy - H * .25f + 12.5f * E, .5f, true); }
}

// faixa no centro, embaixo
void APainel::Estado(const AAviao* A, float E)
{
	TArray<TTuple<FString, FString, bool>> L; const FFicha& F = A->F; const bool bPos = A->Pos > .05;
	L.Emplace(F.Paira ? TEXT("Coletivo") : TEXT("Potência"), !A->bLigado ? FString(TEXT("cortada")) : bPos ? FString(TEXT("pós-combustor")) : FString::Printf(TEXT("%.0f%%"), A->Motor * 100), bPos); L.Emplace(TEXT("Trem"), F.TremFixo ? TEXT("fixo") : A->TremT > .99 ? TEXT("baixado") : A->TremT < .01 ? TEXT("recolhido") : TEXT("em curso"), !F.TremFixo && A->TremT > .01 && A->TremT < .99); if (F.TemFlap) L.Emplace(TEXT("Flaps"), FString::Printf(TEXT("%.0f%%"), A->FlapT * 100), FMath::Abs(A->Flaps - A->FlapT) > .01);
	L.Emplace(TEXT("Vento"), FString::Printf(TEXT("%03.0f°  %.0f kt"), FMath::Fmod(FMath::RadiansToDegrees(FMath::Atan2(-A->Vento.Y, -A->Vento.X)) + 90 + 360, 360.), A->Vento.Size2D() / Nos), false); /* de onde vem */ L.Emplace(TEXT("Força G"), Dec(A->Nz, TEXT("")).TrimEnd(), FMath::Abs(A->Nz) > 4); if (A->bReverso) L.Emplace(TEXT("Reverso"), TEXT("aberto"), true); else if (A->bFreio || A->bAero) L.Emplace(TEXT("Freio"), !A->bFreio ? TEXT("aerodinâmico") : A->bEstac && A->bSolo ? TEXT("travado") : TEXT("ligado"), true);
	const FSlateFontInfo R = Letra(17 * E), B = Letra(17 * E, TEXT("Bold")); const float Vao = 26 * E; float La = -Vao; for (const auto& I : L) La += Mede(I.Get<0>(), R) + 7 * E + Mede(I.Get<1>(), B) + Vao;
	const bool bCab = A->ModoCam == 0 && A->Cab; /* dentro da cabine ela sobe, para não tapar os instrumentos */ const float A2 = 40 * E, Y = bCab ? 14 * E : Canvas->SizeY - 28 * E - A2, Y2 = bCab ? 156 * E : Y - 46 * E; float X = FMath::RoundToFloat((Canvas->SizeX - La) / 2); Forma(Canvas, Placa(X - 20 * E, Y, La + 40 * E, A2, 12 * E), Vidro);
	for (const auto& I : L) { Rotulo(Canvas, I.Get<0>(), 17 * E, Fraco, X, Y + A2 / 2, 0); X += Mede(I.Get<0>(), R) + 7 * E; Rotulo(Canvas, I.Get<1>(), 17 * E, I.Get<2>() ? Ambar : Branco, X, Y + A2 / 2, 0, true); X += Mede(I.Get<1>(), B) + Vao; }
	TArray<FString> S = { A->Situacao(), A->RotaTexto(), A->Ritmo() > 1 ? FString::Printf(TEXT("tempo %d×"), A->Ritmo()) : FString() }; S.RemoveAll([](const FString& K) { return K.IsEmpty(); }); if (S.IsEmpty()) return; const FString Li = FString::Join(S, TEXT("      ")); const float Ls = Mede(Li, B) + 40 * E, Xs = FMath::RoundToFloat((Canvas->SizeX - Ls) / 2); Forma(Canvas, Placa(Xs, Y2, Ls, 36 * E, 11 * E), Vidro); Rotulo(Canvas, Li, 17 * E, A->Pil.Modo ? Verde : Branco, Xs + 20 * E, Y2 + 18 * E, 0, true);
}

// Satélite com norte para cima, aeroportos, destino e a aeronave. Ce: centro em 0..1 do mapa-múndi; Km: largura
void APainel::Carta(const AAviao* A, float E, float X0, float Y0, float L, float H, FVector2D Ce, double Km, bool bGrande)
{
	UCanvas* Cv = Canvas; const FPts Moldura = Placa(X0, Y0, L, H, 14 * E); Forma(Cv, Placa(X0 - 2 * E, Y0 - 2 * E, L + 4 * E, H + 4 * E, 16 * E), Vidro); Forma(Cv, Moldura, FLinearColor(.010f, .026f, .045f, 1));
	const double Lat = 2 * FMath::Atan(FMath::Exp(PI * (1 - 2 * Ce.Y))) - PI / 2, Es = Km / (40075 * FMath::Max(.1, FMath::Cos(Lat))) / L; const FVector2D M(X0 + L / 2, Y0 + H / 2); auto Na = [&](FVector2D U) { FVector2D D = U - Ce; D.X -= FMath::RoundToDouble(D.X); return M + D / Es; }; // o mundo dá a volta
	const int32 Z = FMath::Clamp(FMath::CeilToInt(FMath::Log2(1 / (Es * 300))), 5, 13), N = 1 << Z; const FVector2D De = (Ce - FVector2D(L, H) / 2 * Es) * N, Ate = (Ce + FVector2D(L, H) / 2 * Es) * N;
	for (int32 Y = FMath::Max(0, FMath::FloorToInt(De.Y)); Y <= FMath::Min(N - 1, FMath::FloorToInt(Ate.Y)); Y++) for (int32 X = FMath::FloorToInt(De.X); X <= FMath::FloorToInt(Ate.X); X++)
	{
		FBox2D Uv; UTexture2D* T = A->Mundo->Imagem(Z, X, Y, Uv); if (!T || !T->GetResource()) continue; const FVector2D P = M + (FVector2D(X, Y) / N - Ce) / Es; const double Ld = 1. / N / Es; // cada quadro passa um ponto por baixo do vizinho: sem emenda
		Forma(Cv, Corta(Corta(Corta(Corta(Moldura, P - FVector2D(1, 1), FVector2D(1, 0)), P - FVector2D(1, 1), FVector2D(0, 1)), P + FVector2D(Ld + 1, 0), FVector2D(-1, 0)), P + FVector2D(0, Ld + 1), FVector2D(0, -1)), FLinearColor(.86f, .90f, .94f, 1), T->GetResource(), [&](FVector2D Q) { const FVector2D F = (Q - P) / Ld; return Uv.Min + (Uv.Max - Uv.Min) * FVector2D(FMath::Clamp(F.X, .002, .998), FMath::Clamp(F.Y, .002, .998)); });
	}
	if (const AMundo* W = A->Mundo; W->RasoDe && W->TexRaso && W->TexRaso->GetResource()) { const FVector2D P = Na(AMundo::Merc(FVector(W->RasoEm * 100, 0))), Q = Na(AMundo::Merc(FVector((W->RasoEm + FVector2D(AMundo::LadoRaso, AMundo::LadoRaso)) * 100, 0))); Forma(Cv, Corta(Corta(Corta(Corta(Moldura, P, FVector2D(1, 0)), P, FVector2D(0, 1)), Q, FVector2D(-1, 0)), Q, FVector2D(0, -1)), FLinearColor(1.25f, 1.25f, 1.25f, 1), W->TexRaso->GetResource(), [&](FVector2D X) { return (X - P) / (Q - P); }); } // recifes que a foto não tem; terra e mar fundo são transparentes
	{ const double Ps = 1. / (N * 4); const FLinearColor Li(.6f, .8f, 1, .10f); for (double X = FMath::CeilToDouble(De.X * 4) * Ps; X * N < Ate.X; X += Ps) { const double U = M.X + (X - Ce.X) / Es; Traco(Cv, FVector2D(U, Y0), FVector2D(U, Y0 + H), E, Li); } for (double Y = FMath::CeilToDouble(De.Y * 4) * Ps; Y * N < Ate.Y; Y += Ps) { const double U = M.Y + (Y - Ce.Y) / Es; Traco(Cv, FVector2D(X0, U), FVector2D(X0 + L, U), E, Li); } } // grade: em mar aberto é o que mostra o movimento
	const FVector2D Eu = Na(AMundo::Merc(A->GetActorLocation())); auto Dentro = [&](FVector2D P, float B) { return P.X > X0 + B && P.X < X0 + L - B && P.Y > Y0 + B && P.Y < Y0 + H - B; };
	if (A->Pistas.IsValidIndex(A->Destino)) { FVector2D A1 = Eu, B1 = Na(AMundo::Merc(A->Pistas[A->Destino].Ini)); double T0 = 0, T1 = 1; bool bVe = true; const FVector2D D = B1 - A1; for (int32 K = 0; K < 2; K++) for (int32 S : { -1, 1 }) { const double Dl = S * D[K], Fo = S < 0 ? A1[K] - (K ? Y0 : X0) - 6 * E : (K ? Y0 + H : X0 + L) - 6 * E - A1[K]; if (Dl == 0) { bVe &= Fo > 0; continue; } const double R = Fo / Dl; if (Dl > 0) T1 = FMath::Min(T1, R); else T0 = FMath::Max(T0, R); } if (bVe && T0 < T1) { Traco(Cv, A1 + D * T0, A1 + D * T1, 4.5f * E, FLinearColor(0, 0, 0, .55f)); Traco(Cv, A1 + D * T0, A1 + D * T1, 2.2f * E, Ambar); } }
	TArray<FBox2D> Cheio = { FBox2D(Eu - FVector2D(14, 14) * E, Eu + FVector2D(14, 14) * E) }; const FSlateFontInfo Le = Letra(13 * E, TEXT("Bold")); const float Lm = bGrande ? 60 : 9; int32 Nomes = 0;
	auto Nome = [&](const FVector2D& P1, const FString& S, const FLinearColor& Cor)
	{
		if (Nomes >= Lm) return; const float W = Mede(S, Le) + 12 * E, X = P1.X + 12 * E + W > X0 + L - 6 * E ? P1.X - 12 * E - W : P1.X + 12 * E; const FBox2D R(FVector2D(X, P1.Y - 10 * E), FVector2D(X + W, P1.Y + 10 * E)); if (X < X0 + 4 * E) return; for (const FBox2D& B : Cheio) if (B.Intersect(R)) return;
		Cheio.Add(R); Nomes++; Forma(Cv, Placa(X, P1.Y - 10 * E, W, 20 * E, 5 * E), Vidro); Rotulo(Cv, S, 13 * E, Cor, X + W / 2, P1.Y, .5f, true);
	};
	auto Poe = [&](int32 I)
	{
		const FPista& Q = A->Pistas[I]; const FVector2D P1 = Na(AMundo::Merc(Q.Ini)); if (!Dentro(P1, 10 * E)) return; const bool bD = I == A->Destino; const FVector2D P2 = Na(AMundo::Merc(Q.Ini + Q.Dir * Q.L * 100)); const FLinearColor Cor = bD ? Ambar : Branco;
		if (FVector2D::Distance(P1, P2) > 7 * E && Dentro(P2, 6 * E)) { Traco(Cv, P1, P2, 5 * E, FLinearColor(0, 0, 0, .7f)); Traco(Cv, P1, P2, 2.4f * E, Cor); } else { Forma(Cv, Placa(P1.X - 4.5f * E, P1.Y - 4.5f * E, 9 * E, 9 * E, 4.4f * E), FLinearColor(0, 0, 0, .7f)); Forma(Cv, Placa(P1.X - 3 * E, P1.Y - 3 * E, 6 * E, 6 * E, 2.9f * E), Cor); }
		Nome(P1, bGrande && (I < A->DoMenu || bD) ? Q.Nome : Q.Sigla, Cor);
	};
	if (A->Pistas.IsValidIndex(A->Destino)) Poe(A->Destino); for (int32 I = 0; I < (Km > 2500 ? A->DoMenu : A->Pistas.Num()); I++) if (I != A->Destino) Poe(I); // o mundo inteiro mostra só os principais
	if (bGrande) for (const FBeleza& Q : A->Mundo->Belezas) { const FVector2D P1 = Na(AMundo::Merc(Q.Alvo)); if (!Dentro(P1, 10 * E)) continue; const FLinearColor Folha(.25f, .85f, .45f, 1); Forma(Cv, Placa(P1.X - 4.5f * E, P1.Y - 4.5f * E, 9 * E, 9 * E, 4.4f * E), FLinearColor(0, 0, 0, .7f)); Forma(Cv, Placa(P1.X - 3 * E, P1.Y - 3 * E, 6 * E, 6 * E, 2.9f * E), Folha); Nome(P1, Q.Nome, Folha); }
	if (Dentro(Eu, 8 * E)) { const double Yw = FMath::DegreesToRadians(A->GetActorRotation().Yaw); const FVector2D D(FMath::Cos(Yw), FMath::Sin(Yw)), S(-D.Y, D.X); for (const auto& [T, Cor] : { TPair<float, FLinearColor>(1.35f, FLinearColor(0, 0, 0, .75f)), TPair<float, FLinearColor>(1.f, Ambar) }) for (int32 K : { -1, 1 }) Forma(Cv, { Eu + D * 12 * T * E, Eu - D * 9 * T * E + S * K * 8.5 * T * E, Eu - D * 4.5 * T * E }, Cor); } // na tela y desce, como o sul
	double Barra = 1; for (double B : { 1., 2., 5., 10., 20., 50., 100., 200., 500., 1000., 2000., 5000. }) if (B < Km * .3) Barra = B; const float W = Barra / Km * L; Traco(Cv, FVector2D(X0 + 14 * E, Y0 + H - 14 * E), FVector2D(X0 + 14 * E + W, Y0 + H - 14 * E), 2 * E, Branco); Rotulo(Cv, FString::Printf(TEXT("%.0f km"), Barra), 13 * E, Branco, X0 + 14 * E, Y0 + H - 27 * E, 0);
	if (bGrande) { A->MapaM = M; A->MapaCe = Ce; A->MapaEs = Es; }
}

void APainel::Minimapa(const AAviao* A, float E) { const float L = 330 * E, H = 250 * E; Carta(A, E, Canvas->SizeX - L - 28 * E, Canvas->SizeY - H - 28 * E, L, H, AMundo::Merc(A->GetActorLocation()), FMath::Lerp(16., 90., FMath::SmoothStep(300., 9000., A->GetActorLocation().Z / 100)), false); }

void APainel::MapaGrande(const AAviao* A, float E)
{
	Faixa(Canvas, FLinearColor(.006f, .011f, .016f, .80f), 0, 0, Canvas->SizeX, Canvas->SizeY); FVector2D Ce = AMundo::Merc(A->GetActorLocation()) + A->MapaD; Ce.Y = FMath::Clamp(Ce.Y, .04, .96); const float X0 = 48 * E, Y0 = 96 * E; Rotulo(Canvas, TEXT("Mapa"), 34 * E, Branco, X0, 54 * E, 0, true); const FString R = A->RotaTexto(); Rotulo(Canvas, R.IsEmpty() ? FString(TEXT("Clique num aeroporto para marcar o destino")) : R, 20 * E, R.IsEmpty() ? Fraco : Ambar, Canvas->SizeX - X0, 56 * E, 1);
	Carta(A, E, X0, Y0, Canvas->SizeX - 2 * X0, Canvas->SizeY - Y0 - 72 * E, Ce, A->MapaKm, true); const FString S = A->Situacao(); Rotulo(Canvas, A->bControle ? TEXT("Analógico direito move.  View fecha.") : TEXT("Arraste para mover.  Roda aproxima.  M fecha."), 17 * E, Fraco, X0, Canvas->SizeY - 36 * E, 0); if (!S.IsEmpty()) Rotulo(Canvas, S, 17 * E, Branco, Canvas->SizeX - X0, Canvas->SizeY - 36 * E, 1);
}

// Coluna à esquerda e a cena à mostra à direita: dá para ver o clima e o visual mudando
void APainel::DesenhaMenu(const AAviao* A, float E)
{
	UCanvas* C = Canvas; const float W = 980 * E, X0 = 64 * E, X1 = W - 56 * E, Xo = X0 + 290 * E; A->Alvos.Reset(); const FLinearColor Escuro(.02f, .015f, .01f);
	Faixa(C, FLinearColor(.010f, .018f, .025f, .86f), 0, 0, W, C->SizeY); Escreve(C, A->bHangar ? TEXT("Menu") : TEXT("Voo em pausa"), Letra(46 * E, TEXT("Bold")), Branco, X0, 52 * E); Rotulo(C, A->F.Nome, 20 * E, Ambar, X1, 84 * E, 1);
	float X = X0, Y = 142 * E; for (int32 I = 0; I < UE_ARRAY_COUNT(Abas); I++) { const bool bE = I == A->Aba; const FSlateFontInfo L = Letra(20 * E, bE ? TEXT("Bold") : TEXT("Regular")); const float La = Mede(Abas[I], Letra(20 * E, TEXT("Bold"))); Escreve(C, Abas[I], L, bE ? Branco : Fraco, X, Y); if (bE) Forma(C, Placa(X, Y + 38 * E, La, 4 * E, 2 * E), Ambar); A->Alvos.Add({ FBox2D(FVector2D(X - 11 * E, Y - 10 * E), FVector2D(X + La + 11 * E, Y + 46 * E)), I, -1, -1 }); X += La + 23 * E; }
	Faixa(C, FLinearColor(1, 1, 1, .12f), X0, Y + 42 * E, X1 - X0, 1);
	Y = 216 * E; const TArray<AAviao::FItem> L = const_cast<AAviao*>(A)->Itens(); const int32 Q = FMath::Clamp(A->Item, 0, L.Num() - 1); const FSlateFontInfo Lo = Letra(20 * E), Lf = Letra(20 * E, TEXT("Bold")); constexpr float Al0 = 42;
	auto Texto = [&](const FString& S, const FSlateFontInfo& Fo, FLinearColor Cor, float Xt, float Yt) { FCanvasTextItem T(FVector2D(Xt, Yt), FText::FromString(Idioma::T(S)), Fo, Cor); C->DrawItem(T); };
	for (int32 I = 0; I < L.Num(); I++)
	{
		const AAviao::FItem& It = L[I]; const bool bE = I == Q; const float Y0 = Y, Al = Al0 * E;
		if (!It.Ops.Num())
		{
			const float La = (It.Nota.IsEmpty() ? 420 * E : X1 - X0), Ab = 50 * E; Forma(C, Placa(X0, Y, La, Ab, 10 * E), bE ? Ambar : FLinearColor(1, 1, 1, .10f)); Texto(It.Nome, Letra(22 * E, TEXT("Bold")), bE ? Escuro : Branco, X0 + 22 * E, Y + 11 * E); A->Alvos.Add({ FBox2D(FVector2D(X0, Y), FVector2D(X0 + La, Y + Ab)), A->Aba, I, -1 });
			if (!It.Nota.IsEmpty()) { Texto(It.Nota, Letra(18 * E), bE ? Escuro : Fraco, X0 + 270 * E, Y + 14 * E); const int32 N = A->Notas.FindRef(AAviao::Desafios()[I].Id); for (int32 K = 0; K < 3; K++) { FPts P; for (int32 J = 0; J < 10; J++) { const double T = J * PI / 5 - PI / 2, R = (J % 2 ? 4.5 : 11) * E; P.Add(FVector2D(X1 - (96 - K * 30) * E + FMath::Cos(T) * R, Y + Ab / 2 + FMath::Sin(T) * R)); } Forma(C, P, bE ? FLinearColor(.02f, .015f, .01f, K < N ? 1 : .22f) : K < N ? Ambar : FLinearColor(1, 1, 1, .18f)); } }
			Y += Ab + 10 * E; if (I + 1 < L.Num() && L[I + 1].Ops.Num()) Y += 18 * E; continue;
		}
		Rotulo(C, It.Nome, 20 * E, bE ? Branco : Fraco, X0, Y + Al / 2, 0, bE); if (bE) Forma(C, Placa(X0 - 18 * E, Y + 11 * E, 4 * E, 20 * E, 2 * E), Ambar); X = Xo;
		if (It.Ops.Num() > 10) // lista comprida: a escolha no meio e uma seta de cada lado
		{
			const int32 N = It.Ops.Num(); const float La = 470 * E; Forma(C, Placa(X, Y, La, Al, 9 * E), bE ? Ambar : FLinearColor(.72f, .76f, .80f, .92f)); const FString S = It.Ops[It.Atual]; Texto(S, Lf, Escuro, X + (La - Mede(S, Lf)) / 2, Y + 9 * E); Rotulo(C, FString::Printf(TEXT("%d de %d"), It.Atual + 1, N), 16 * E, Fraco, X + La + 14 * E, Y + Al / 2, 0);
			for (int32 D : { -1, 1 }) { const float Xs = D < 0 ? X + 22 * E : X + La - 22 * E; Forma(C, { FVector2D(Xs + D * 6 * E, Y + Al / 2), FVector2D(Xs - D * 5 * E, Y + Al / 2 - 8 * E), FVector2D(Xs - D * 5 * E, Y + Al / 2 + 8 * E) }, Escuro); A->Alvos.Add({ FBox2D(FVector2D(D < 0 ? X : X + La / 2, Y), FVector2D(D < 0 ? X + La / 2 : X + La, Y + Al)), A->Aba, I, (It.Atual + D + N) % N }); }
		}
		else for (int32 O = 0; O < It.Ops.Num(); O++)
		{
			const float La = Mede(It.Ops[O], Lf) + 30 * E; if (X + La > X1) { X = Xo; Y += Al + 7 * E; } const bool bO = O == It.Atual; Forma(C, Placa(X, Y, La, Al, 9 * E), bO ? (bE ? Ambar : FLinearColor(.72f, .76f, .80f, .92f)) : FLinearColor(1, 1, 1, .09f)); const FSlateFontInfo& Lp = bO ? Lf : Lo; Texto(It.Ops[O], Lp, bO ? Escuro : Branco, X + (La - Mede(It.Ops[O], Lp)) / 2, Y + 9 * E);
			A->Alvos.Add({ FBox2D(FVector2D(X, Y), FVector2D(X + La, Y + Al)), A->Aba, I, O }); X += La + 7 * E;
		}
		Y += Al; A->Alvos.Add({ FBox2D(FVector2D(X0, Y0), FVector2D(X1, Y)), A->Aba, I, -1 }); Y += 20 * E;
	}
	auto Linhas = [&](std::initializer_list<const TCHAR*> S, float Px) { for (const TCHAR* K : S) { Rotulo(C, K, Px * E, Fraco, X0, Y + 14 * E, 0); Y += 27 * E; } };
	if (A->Aba == 3)
	{
		using FPar = TPair<FString, FString>; TArray<FPar> K; const bool bC = A->bTeclasControle; if (bC) K = { { TEXT("Analógico esq."), TEXT("Nariz e inclinação") }, { TEXT("Analógico dir."), TEXT("Olhar em volta") }, { TEXT("RT  LT"), TEXT("Mais e menos potência") }, { TEXT("LB  RB"), TEXT("Leme e direção no chão") }, { TEXT("A"), TEXT("Freios") }, { TEXT("Menu"), TEXT("Abrir o menu") } };
		else K = { { TEXT("W  S"), TEXT("Nariz desce e sobe") }, { TEXT("A  D"), TEXT("Inclinar para os lados") }, { TEXT("Q  E"), TEXT("Leme e direção no chão") }, { TEXT("R  F"), TEXT("Mais e menos potência") }, { TEXT("Espaço"), TEXT("Freios") }, { TEXT("1 a 6"), TEXT("Câmera direta") }, { TEXT("Mouse"), TEXT("Olhar em volta") }, { TEXT("Roda"), TEXT("Aproximar") }, { TEXT("F11"), TEXT("Tela cheia") }, { TEXT("Esc"), TEXT("Abrir o menu") } };
		for (const auto& X2 : AAviao::Cmds()) if (!bC || !FString(X2.Botao).StartsWith(TEXT("no "))) K.Add({ bC ? X2.Botao : X2.Tecla, X2.Que });
		const int32 Me = (K.Num() + 1) / 2; const float Lc = (X1 - X0) / 2, Lk = (bC ? 138 : 104) * E, Yk = Y; for (int32 I = 0; I < K.Num(); I++) { const float Xk = X0 + I / Me * (Lc + 8 * E), Yy = Yk + I % Me * 36 * E, La = FMath::Min(Lk, Mede(K[I].Key, Letra(17 * E, TEXT("Bold"))) + 20 * E); Forma(C, Placa(Xk, Yy, La, 29 * E, 6 * E), FLinearColor(1, 1, 1, .15f)); Rotulo(C, K[I].Key, 17 * E, Branco, Xk + La / 2, Yy + 14.5f * E, .5f, true); Rotulo(C, K[I].Value, 18 * E, Branco, Xk + Lk + 12 * E, Yy + 14.5f * E, 0); } Y = Yk + (Me * 36 + 14) * E;
		if (bC) Linhas({ TEXT("Com o piloto automático ligado: direcional ↑ ↓ muda a altitude, LB e RB o rumo, LT e RT a velocidade."), TEXT("X segue até o destino e L3 pousa. Mover o analógico com força devolve o comando a você.") }, 17); else Linhas({ TEXT("Com o piloto automático ligado: as setas mudam altitude e rumo, R e F a velocidade."), TEXT("Segurar W, A, S ou D devolve o comando a você. No mapa: arraste, use a roda e clique no destino."), TEXT("No helicóptero: W inclina e acelera, soltar mantém a altura, R sobe, F desce e H para no ar.") }, 17);
	}
	if (A->Aba == 4) { Y += 8 * E; Linhas({ TEXT("Imagens: Sentinel-2 cloudless, por EOX IT Services GmbH (dados Copernicus Sentinel modificados)."), TEXT("Relevo: Terrain Tiles na AWS. Ruas, prédios e monumentos: © colaboradores do OpenStreetMap (ODbL)."), TEXT("Vegetação: biomas do RESOLVE Ecoregions 2017 (CC BY 4.0), ecoregions.world."), TEXT("Feito com a Unreal Engine.") }, 15.5f); }
	if (A->Aba == 5) { Y += 8 * E; Rotulo(C, FString::Printf(TEXT("Peso %s kg    Estol %.0f kt    Decola com %.0f kt"), *Milhar(A->F.Massa), A->F.Vs / Nos, A->F.VRodar() / Nos), 19 * E, Branco, X0, Y + 14 * E, 0); }
	if (A->Aba == 6) { Y += 12 * E; Rotulo(C, AAviao::Desafios()[Q].Desc, 19 * E, Branco, X0, Y + 14 * E, 0); if (A->bEstreia) Rotulo(C, TEXT("Primeira vez? Comece pelo Primeiro voo: em dois minutos você decola."), 19 * E, Ambar, X0, Y + 48 * E, 0); }
	Rotulo(C, A->bControle ? TEXT("LB e RB trocam de aba.  Direcional escolhe.  A confirma.  B volta ao voo.") : TEXT("Q e E trocam de aba.  Setas ou mouse escolhem.  Enter confirma.  Esc volta."), 17 * E, Fraco, X0, C->SizeY - 36 * E, 0);
}

namespace
{
	FLinearColor Hx(uint32 V, float A = 1) { FLinearColor C = FLinearColor::FromSRGBColor(FColor(V >> 16 & 255, V >> 8 & 255, V & 255)); C.A = A; return C; }
	const FLinearColor Vd = Hx(0x5ee07a), Am = Hx(0xffb02e), Vm = Hx(0xff4b40), Cl = Hx(0xf1f6f7), Cz = Hx(0x9fb0b6);
	/** Arco de A0 a A1, em radianos a partir do alto, no sentido do relógio. */
	void Arco(UCanvas* C, FVector2D O, double R, double A0, double A1, float W, FLinearColor Cor) { const int32 N = FMath::Max(1, FMath::CeilToInt(FMath::Abs(A1 - A0) / .12)); auto P = [&](int32 I, double Q) { const double A = A0 + (A1 - A0) * I / N; return O + FVector2D(FMath::Sin(A), -FMath::Cos(A)) * Q; }; for (int32 I = 0; I < N; I++) Forma(C, { P(I, R - W / 2), P(I, R + W / 2), P(I + 1, R + W / 2), P(I + 1, R - W / 2) }, Cor); }
	void Roda(UCanvas* C, FVector2D O, double R, FLinearColor Cor) { Forma(C, Placa(O.X - R, O.Y - R, R * 2, R * 2, R), Cor); }
	FVector2D Raio(FVector2D O, double A, double R) { return O + FVector2D(FMath::Sin(A), -FMath::Cos(A)) * R; }
	void Agulha(UCanvas* C, FVector2D O, double L, double A, double W = .05) { Forma(C, { Raio(O, A, L), Raio(O, A + PI / 2, L * W), Raio(O, A + PI, L * .2), Raio(O, A - PI / 2, L * W) }, Hx(0xf6f3e6)); Roda(C, O, L * .08, Hx(0x222222)); }
	void Mostrador(UCanvas* C, FVector2D O, double R, const FString& T, double A0, double A1, const TArray<FString>& N, double V, const FString& Sub = FString(), double Verm = 0)
	{
		Roda(C, O, R * 1.06, Hx(0x43494c)); Roda(C, O, R, Hx(0x101314)); const int32 K = (N.Num() - 1) * 5; for (int32 I = 0; I <= K; I++) { const double A = A0 + (A1 - A0) * I / K; const bool b = I % 5 == 0; Traco(C, Raio(O, A, R * .95), Raio(O, A, R * (b ? .8 : .87)), R * (b ? .035 : .015), Hx(0xe9eeea)); if (b) { const FVector2D P = Raio(O, A, R * .63); if (!N[I / 5].IsEmpty()) Rotulo(C, N[I / 5], R * .19, Cl, P.X, P.Y, .5f, true); } }
		Rotulo(C, T, R * .13, Hx(0xb9c3c0), O.X, O.Y + R * .29); if (!Sub.IsEmpty()) Rotulo(C, Sub, R * .16, Cl, O.X, O.Y - R * .28, .5f, true); if (Verm > 0) Arco(C, O, R * .9, A0 + (A1 - A0) * Verm, A1, R * .05, Vm); Agulha(C, O, R * .82, A0 + (A1 - A0) * FMath::Clamp(V, 0., 1.));
	}
	FString Cardeal(int32 G5) { G5 = (G5 % 360 + 360) % 360; return G5 % 90 ? FString::FromInt(G5 / 10) : FString(G5 == 0 ? TEXT("N") : G5 == 90 ? (Idioma::Qual ? TEXT("E") : TEXT("L")) : G5 == 180 ? TEXT("S") : Idioma::Qual ? TEXT("W") : TEXT("O")); }
	double Indicada(const AAviao* A) { return A->bSolo ? A->Rola : A->Vel.Size() * FMath::Sqrt(Ro(A->GetActorLocation().Z / 100) / 1.225); }
	double RumoDe(const AAviao* A) { return FMath::Fmod(A->GetActorRotation().Yaw + 90 + 720, 360.); }
	double Giro01(const AAviao* A) { return !A->bLigado ? 0 : A->F.Paira ? .9 + .1 * A->Motor : .22 + .78 * A->Motor; }
}

/** As telas da cabine são desenhadas de verdade numa textura, vinte vezes por segundo. */
void APainel::Telas(const AAviao* A)
{
	static double Prox = 0; static const AAviao* Dono = nullptr; static FString Qual; const double Agora = FPlatformTime::Seconds(); if (Agora < Prox && Dono == A && Qual == A->F.Id) return; Prox = Agora + .05; Dono = A; Qual = A->F.Id;
	// tudo numa passada só, e no fim as versões reduzidas da textura: BeginDrawCanvasToRenderTarget abre uma passada por traço (30 ms) e deixa a tela vista de longe preta
	auto Desenha = [&](UTextureRenderTarget2D* T, TFunctionRef<void()> Faz) { FCanvas Cv(T->GameThread_GetRenderTargetResource(), nullptr, GetWorld(), GetWorld()->GetFeatureLevel(), FCanvas::CDM_DeferDrawing); UCanvas* C = GetWorld()->GetCanvasForRenderingToTarget(); C->Init(T->SizeX, T->SizeY, nullptr, &Cv); C->Update(); Cv.Clear(FLinearColor::Black); { TGuardValue<TObjectPtr<UCanvas>> G5(Canvas, C); Faz(); } C->Canvas = nullptr; Cv.Flush_GameThread(); T->UpdateResourceImmediate(false); };
	Desenha(A->TelaRT, [&] { if (A->Ck.bRelogio) return Relogios(A); Instrumento(A, 400 / 330.f, 14, 14, 484); Carta(A, 1.25f, 428, 16, 376, 480, AMundo::Merc(A->GetActorLocation()), FMath::Lerp(16., 90., FMath::SmoothStep(300., 9000., A->GetActorLocation().Z / 100)), false); Motores(A); });
	Desenha(A->HudRT, [&] { Mira(A); });
	static int32 Nq = 0; if (++Nq == 60 && FParse::Param(FCommandLine::Get(), TEXT("HzRT"))) { UKismetRenderingLibrary::ExportRenderTarget(this, A->TelaRT, FPaths::ProjectSavedDir() / TEXT("Teste"), TEXT("rt_tela.png")); UKismetRenderingLibrary::ExportRenderTarget(this, A->HudRT, FPaths::ProjectSavedDir() / TEXT("Teste"), TEXT("rt_hud.png")); }
}

void APainel::Motores(const AAviao* A)
{
	UCanvas* C = Canvas; const float X0 = 818, Y0 = 14, W = 192, k = W / 200; const FFicha& F = A->F; const double Comb = F.CombMax > 0 ? Combs[A->Combustivel] : 1; Forma(C, Placa(X0, Y0, W, 484, 10), Hx(0x070d10));
	auto Volta = [&](float X, double V, const TCHAR* T, bool bForte) { const FVector2D O(X0 + X * k, Y0 + 58 * k); const double A0 = -2.1; Arco(C, O, 34 * k, A0, 2.1, 5 * k, Hx(0xcfd9dd, .25f)); Arco(C, O, 34 * k, A0, A0 + 4.2 * FMath::Clamp(V, .001, 1.), 5 * k, bForte ? Am : Vd); Rotulo(C, FString::FromInt(FMath::RoundToInt(V * 100)), 21 * k, Cl, O.X, O.Y, .5f, true); Rotulo(C, T, 13 * k, Cz, O.X, O.Y + 42 * k); };
	Volta(52, Giro01(A), F.Paira ? TEXT("ROTOR") : TEXT("GIRO"), false); Volta(148, A->bLigado ? A->Motor : 0, F.Paira ? TEXT("COLETIVO") : TEXT("POTÊNCIA"), A->Pos > .05);
	float Y = Y0 + 142 * k; auto Linha = [&](const TCHAR* N, const FString& V, FLinearColor Cor) { Rotulo(C, N, 15 * k, Cz, X0 + 10 * k, Y, 0); Rotulo(C, V, 16 * k, Cor, X0 + W - 10 * k, Y, 1, true); Y += 34 * k; };
	Linha(TEXT("Comb."), F.CombMax > 0 ? Milhar(F.CombMax * Comb) + TEXT(" kg") : FString(TEXT("sem limite")), Cl); Faixa(C, Hx(0xcfd9dd, .2f), X0 + 10 * k, Y - 18 * k, W - 20 * k, 5 * k); Faixa(C, Vd, X0 + 10 * k, Y - 18 * k, (W - 20 * k) * Comb, 5 * k); Y += 10 * k;
	Linha(TEXT("Flaps"), FString::Printf(TEXT("%.0f%%"), A->FlapT * 100), Cl); Linha(TEXT("Trem"), F.TremFixo ? TEXT("fixo") : A->TremT > .99 ? TEXT("baixado") : A->TremT < .01 ? TEXT("recolhido") : TEXT("em curso"), F.TremFixo || A->TremT > .99 ? Vd : A->TremT < .01 ? Cz : Am);
	Linha(TEXT("Freio aerod."), FString::Printf(TEXT("%.0f%%"), A->SplT * 100), Cl); Linha(TEXT("Força G"), Dec(A->Nz, TEXT("")).TrimEnd(), FMath::Abs(A->Nz) > 4 ? Am : Cl); Linha(TEXT("Mach"), Dec(A->Mach, TEXT(""), 2).TrimEnd(), Cl); Linha(TEXT("Casco"), FString::Printf(TEXT("%.0f °C"), A->Pele - 273), A->Pele > 900 ? Vm : A->Pele > 520 ? Am : Cl); if (A->Pil.Modo) Linha(TEXT("Piloto"), A->Pil.Modo == 1 ? TEXT("automático") : TEXT("copiloto"), Vd);
}

void APainel::Relogios(const AAviao* A)
{
	UCanvas* C = Canvas; const double W = 1024, H = 512, R = H * .215, Uk = A->bMetrico ? 3.6 : 1 / Nos, Ua = A->bMetrico ? 1 : 1 / .3048, Alt = A->GetActorLocation().Z / 100 * Ua, Ar = Indicada(A) * Uk, Max = A->F.Vmax * Uk, Topo = FMath::CeilToDouble(Max / 50) * 50; const FRotator Q = A->GetActorRotation(); const bool bPlana = A->F.Cat == TEXT("planador"); auto O = [&](int32 I, int32 J) { return FVector2D(W * (.14 + I * .24), H * (J ? .75 : .27)); };
	Faixa(C, A->Ck.bMadeira ? Hx(0x4a2f1c) : Hx(0x25292b), 0, 0, W, H); if (A->Ck.bMadeira) for (int32 I = 0; I < 40; I++) Faixa(C, Hx(0x140800, .05f + I % 5 * .03f), 0, I * H / 40, W, H / 90);
	TArray<FString> Nv; for (int32 I = 0; I < 6; I++) Nv.Add(FString::FromInt(FMath::RoundToInt(Topo * I / 5))); Mostrador(C, O(0, 0), R, A->bMetrico ? TEXT("KM/H") : TEXT("NÓS"), -2.4, 2.4, Nv, Ar / Topo, FString(), Max / Topo);
	{ const FVector2D P = O(1, 0); Roda(C, P, R * 1.06, Hx(0x43494c)); const FPts M = Placa(P.X - R, P.Y - R, R * 2, R * 2, R); const double Rl = FMath::DegreesToRadians(-Q.Roll), Py = FMath::Clamp(Q.Pitch, -30., 30.) * R / 30; const FVector2D Ba(-FMath::Sin(Rl), FMath::Cos(Rl)), Di(FMath::Cos(Rl), FMath::Sin(Rl)); Forma(C, M, Hx(0x2c7cc8)); const FPts T = Corta(M, P + Ba * Py, Ba); if (T.Num() > 2) Forma(C, T, Hx(0x5c3d20)); for (int32 G5 : { -20, -10, 0, 10, 20 }) { const FVector2D Z = P + Ba * (Py - G5 * R / 30); if ((Z - P).Size() < R * .85) Traco(C, Z - Di * R * (G5 ? .25 : .5), Z + Di * R * (G5 ? .25 : .5), G5 ? 2 : 3, Cl); }
	  const FLinearColor Y = Hx(0xffd94a); Traco(C, P + FVector2D(-R * .55, 0), P + FVector2D(-R * .18, 0), R * .06, Y); Traco(C, P + FVector2D(-R * .18, 0), P + FVector2D(0, R * .12), R * .06, Y); Traco(C, P + FVector2D(0, R * .12), P + FVector2D(R * .18, 0), R * .06, Y); Traco(C, P + FVector2D(R * .18, 0), P + FVector2D(R * .55, 0), R * .06, Y); }
	Mostrador(C, O(2, 0), R, TEXT("ALTITUDE"), 0, 2 * PI, { TEXT("0"), TEXT("1"), TEXT("2"), TEXT("3"), TEXT("4"), TEXT("5"), TEXT("6"), TEXT("7"), TEXT("8"), TEXT("9"), TEXT("") }, FMath::Fmod(FMath::Max(0., Alt), 1000.) / 1000, Milhar(Alt) + (A->bMetrico ? TEXT(" m") : TEXT(" ft"))); Agulha(C, O(2, 0), R * .5, FMath::Fmod(FMath::Max(0., Alt), 10000.) / 10000 * 2 * PI, .09);
	Mostrador(C, O(0, 1), R, TEXT("CURVA"), -1, 1, { Idioma::Qual ? TEXT("L") : TEXT("E"), TEXT(""), Idioma::Qual ? TEXT("R") : TEXT("D") }, .5 + FMath::Clamp(FMath::DegreesToRadians(Q.Roll), -1., 1.) / 2);
	{ const FVector2D P = O(1, 1); Roda(C, P, R * 1.06, Hx(0x43494c)); Roda(C, P, R, Hx(0x101314)); const double Ru = RumoDe(A); for (int32 G5 = 0; G5 < 360; G5 += 30) { const FVector2D Z = Raio(P, FMath::DegreesToRadians(G5 - Ru), R * .74); Rotulo(C, Cardeal(G5), R * .22, G5 % 90 ? Hx(0xdfe5e2) : Hx(0xffd94a), Z.X, Z.Y, .5f, true); } Traco(C, P + FVector2D(0, -R * .5), P + FVector2D(0, R * .4), R * .05, Am); Traco(C, P + FVector2D(-R * .35, -R * .05), P + FVector2D(R * .35, -R * .05), R * .05, Am); Traco(C, P + FVector2D(-R * .14, R * .32), P + FVector2D(R * .14, R * .32), R * .05, Am); }
	Mostrador(C, O(2, 1), R, TEXT("SUBIDA"), -PI / 2 - 2.6, -PI / 2 + 2.6, { TEXT("-"), TEXT(""), TEXT("0"), TEXT(""), TEXT("+") }, .5 + FMath::Clamp((A->bSolo ? 0 : A->VSolo().Z) / 15, -1., 1.) / 2);
	if (bPlana) { Mostrador(C, O(3, 0), R, TEXT("FORÇA G"), -2.4, 2.4, { TEXT("-2"), TEXT("0"), TEXT("2"), TEXT("4"), TEXT("6") }, (A->Nz + 2) / 8); Mostrador(C, O(3, 1), R, TEXT("FREIO AER."), -2.4, 2.4, { TEXT("0"), TEXT(""), TEXT("½"), TEXT(""), TEXT("1") }, A->SplT); }
	else { Mostrador(C, O(3, 0), R, TEXT("ROTAÇÃO"), -2.4, 2.4, { TEXT("0"), TEXT("25"), TEXT("50"), TEXT("75"), TEXT("100") }, Giro01(A)); Mostrador(C, O(3, 1), R, TEXT("COMBUSTÍVEL"), -2.4, 2.4, { TEXT("0"), TEXT("¼"), TEXT("½"), TEXT("¾"), TEXT("1") }, A->F.CombMax > 0 ? Combs[A->Combustivel] : 1); }
}

/** Visor de caça: cada grau do desenho é um grau do mundo (18 graus de altura). */
void APainel::Mira(const AAviao* A)
{
	UCanvas* C = Canvas; const double W = 512, Pg = W / 18, Cx = W / 2; const FRotator Q = A->GetActorRotation(); const FLinearColor V = Hx(0x7dffa0); const double Rl = FMath::DegreesToRadians(-Q.Roll), Uk = A->bMetrico ? 3.6 : 1 / Nos, Ua = A->bMetrico ? 1 : 1 / .3048; auto Gi = [&](double X, double Y) { return FVector2D(Cx + X * FMath::Cos(Rl) - Y * FMath::Sin(Rl), Cx + X * FMath::Sin(Rl) + Y * FMath::Cos(Rl)); };
	for (int32 G5 = -85; G5 <= 85; G5 += 5) { const double Y = (Q.Pitch - G5) * Pg, L = G5 ? W * .13 : W * .3; if (FMath::Abs(Y) > W * .36) continue; for (int32 S : { -1, 1 }) { if (G5 >= 0) Traco(C, Gi(S * W * .05, Y), Gi(S * L, Y), 3, V); else for (int32 K = 0; K < 3; K++) Traco(C, Gi(S * FMath::Lerp(W * .05, L, K / 3.), Y), Gi(S * FMath::Lerp(W * .05, L, (K + .6) / 3), Y), 3, V); if (G5) Traco(C, Gi(S * L, Y), Gi(S * L, Y + (G5 > 0 ? 9 : -9)), 3, V); } if (G5) { const FVector2D P = Gi(L + 18, Y); Rotulo(C, FString::FromInt(FMath::Abs(G5)), 18, V, P.X, P.Y); } }
	const FVector Vs = A->VSolo(); const double Gama = Vs.Size() > 5 ? FMath::RadiansToDegrees(FMath::Asin(Vs.Z / Vs.Size())) : Q.Pitch; const FVector2D O(Cx, Cx - FMath::Clamp(Gama - Q.Pitch, -7., 7.) * Pg); Arco(C, O, 9, 0, 2 * PI, 3, V); Traco(C, O - FVector2D(9, 0), O - FVector2D(24, 0), 3, V); Traco(C, O + FVector2D(9, 0), O + FVector2D(24, 0), 3, V); Traco(C, O - FVector2D(0, 9), O - FVector2D(0, 18), 3, V);
	auto Caixa1 = [&](double X, const FString& S, const TCHAR* U) { for (int32 K : { -1, 1 }) { Traco(C, FVector2D(X - 46, Cx - 1 + K * 17), FVector2D(X + 46, Cx - 1 + K * 17), 3, V); Traco(C, FVector2D(X + K * 46, Cx - 18), FVector2D(X + K * 46, Cx + 16), 3, V); } Rotulo(C, S, 25, V, X, Cx, .5f, true); Rotulo(C, U, 15, V, X, Cx + 32); };
	Caixa1(58, FString::FromInt(FMath::RoundToInt(Indicada(A) * Uk)), A->bMetrico ? TEXT("km/h") : TEXT("kt")); Caixa1(W - 58, Milhar(A->GetActorLocation().Z / 100 * Ua), A->bMetrico ? TEXT("m") : TEXT("ft")); Rotulo(C, FString::Printf(TEXT("%03d"), FMath::RoundToInt(RumoDe(A)) % 360), 25, V, Cx, 22, .5f, true); Rotulo(C, TEXT("M ") + Dec(A->Mach, TEXT(""), 2).TrimEnd(), 20, V, 58, Cx + 64); Rotulo(C, TEXT("G ") + Dec(A->Nz, TEXT("")).TrimEnd(), 20, V, 58, Cx + 90); if (const TCHAR* Av = A->Alarme(); *Av) Rotulo(C, Av, 26, V, Cx, W * .8, .5f, true);
}

void APainel::DrawHUD()
{
	Super::DrawHUD(); const AAviao* A = Cast<AAviao>(GetOwningPawn()); if (!A || !Canvas) return; const float E = Canvas->SizeY / 1080.f; auto Meio = [&](const FString& S, const FSlateFontInfo& L, FLinearColor C, float Y) { Escreve(Canvas, S, L, C, (Canvas->SizeX - Mede(S, L)) / 2, Y); };
	if (A->bMenu) return DesenhaMenu(A, E);
	if (A->bFps) { static float Ms = 16; Ms = FMath::Lerp(Ms, float(FApp::GetDeltaTime() * 1000), .05f); Rotulo(Canvas, FString::Printf(TEXT("%.0f quadros por segundo"), 1000 / Ms), 16 * E, Fraco, Canvas->SizeX - 28 * E, 28 * E, 1); }
	if (A->bHangar) { DesenhaHangar(A); if (A->Aviso > 0) Meio(A->Recado, Letra(28 * E, TEXT("Bold")), FLinearColor(1, 1, 1, FMath::Min(1., A->Aviso)), 60 * E); return; }
	if (A->bMapa && A->Espera <= 0) return MapaGrande(A, E); const bool bCab = A->bDentro && A->Cab; if (bCab) Telas(A); if (A->bPainel) { if (!bCab) Instrumento(A, E, 28 * E, Canvas->SizeY - 340 * E, 312 * E); Estado(A, E); if (!bCab || A->Ck.bRelogio) Minimapa(A, E); } /* na cabine os instrumentos são os do painel */
	if (A->Espera > 0) { Faixa(Canvas, FLinearColor(.004f, .007f, .010f), 0, 0, Canvas->SizeX, Canvas->SizeY); return Meio(TEXT("Carregando o terreno..."), Letra(30 * E), Branco, Canvas->SizeY / 2); }
	if (A->Bateu > 0) return Meio(TEXT("Você bateu. Recomeçando..."), Letra(34 * E, TEXT("Bold")), Branco, Canvas->SizeY / 2);
	if (A->Aviso > 0) Meio(A->Recado, Letra(30 * E, TEXT("Bold")), FLinearColor(1, 1, 1, FMath::Min(1., A->Aviso)), 60 * E);
	if (A->Des.Qual >= 0 && !A->Des.Meta.IsEmpty()) Meio(A->Des.Meta, Letra(25 * E, TEXT("Bold")), A->Des.bFim ? Ambar : Branco, 150 * E); const FString Gu = A->Pil.Modo == 2 ? FString() : A->Guia(); if (!Gu.IsEmpty()) Meio(Gu, Letra(24 * E), Gu.Contains(TEXT("na rampa")) ? Branco : Ambar, 108 * E);
}

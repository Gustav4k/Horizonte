#include "Mundo.h"
#include "Async/Async.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HttpModule.h"
#include "IImageWrapperModule.h"
#include "ImageCore.h"
#include "Interfaces/IHttpResponse.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TextureResource.h"
#include "Components/VolumetricCloudComponent.h"
#include "Misc/CommandLine.h"

namespace
{
	// o mesmo sistema de Ferramentas/geo.py: metros em volta da entrada da baía. shortcut: mapa plano, longe do Rio leste-oeste estica; mudar para esfera se voos entre continentes importarem
	constexpr double La0 = -22.955, Lo0 = -43.175, Ky = 6371000 * PI / 180; const double Kx = Ky * FMath::Cos(FMath::DegreesToRadians(La0));
	constexpr int32 Raiz = 4, Fundo = 13, Mais = 15 /* junto das cataratas */, Corte = 8, Simultaneos = 14; // Corte: a partir daqui a grade casa com o buraco do Rio
	const FIntRect Rio(6218, 9259, 6235, 9274); // quadros de zoom 14 cobertos por terreno.py; conferido em BeginPlay com mapa/grade.json
	FIntRect Furo = Rio;
	double Tam(int32 Z) { return 2 * PI * 6371000 * FMath::Cos(FMath::DegreesToRadians(La0)) / (1 << Z); } // lado aproximado de um quadro, em metros
	FString Nome(const TCHAR* K, int32 Z, int32 X, int32 Y) { return FString::Printf(TEXT("%s_%d_%d_%d"), K, Z, X, Y); }
	FString UrlR(int32 Z, int32 X, int32 Y) { return FString::Printf(TEXT("https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png"), Z, X, Y); }
	FString UrlS(int32 Z, int32 X, int32 Y) { return FString::Printf(TEXT("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/%d/%d/%d.jpg"), Z, Y, X); }
	bool Abre(const TArray<uint8>& D, FImage& I) { return D.Num() && FModuleManager::GetModuleChecked<IImageWrapperModule>("ImageWrapper").DecompressImage(D.GetData(), D.Num(), I) && (I.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB), I.SizeX == 256 && I.SizeY == 256); }
	/** Textura com todos os tamanhos menores, para não cintilar de longe. */
	TArray<TArray<FColor>> Reduz(TArray<FColor> A, int32 L)
	{
		TArray<TArray<FColor>> R; R.Add(MoveTemp(A)); while (L > 1) { const TArray<FColor>& G = R.Last(); const int32 M = L / 2; TArray<FColor> B; B.SetNumUninitialized(M * M); for (int32 Y = 0; Y < M; Y++) for (int32 X = 0; X < M; X++) { const FColor &P = G[2 * Y * L + 2 * X], &Q = G[2 * Y * L + 2 * X + 1], &S = G[(2 * Y + 1) * L + 2 * X], &T = G[(2 * Y + 1) * L + 2 * X + 1]; B[Y * M + X] = FColor((P.R + Q.R + S.R + T.R + 2) / 4, (P.G + Q.G + S.G + T.G + 2) / 4, (P.B + Q.B + S.B + T.B + 2) / 4, (P.A + Q.A + S.A + T.A + 2) / 4); } R.Add(MoveTemp(B)); L = M; } return R;
	}
	UTexture2D* Textura(const TArray<TArray<FColor>>& M, int32 L, bool bCor)
	{
		UTexture2D* T = UTexture2D::CreateTransient(L, L, PF_B8G8R8A8); T->SRGB = bCor; T->AddressX = T->AddressY = TA_Clamp; T->NeverStream = true; auto* D = T->GetPlatformData(); D->Mips.Empty();
		for (int32 I = 0; I < M.Num(); I++) { auto* X = new FTexture2DMipMap(L >> I, L >> I, 1); D->Mips.Add(X); X->BulkData.Lock(LOCK_READ_WRITE); FMemory::Memcpy(X->BulkData.Realloc(M[I].Num() * 4), M[I].GetData(), M[I].Num() * 4); X->BulkData.Unlock(); } T->UpdateResource(); return T;
	}
	struct FFaixa { FVector2D A, B; double Z, W; }; // pista que achata o terreno, em metros
	struct FPronto { TSharedPtr<TArray<FColor>> Cor; bool bRaso = false; TArray<FVector> V, Nm; TArray<FVector2D> Uv; TArray<int32> T; TArray<float> H; TArray<TArray<FColor>> Foto, Forma; FVector O; TArray<FVector> Pv, Pn; TArray<FVector2D> Pu, Pw; TArray<int32> Pt; /* paredão das cataratas */ bool bOk = false; };
	double Seg(const FVector2D& P, const FFaixa& F) { const FVector2D D = F.B - F.A; return (P - F.A - D * FMath::Clamp(FVector2D::DotProduct(P - F.A, D) / FMath::Max(1., D.SizeSquared()), 0., 1.)).Size(); }
	FVector DeQuadro(int32 Z, double X, double Y) { return AMundo::DeMerc(FVector2D(X, Y) / double(1 << Z)); }

	/** Queda-d'água, em metros: Canal é o fundo do cânion (W: meia largura), Bordas de onde a água cai, Cima um trecho de rio que o dado público afundou. Só é escrito em BeginPlay. */
	struct FQueda { double Topo, Base, W, Cw; TArray<TArray<FVector2D>> Canal, Bordas; TArray<FVector2D> Cima; };
	TArray<FQueda> Saltos;
	double AteLinha(const FVector2D& P, const TArray<FVector2D>& L, FVector2D* Onde = nullptr) { double D = 1e9; for (int32 I = 1; I < L.Num(); I++) { const FVector2D Q = FMath::ClosestPointOnSegment2D(P, L[I - 1], L[I]); const double E = FVector2D::Distance(P, Q); if (E < D) { D = E; if (Onde) *Onde = Q; } } return D; }
	/** Lados da malha de um quadro: o cânion das cataratas pede o dobro. */
	int32 Malha(int32 Z) { return Z >= Mais ? 128 : 64; }
	constexpr double Recuo = 33; // o terreno só sobe daqui para fora do canal: na frente fica o paredão recortado
	/** Quanto o paredão avança ou recua ali: o relevo e a água usam a mesma conta. */
	double Recorte(const FVector2D& P) { return 13 * FMath::PerlinNoise2D(P / 47.3) + 6 * FMath::PerlinNoise2D(P / 17.9); }
	/** 1 onde uma ilhota de pedra e mato corta a queda. */
	double Ilhota(const FVector2D& P) { return FMath::SmoothStep(.16, .30, FMath::PerlinNoise2D(P / 41.) + .3 * FMath::PerlinNoise2D(P / 13.)); }
	double AteCanal(const FQueda& Q, const FVector2D& P, FVector2D* Onde = nullptr) { double D = 1e9; for (const auto& L : Q.Canal) { FVector2D O; const double E = AteLinha(P, L, &O); if (E < D) { D = E; if (Onde) *Onde = O; } } return D; }
	bool Fino(int32 Z, int32 X, int32 Y) { const FVector A = DeQuadro(Z, X, Y) / 100, B = DeQuadro(Z, X + 1, Y + 1) / 100; for (const FQueda& Q : Saltos) for (const auto& L : Q.Canal) for (const FVector2D& P : L) if (P.X > A.X - 400 && P.X < B.X + 400 && P.Y > A.Y - 400 && P.Y < B.Y + 400) return true; return false; }

	/** Recifes que a foto não cobre, longe da costa: [lat, lon, lat, lon, meia largura em km]. Só é escrito em BeginPlay. */
	TArray<TArray<double>> Corais;
	bool Coral(const FVector2D& La) { for (const auto& C : Corais) { const FVector2D Es(111.2 * FMath::Cos(FMath::DegreesToRadians(La.X)), 111.2); if (Seg(FVector2D(La.Y, La.X) * Es, { FVector2D(C[1], C[0]) * Es, FVector2D(C[3], C[2]) * Es, 0, 0 }) < C[4]) return true; } return false; }
	bool SemFoto(const FColor& C) { return FMath::Abs(C.R - 24) < 4 && FMath::Abs(C.G - 44) < 4 && FMath::Abs(C.B - 77) < 4; }
	float Raso(const FColor& C) { return FMath::Clamp((C.G - C.R - 14) / 40.f, 0.f, 1.f) * FMath::Clamp((.3f * C.R + .59f * C.G + .11f * C.B - 38) / 40, 0.f, 1.f); }

	/** Lagoa de recife, tão clara na foto que a regra comum a tomava por areia. */
	bool Turq(const FColor& C) { return C.G - C.R > 40 && C.B - C.R > 32 && C.G + C.B > 260; }

	/** Acha a água de um quadro: azul ou turquesa na foto, ou lisa na cor e no relevo, e o que for da mesma cor em volta. 1 = rio ou lago, 2 = mar; o rio fica no mesmo nível, sem o ruído do radar. */
	TArray<uint8> Agua(const TArray<FColor>& C, TArray<float>& A)
	{
		constexpr int32 S = 256; TArray<uint8> W; W.SetNumZeroed(S * S); TArray<float> Fa; Fa.SetNumUninitialized(S * S); TArray<FIntVector> Ref; Ref.SetNumUninitialized(S * S); TArray<int32> Fi; auto Lum = [&](int32 I) { return .3f * C[I].R + .59f * C[I].G + .11f * C[I].B; };
		for (int32 Y = 0; Y < S; Y++) for (int32 X = 0; X < S; X++)
		{
			const int32 I = Y * S + X; float Lo = 1e9, Hi = -1e9, Ll = 1e9, Lh = -1e9; for (int32 V = FMath::Max(0, Y - 2); V <= FMath::Min(S - 1, Y + 2); V++) for (int32 U = FMath::Max(0, X - 2); U <= FMath::Min(S - 1, X + 2); U++) { const int32 Q = V * S + U; Lo = FMath::Min(Lo, A[Q]); Hi = FMath::Max(Hi, A[Q]); const float L = Lum(Q); Ll = FMath::Min(Ll, L); Lh = FMath::Max(Lh, L); }
			Fa[I] = Hi - Lo; const FColor& P = C[I]; const int32 Gr = P.G - P.R, Bg = P.B - P.G, Br = P.B - P.R; const float L = Lum(I); Ref[I] = FIntVector(Gr, Bg, int32(L));
			if (Bg > 3 && Br > 8 && L < 75 || Gr > 28 && Br > 24 && L > 52 && Bg > -14 || Turq(P)) W[I] = 1; else if (Hi - Lo < .06f && Lh - Ll < 9 && (Gr <= 11 || Gr <= 21 && Bg >= -5) && L < 110 && Br < 30) { W[I] = 1; Fi.Add(I); }
		}
		for (int32 N = 0; N < Fi.Num(); N++) { const int32 I = Fi[N], X = I % S, Y = I / S; for (const auto& [U, V] : { TPair<int32, int32>(X + 1, Y), TPair<int32, int32>(X - 1, Y), TPair<int32, int32>(X, Y + 1), TPair<int32, int32>(X, Y - 1) }) { if (U < 0 || V < 0 || U >= S || V >= S) continue; const int32 Q = V * S + U; if (W[Q] || FMath::Abs(Ref[Q].X - Ref[I].X) > 6 || FMath::Abs(Ref[Q].Y - Ref[I].Y) > 6 || FMath::Abs(Ref[Q].Z - Ref[I].Z) > 11) continue; W[Q] = 1; Ref[Q] = Ref[I]; Fi.Add(Q); } }
		TArray<bool> Vi; Vi.SetNumZeroed(S * S); for (int32 I0 = 0; I0 < S * S; I0++) if (W[I0] && !Vi[I0])
		{
			TArray<int32> G = { I0 }; Vi[I0] = true; int64 R = 0, V = 0; for (int32 N = 0; N < G.Num(); N++) { const int32 I = G[N], X = I % S, Y = I / S; R += C[I].R; V += C[I].G; for (const auto& [U, T] : { TPair<int32, int32>(X + 1, Y), TPair<int32, int32>(X - 1, Y), TPair<int32, int32>(X, Y + 1), TPair<int32, int32>(X, Y - 1) }) if (U >= 0 && T >= 0 && U < S && T < S && W[T * S + U] && !Vi[T * S + U]) { Vi[T * S + U] = true; G.Add(T * S + U); } }
			TArray<float> H, F; for (int32 I : G) { H.Add(A[I]); F.Add(Fa[I]); } H.Sort(); F.Sort(); const int32 M = G.Num() / 2; int32 Tq = 0; for (int32 I : G) Tq += Turq(C[I]); const bool bMar = R <= V && (H[M] < .5f || Tq * 5 > G.Num() && H[G.Num() / 10] < .5f); /* o relevo inventa morro dentro da lagoa */ // barrenta na foz continua sendo rio
			const uint8 Tipo = bMar ? 2 : G.Num() < 60 || F[M] > 3.2f ? 0 : 1; /* sombra em encosta engana na cor, não na inclinação */ const float Nivel = FMath::Max(1.f, H[M]); const bool bPlano = H[H.Num() * 9 / 10] - H[H.Num() / 10] < 25; for (int32 I : G) { W[I] = Tipo; if (Tipo == 1 && bPlano) A[I] = Nivel; }
		}
		Vi.Init(false, S * S); for (int32 I0 = 0; I0 < S * S; I0++) if (!W[I0] && !Vi[I0]) // furo pequeno no meio da água, no mesmo nível, é reflexo ou espuma: vira água, senão nasce árvore ali
		{
			TArray<int32> G = { I0 }; Vi[I0] = true; int32 Viz = -1; bool bBeira = false; for (int32 N = 0; N < G.Num(); N++) { const int32 I = G[N], X = I % S, Y = I / S; bBeira |= X == 0 || Y == 0 || X == S - 1 || Y == S - 1; for (const auto& [U, T] : { TPair<int32, int32>(X + 1, Y), TPair<int32, int32>(X - 1, Y), TPair<int32, int32>(X, Y + 1), TPair<int32, int32>(X, Y - 1) }) if (U >= 0 && T >= 0 && U < S && T < S) { const int32 Q = T * S + U; if (W[Q]) Viz = Q; else if (!Vi[Q]) { Vi[Q] = true; G.Add(Q); } } }
			if (bBeira || Viz < 0 || G.Num() > 150) continue; TArray<float> H; for (int32 I : G) H.Add(A[I]); H.Sort(); if (H[H.Num() / 2] < A[Viz] + 2.5f) for (int32 I : G) { W[I] = W[Viz]; A[I] = A[Viz]; }
		}
		return W;
	}

	/** Paredão de pedra em volta do cânion, com malha própria: a do terreno só tem um ponto a cada 9 m e em pé vira triângulo esticado. Segue a linha D = W (quadrados marchantes) e sobe em bancadas, com juntas e saliências. */
	void Rocha(FPronto& R, const FQueda& Q, const FIntVector& K, const TArray<float>& A, const TArray<uint8>& Molha)
	{
		constexpr int32 S = 256, Np = 26, Nt = 5; TArray<double> F; F.SetNumUninitialized((S + 1) * (S + 1)); const FVector2D O(DeQuadro(K.X, K.Y, K.Z) / 100), E = (FVector2D(DeQuadro(K.X, K.Y + 1, K.Z + 1) / 100) - O) / S;
		const FVector Ox((O.X + E.X * S / 2) * 100, (O.Y + E.Y * S / 2) * 100, 0); auto Em = [&](double X, double Y) { return O + E * FVector2D(X, Y); }; auto Fe = [&](const FVector2D& P) { return AteCanal(Q, P) - Recorte(P) - Q.W; }; for (int32 Y = 0; Y <= S; Y++) for (int32 X = 0; X <= S; X++) F[Y * (S + 1) + X] = Fe(Em(X, Y));
		auto Sai = [](const FVector2D& P, double Z) // quanto a pedra avança para dentro do cânion naquele ponto
		{
			const double B = Z / 19 + .3 * FMath::PerlinNoise2D(P / 61.), Fr = B - FMath::FloorToDouble(B); return 3.4 * FMath::PerlinNoise3D(FVector(P / 17., Z / 44)) + 3.0 * FMath::Abs(FMath::PerlinNoise3D(FVector(P / 7.3, Z / 60))) + 1.1 * FMath::PerlinNoise3D(FVector(P / 5.1, Z / 6)) + 1.2 * (1 - FMath::SmoothStep(.0, .22, Fr)) - 1.1 * FMath::SmoothStep(.78, 1., Fr);
		};
		auto Coluna = [&](const FVector2D& P)
		{
			double B = 1e9; for (const auto& L : Q.Bordas) B = FMath::Min(B, AteLinha(P, L)); 
			const FVector2D N = FVector2D(Fe(P + FVector2D(3, 0)) - Fe(P - FVector2D(3, 0)), Fe(P + FVector2D(0, 3)) - Fe(P - FVector2D(0, 3))).GetSafeNormal(), T(-N.Y, N.X); FVector2D Ko; const double D0 = AteCanal(Q, P, &Ko), Cp = FMath::Lerp(FMath::Max(3., Q.W + Recuo + 13 - D0), 8., FMath::SmoothStep(50., 170., B)); const FVector2D N0 = (P - Ko).GetSafeNormal(), T0(-N0.Y, N0.X); auto Le = [&](const FVector2D& P1, double& Ag) { const FVector2D Pc = (P1 - O) / E; const double X = FMath::Clamp(Pc.X, 0., S - 1.001), Y = FMath::Clamp(Pc.Y, 0., S - 1.001); const int32 I = int32(Y) * S + int32(X); const double U = X - int32(X), V = Y - int32(Y); Ag = FMath::BiLerp<double>(Molha[I] == 1, Molha[I + 1] == 1, Molha[I + S] == 1, Molha[I + S + 1] == 1, U, V); return FMath::BiLerp<double>(A[I], A[I + 1], A[I + S], A[I + S + 1], U, V); };
			double H = 0, bAg = 0; for (int32 J = -3; J <= 3; J++) { double G; H += Le(P + N0 * Cp + T0 * J * 9, G) / 7; bAg += G / 7; } H = FMath::Max(H, Q.Base + 1.); // média só ao longo da beira: para o lado do cânion ela pegaria o fundo
			for (int32 J = 0; J < Np; J++) { const double U = double(J) / (Np - 1), Zv = FMath::Lerp(Q.Base - 4, H - 1.6, U), Av = Sai(P, Zv), Mo = FMath::Min(1., (H - Q.Base) / 30); const FVector2D V = P + N * (-7 + 6 * U - Av * Mo + 9 * (1 - FMath::SmoothStep(80., 125., B))); const double Dt = (Sai(P + T, Zv) - Sai(P - T, Zv)) / 2, Dz = (Sai(P, Zv + 1) - Sai(P, Zv - 1)) / 2; R.Pv.Add(FVector(V, Zv) * 100 - Ox); R.Pn.Add((FVector(-N, .08) - FVector(T, 0) * Dt * Mo - FVector(0, 0, 1) * Dz * Mo).GetSafeNormal()); R.Pu.Add(FVector2D(U, B)); R.Pw.Add(FVector2D(Av, 0)); }
			static const double Ta[Nt] = { .06, .22, .5, .8, 1.15 }, Tz[Nt] = { -.5, .05, .2, .2, -.7 }; for (int32 J = 0; J < Nt; J++) { const FVector2D V = P + (J ? N0 : N) * Ta[J] * Cp; double Gm; const double Hl = Le(V, Gm); R.Pv.Add(FVector(V, FMath::Max(H + Tz[J] + (1 - bAg) * .8 * FMath::PerlinNoise2D(V / 9.), J == 4 ? Hl - .5 : Hl > Q.Base + 2 ? Hl + .12 : 0)) * 100 - Ox); R.Pn.Add(FVector(-N * (J ? .05 : .7), 1).GetSafeNormal()); R.Pu.Add(FVector2D(FMath::Lerp(1.1, .95, FMath::SmoothStep(80., 170., B)), B)); R.Pw.Add(FVector2D(0, bAg)); }
		};
		for (int32 Y = 0; Y < S; Y++) for (int32 X = 0; X < S; X++)
		{
			const double V[4] = { F[Y * (S + 1) + X], F[Y * (S + 1) + X + 1], F[(Y + 1) * (S + 1) + X + 1], F[(Y + 1) * (S + 1) + X] }; static const FVector2D Ca[4] = { { 0, 0 }, { 1, 0 }, { 1, 1 }, { 0, 1 } }; TArray<FVector2D, TInlineAllocator<4>> C; for (int32 J = 0; J < 4; J++) { const int32 M = (J + 1) % 4; if ((V[J] < 0) != (V[M] < 0)) C.Add(FMath::Lerp(Ca[J], Ca[M], V[J] / (V[J] - V[M]))); }
			for (int32 J = 0; J + 1 < C.Num(); J += 2)
			{
				if (double B = 1e9; [&] { for (const auto& L : Q.Bordas) B = FMath::Min(B, AteLinha(Em(X, Y), L)); return B > 45; }()) continue; /* só atrás da água: ao lado dela ficam os blocos do Blender e a encosta */ const int32 W = R.Pv.Num(), Nl = Np + Nt; Coluna(Em(X + C[J].X, Y + C[J].Y)); Coluna(Em(X + C[J + 1].X, Y + C[J + 1].Y)); const FVector Fc = -FVector::CrossProduct(R.Pv[W + Nl] - R.Pv[W], R.Pv[W + Np - 1] - R.Pv[W]); const bool bV = FVector::DotProduct(Fc, R.Pn[W + Np / 2]) < 0;
				for (int32 I = 0; I < Nl - 1; I++) { const int32 P0 = W + I, P1 = W + Nl + I; if (bV) R.Pt.Append({ P0, P0 + 1, P1, P1, P0 + 1, P1 + 1 }); else R.Pt.Append({ P0, P1, P0 + 1, P1, P1 + 1, P0 + 1 }); }
			}
		}
	}

	constexpr int32 Bl = 7200, Ba = 3600;
	int32 BiomaEm(const TArray<uint8>& B, const FVector2D& LaLo) { return B[FMath::Clamp(int32((90 - LaLo.X) * 20), 0, Ba - 1) * Bl + ((int32((LaLo.Y + 180) * 20) % Bl) + Bl) % Bl]; }

	/** Altitude em que acaba a mata: uns 4800 m no trópico (as queñuas dos Andes), 2500 nos Alpes, perto de zero no Ártico. */
	double AltMata(double LaA) { return 4550 * FMath::Pow(FMath::Clamp((72 - LaA) / 42, 0., 1.), 1.35) + 250; }

	/** Serra vista de muito longe, além de onde se planta: a mesma regra de Semeia() pinta copas na foto G (512) e devolve quanto cada ponto de Ag (256) tem de mata. */
	TArray<float> Copas(const FIntVector& K, const TArray<float>& A, const TArray<FColor>& Ag, TArray<FColor>& G, const TArray<FReceita>& Fl, const TArray<uint8>& Bio)
	{
		constexpr int32 S = 256; TArray<float> R; R.SetNumZeroed(S * S); const double Px = Tam(K.X) / S, Pf = Px / 2; auto Alt = [&](int32 X, int32 Y) { return A[FMath::Clamp(Y, 0, S - 1) * S + FMath::Clamp(X, 0, S - 1)]; };
		for (int32 Y = 0; Y < S; Y++) for (int32 X = 0; X < S; X++)
		{
			const FColor C = Ag[Y * S + X]; if (C.A > 60) continue; const FVector P = DeQuadro(K.X, K.Y + (X + .5) / S, K.Z + (Y + .5) / S); const FVector2D La = AMundo::LatLon(P); const FReceita& F = Fl[FMath::Min(BiomaEm(Bio, La), Fl.Num() - 1)]; if (F.Arvores.IsEmpty() || F.Mata <= 0) continue;
			const double H = Alt(X, Y), Decl = FVector2D(Alt(X + 1, Y) - Alt(X - 1, Y), Alt(X, Y + 1) - Alt(X, Y - 1)).Size() / (2 * Px), LaA = FMath::Abs(La.X), Limite = AltMata(LaA), Fica = FMath::Clamp((Limite * 1.08 - H) / (Limite * .16), 0., 1.) * FMath::Clamp((2.3 - Decl) / .4, 0., 1.);
			if (FMath::Min3(C.R, C.G, C.B) > 138 || H > 950 && P.Size2D() < 1.8e7) continue; /* neve não tem copa */ const float Lum = .3f * C.R + .59f * C.G + .11f * C.B, Verde = C.G - FMath::Max(C.R, C.B), Mata = FMath::Clamp((Verde + 3) / 6, 0.f, 1.f) * FMath::Clamp((88 - Lum) / 34, 0.f, 1.f), Solo = FMath::Clamp((205 - Lum) / 60, 0.f, 1.f), Serra = FMath::Clamp((Decl - .18) / .25, 0., 1.);
			const float Cb = FMath::Clamp(1.7f * FMath::Max(F.Mata * Mata, .45f * Serra * F.Mata * Solo), 0.f, 1.f) * Fica; if (Cb < .02f) continue; R[Y * S + X] = Cb;
			for (int32 J = 0; J < 4; J++) // cada ponto da foto é um punhado de copas: tom sorteado no mundo, igual nos quadros vizinhos
			{
				FColor& Q = G[(Y * 2 + J / 2) * 2 * S + X * 2 + J % 2]; const FVector2D W = FVector2D(P) / 100 + FVector2D(J % 2, J / 2) * Pf; const float N1 = FMath::PerlinNoise2D(W / 170) * .5f + FMath::PerlinNoise2D(W / 610) * .5f, Gr = FMath::Frac(FMath::Sin(FMath::RoundToDouble(W.X / Pf) * 12.9898 + FMath::RoundToDouble(W.Y / Pf) * 78.233) * 43758.5453), Tem = FMath::Clamp((Cb - .5f + N1 * .8f + (Gr - .5f) * .5f) * 2.5f + .5f, 0.f, 1.f);
				const FColor V = (FMath::Lerp(F.Va, F.Vb, .35f * Gr) * (.55f + .75f * Gr + .5f * N1)).ToFColor(true); Q = FColor(FMath::Lerp<float>(Q.R, V.R, Tem * .85f), FMath::Lerp<float>(Q.G, V.G, Tem * .85f), FMath::Lerp<float>(Q.B, V.B, Tem * .85f), Q.A);
			}
		}
		return R;
	}

	/** Roda fora do quadro do jogo: abre as imagens e monta relevo, normais e fotos. */
	/** O chão plano do aeroporto inteiro, 20 cm abaixo da pista. */
	void Terreiro(const FAeroporto& A, double W, TArray<FFaixa>& Fx) { const FVector2D O(A.Ini.X / 100, A.Ini.Y / 100); for (const FVector4& P : A.Plano) Fx.Add({ O + FVector2D(P.X, -P.Y), O + FVector2D(P.Z, -P.W), A.Ini.Z / 100 + .3, W }); }
	TSharedPtr<FPronto> Monta(FIntVector K, const TArray<TSharedPtr<TArray<uint8>>>& D, const TArray<FFaixa>& Fx, const TArray<FReceita>* Fl, const TArray<uint8>* Bio)
	{
		auto R = MakeShared<FPronto>(); FImage I; for (const auto& X : D) if (!X) return R; /* sem um dos quadros é melhor ficar com o nível de cima */ if (!Abre(*D[0], I)) return R; const int32 Z = K.X, S = 256, Nq = Malha(Z); TArray<float> A; A.SetNumUninitialized(S * S); { const auto P = I.AsBGRA8(); for (int32 J = 0; J < S * S; J++) A[J] = P[J].R * 256.f + P[J].G + P[J].B / 256.f - 32768; }
		for (int32 Pa : { 9, 3 }) { const TArray<float> C = A; const double Lim = Pa * Tam(Z) / S * 2.2 + 60; for (int32 Y = Pa; Y < S - Pa; Y++) for (int32 X = Pa; X < S - Pa; X++) { float Lo = 1e9, Hi = -1e9, M = 0; for (int32 Q : { -Pa, -Pa * S, Pa, Pa * S, -Pa - Pa * S, Pa - Pa * S, Pa * S - Pa, Pa * S + Pa }) { const float V = C[Y * S + X + Q]; Lo = FMath::Min(Lo, V); Hi = FMath::Max(Hi, V); M += V / 8; } const float V = C[Y * S + X]; if (V > Hi + Lim || V < Lo - Lim) A[Y * S + X] = M; } } // o dado público traz agulhas isoladas
		TArray<FColor> G; G.Init(FColor(52, 66, 44), 4 * S * S); FImage Q;
		for (int32 J = 1; J < 5; J++) if (Abre(*D[J], Q)) { const auto P = Q.AsBGRA8(); for (int32 Y = 0; Y < S; Y++) FMemory::Memcpy(&G[(Y + (J > 2 ? S : 0)) * 2 * S + ((J - 1) % 2) * S], &P[Y * S], S * 4); }
		const float Mar = Z < 10 ? -2 : -40; TArray<FColor> Ag = Reduz(TArray<FColor>(G), 2 * S)[1]; const TArray<uint8> W = Agua(Ag, A); // baixada e aterro também têm altura zero: só é mar onde a foto mostra água
		for (int32 J = 0; J < S * S; J++) { A[J] = W[J] == 2 ? Mar : W[J] ? A[J] : FMath::Max(A[J], 1.8f); Ag[J].A = W[J] == 1 ? 255 : W[J] ? 128 : 0; if (W[J] == 2 && !(J & 7)) R->bRaso |= Raso(Ag[J]) > .1f; } // de longe quem faz o mar é a própria foto
		if (!R->bRaso) R->bRaso = Coral(AMundo::LatLon(DeQuadro(Z, K.Y + .5, K.Z + .5)));
		TArray<int32> Mato; TArray<uint8> Rio1; if (Z > 12) for (const FQueda& Qd : Saltos) if (const FVector C = DeQuadro(Z, K.Y + .5, K.Z + .5) / 100; FVector2D::Distance(FVector2D(C), Qd.Canal[0][0]) < 6000) // o radar borra o cânion: aqui ele volta a ter fundo plano e parede em pé
		{
			if (Rio1.IsEmpty()) Rio1.SetNumZeroed(S * S); for (int32 Y = 0; Y < S; Y++) for (int32 X = 0; X < S; X++)
			{
				const FVector2D P = FVector2D(DeQuadro(Z, K.Y + X / 256., K.Z + Y / 256.)) / 100; float& H = A[Y * S + X]; FVector2D Ko; const double D = AteCanal(Qd, P, &Ko); double Bq = 1e9; if (D < Qd.W + 200) for (const auto& L : Qd.Bordas) Bq = FMath::Min(Bq, AteLinha(P, L)); const double Comeca = FMath::Lerp(Recuo, FMath::Min(Recuo, Recorte(P) + 6), FMath::SmoothStep(36., 58., Bq)); if (Qd.Cw > 0 && AteLinha(P, Qd.Cima) < Qd.Cw) H = FMath::Max<float>(H, Qd.Topo); if (D < Qd.W + Comeca) { H = FMath::Min<float>(H, Qd.Base); Rio1[Y * S + X] = 1; Ag[Y * S + X].A = 255; continue; }
				if (D < Qd.W + 520) for (const auto& L : Qd.Bordas) // o rio de cima, com ilhotas, até a borda: a foto mostra água onde o radar borrado vê barranco
				{
					FVector2D O; double Sl = 0; for (int32 J = 1; J < L.Num(); J++) Sl += FVector2D::Distance(L[J - 1], L[J]); const double B = AteLinha(P, L, &O); if (B > FMath::Min(500., Sl * 2) || FVector2D::DotProduct(P - Ko, O - Ko) <= 0 || B > 75 && (H < Qd.Topo - 9 || H > Qd.Topo + 4 || FMath::Abs(A[Y * S + FMath::Min(X + 1, S - 1)] - H) + FMath::Abs(A[FMath::Min(Y + 1, S - 1) * S + X] - H) > .7) /* mesma altitude mas em ladeira não é rio */) continue;
					const bool bIlha = B > 32 && D < Qd.W + 75 + 45 * FMath::PerlinNoise2D(P / 37.) /* beira do cânion ao lado da queda */ || B > 45 ? FMath::PerlinNoise2D(P / 83.) + .4 * FMath::PerlinNoise2D(P / 29.) > .30 : Ilhota(O) > .5 + (B - 15) / 55; H = Qd.Topo + (bIlha ? 1.8 : 0); if (!bIlha) { Rio1[Y * S + X] = 1; Ag[Y * S + X].A = 255; } else Mato.Add(Y * S + X); break;
				}
				if (D < Qd.W + 200) { const double B = Bq, Mt = FMath::SmoothStep(50., 170., B), Lr = 10 + Mt * FMath::Clamp((H - Qd.Base) * 1.15, 0., 120.) * (1 + .5 * FMath::PerlinNoise2D(P / 57.)); /* longe das quedas a encosta desce coberta de mata, sem muro */ if (Rio1[Y * S + X] == 0) { if (D < Qd.W + Comeca + 10 + Lr || Ag[Y * S + X].A) Mato.Add(Y * S + X); Rio1[Y * S + X] = 2; } H = FMath::Lerp(Qd.Topo, H, FMath::SmoothStep(70., 150., B)); H = FMath::Lerp(FMath::Min<double>(H, Qd.Base), H, FMath::Clamp((D - Qd.W - Comeca) / Lr, 0., 1.)); } // o degrau fica escondido atrás do paredão de Rocha()
			}
		}
		for (int32 J : Mato) { Ag[J] = FColor(24, 46, 22, 0); for (int32 Qp : { 0, 1, 2 * S, 2 * S + 1 }) G[(J / S) * 4 * S + (J % S) * 2 + Qp] = FColor(38, 58, 26); }
		if (Z >= Mais && Rio1.Num()) for (const FQueda& Qd : Saltos) if (const FVector C = DeQuadro(Z, K.Y + .5, K.Z + .5) / 100; FVector2D::Distance(FVector2D(C), Qd.Canal[0][0]) < 6000) Rocha(*R, Qd, K, A, Rio1);
		if (Z > 9) for (int32 J = 0; J < S * S; J++) if (Ag[J].A == 0) // encosta que já veio na sombra na foto é quase azul: virava mancha de mar, sem árvore
		{
			auto Clareia = [](FColor& C) { const float Lu = .3f * C.R + .59f * C.G + .11f * C.B, V = FMath::Clamp((9 + C.B - C.G) / 12.f, 0.f, 1.f) * FMath::Clamp((62 - Lu) / 24, 0.f, 1.f); C = FColor(FMath::Lerp<float>(C.R, C.R / 2 + 30, V), FMath::Lerp<float>(C.G, C.G / 2 + 42, V), FMath::Lerp<float>(C.B, C.B / 4 + 16, V), C.A); const float Vn = FMath::Clamp((C.B - C.R - 8) / 22.f, 0.f, 1.f) * FMath::Clamp((Lu - 62) / 30, 0.f, 1.f), Cl = FMath::Min(Lu * 1.35f, FMath::Max(Lu, 205.f)); /* neve na sombra vem azul: volta a ser branca */ C = FColor(FMath::Lerp<float>(C.R, Cl * .97f, Vn), FMath::Lerp<float>(C.G, Cl, Vn), FMath::Lerp<float>(C.B, Cl * 1.03f, Vn), C.A); };
			Clareia(Ag[J]); for (int32 Qp : { 0, 1, 2 * S, 2 * S + 1 }) Clareia(G[(J / S) * 4 * S + (J % S) * 2 + Qp]);
		}
		if (Z > 12 && Ag.ContainsByPredicate([](const FColor& C) { return C.A == 255; })) for (int32 J = 0; J < S * S; J++) // ilha com a cor escura do rio parece mata alagada; espuma e pedra na foto viram areia por cima da água
		{
			const bool bAg = Ag[J].A > 60; if (bAg && Rio1.IsEmpty()) continue; for (int32 Qp : { 0, 1, 2 * S, 2 * S + 1 }) { FColor& C = G[(J / S) * 4 * S + (J % S) * 2 + Qp]; const float Lu = .3f * C.R + .59f * C.G + .11f * C.B; if (bAg && Lu > 46) C = FColor(C.R * 22 / Lu + 12, C.G * 26 / Lu + 18, C.B * 24 / Lu + 18); else if (!bAg && Lu < 60 && C.B - C.G >= -9) C = FColor(C.R / 2 + 30, C.G / 2 + 42, C.B / 4 + 16); }
		}
		TArray<float> Cb; if (Z > 9 && Z < Fundo && Fl && Bio) Cb = Copas(K, A, Ag, G, *Fl, *Bio); // estes níveis só aparecem a mais de uns 15 km
		const FVector P0 = DeQuadro(Z, K.Y, K.Z), P1 = DeQuadro(Z, K.Y + 1, K.Z + 1); R->O = FVector((P0.X + P1.X) / 2, (P0.Y + P1.Y) / 2, 0); const double Cel = (P1.X - P0.X) / 100 / Nq; TArray<FFaixa> Perto; for (const FFaixa& F : Fx) if (Seg(FVector2D(R->O.X, R->O.Y) / 100, F) < Cel * Nq + 3000) Perto.Add(F);
		R->H.SetNumUninitialized((Nq + 1) * (Nq + 1)); auto Alt = [&](int32 X, int32 Y) { return A[FMath::Clamp(Y, 0, S - 1) * S + FMath::Clamp(X, 0, S - 1)]; };
		for (int32 Y = 0; Y <= Nq; Y++) for (int32 X = 0; X <= Nq; X++)
		{
			FVector P = DeQuadro(Z, K.Y + double(X) / Nq, K.Z + double(Y) / Nq); double H = Alt(X * S / Nq, Y * S / Nq); if (Z > 9) for (const FFaixa& F : Perto) { const double T = FMath::SmoothStep(F.W + Cel * 1.5, F.W + 500 + Cel * 4, Seg(FVector2D(P.X, P.Y) / 100, F)); H = FMath::Lerp(F.Z - .5, H, T); } // chão plano em volta da pista
			R->H[Y * (Nq + 1) + X] = H; P.Z = H * 100; R->V.Add(P - R->O); R->Uv.Add(FVector2D(X, Y) / Nq);
		}
		const int32 L = Nq + 1; for (int32 Y = 0; Y < L; Y++) for (int32 X = 0; X < L; X++) { const double Gx = (R->H[Y * L + FMath::Min(X + 1, Nq)] - R->H[Y * L + FMath::Max(X - 1, 0)]) / (2 * Cel), Gy = (R->H[FMath::Min(Y + 1, Nq) * L + X] - R->H[FMath::Max(Y - 1, 0) * L + X]) / (2 * Cel); R->Nm.Add(FVector(-Gx, -Gy, 1).GetSafeNormal()); }
		auto Fora = [&](int32 X, int32 Y) { if (Z < Corte) return false; const double E = double(1 << 14 >> Z), Mx = (K.Y + (X + .5) / Nq) * E, My = (K.Z + (Y + .5) / Nq) * E; return Mx > Furo.Min.X && Mx < Furo.Max.X && My > Furo.Min.Y && My < Furo.Max.Y; };
		for (int32 Y = 0; Y < Nq; Y++) for (int32 X = 0; X < Nq; X++) { if (Fora(X, Y)) continue; const int32 P = Y * L + X; R->T.Append({ P, P + L, P + L + 1, P, P + L + 1, P + 1 }); }
		auto Saia = [&](int32 P, int32 Q) { const int32 B = R->V.Num(); for (int32 J : { P, Q }) { const FVector V = R->V[J], M = R->Nm[J]; const FVector2D U = R->Uv[J]; R->V.Add(V - FVector(0, 0, FMath::Max(30., Cel * .35) * 100)); R->Nm.Add(M); R->Uv.Add(U); } R->T.Append({ P, Q, B, Q, B + 1, B, P, B, Q, Q, B, B + 1 }); }; // borda que desce e esconde a emenda entre níveis
		for (int32 J = 0; J < Nq; J++) { if (!Fora(J, 0)) Saia(J, J + 1); if (!Fora(J, Nq - 1)) Saia(Nq * L + J, Nq * L + J + 1); if (!Fora(0, J)) Saia(J * L, J * L + L); if (!Fora(Nq - 1, J)) Saia(J * L + Nq, J * L + L + Nq); }
		TArray<FColor> F; F.SetNumUninitialized(S * S); const double Px = Cel * Nq / S; for (int32 Y = 0; Y < S; Y++) for (int32 X = 0; X < S; X++) { double Gx = (Alt(X + 1, Y) - Alt(X - 1, Y)) / (Px * 2), Gy = (Alt(X, Y + 1) - Alt(X, Y - 1)) / (Px * 2); if (Alt(X + 1, Y) < 0 || Alt(X - 1, Y) < 0 || Alt(X, Y + 1) < 0 || Alt(X, Y - 1) < 0) Gx = Gy = 0; if (Cb.Num() && Cb[Y * S + X] > 0) { const uint32 Hs = HashCombine(GetTypeHash(X + K.Y * S), GetTypeHash(Y + K.Z * S)); Gx += (int32(Hs & 255) - 128) / 128. * .45 * Cb[Y * S + X]; Gy += (int32(Hs >> 8 & 255) - 128) / 128. * .45 * Cb[Y * S + X]; } /* copa é crespa: pega luz e sombra */ const FVector M = FVector(-Gx, -Gy, 1).GetSafeNormal(); F[Y * S + X] = FColor(M.X * 127 + 128, M.Y * 127 + 128, (Rio1.Num() && Rio1[Y * S + X] ? Rio1[Y * S + X] == 1 : W[Y * S + X] == 1) ? 255 : 0); } R->Forma = Reduz(MoveTemp(F), S);
		R->Foto = Reduz(MoveTemp(G), 2 * S); if (Z > 9) R->Cor = MakeShared<TArray<FColor>>(MoveTemp(Ag)); R->bOk = true; return R;
	}
}

FVector2D AMundo::LatLon(const FVector& P) { return FVector2D(La0 - P.Y / 100 / Ky, Lo0 + P.X / 100 / Kx); }
FVector2D AMundo::Merc(const FVector& P) { const FVector2D L = LatLon(P); return FVector2D((L.Y + 180) / 360, (1 - FMath::Loge(FMath::Tan(PI / 4 + FMath::DegreesToRadians(FMath::Clamp(L.X, -85., 85.)) / 2)) / PI) / 2); }
FVector AMundo::DeMerc(const FVector2D& M) { const double La = FMath::RadiansToDegrees(FMath::Atan(FMath::Sinh(PI * (1 - 2 * M.Y)))), Lo = M.X * 360 - 180; return FVector((Lo - Lo0) * Kx, (La0 - La) * Ky, 0) * 100; }
bool AMundo::NoRio(const FVector& P) const { const FVector2D M = Merc(P) * 16384; return M.X > Furo.Min.X && M.X < Furo.Max.X && M.Y > Furo.Min.Y && M.Y < Furo.Max.Y; }

AMundo::AMundo() { PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz")); }

void AMundo::BeginPlay()
{
	Super::BeginPlay(); FModuleManager::LoadModuleChecked<IImageWrapperModule>("ImageWrapper"); LerFlora(); LerBelezas(); Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Mundo.M_Mundo")); if (!Material) UE_LOG(LogTemp, Error, TEXT("HZ sem M_Mundo"));
	auto Le = [](const TCHAR* F) { FString T; TSharedPtr<FJsonObject> J; if (FFileHelper::LoadFileToString(T, *(FPaths::ProjectContentDir() / TEXT("Dados/mapa") / F))) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), J); if (!J) UE_LOG(LogTemp, Error, TEXT("HZ sem mapa/%s"), F); return J; };
	if (const auto J = Le(TEXT("grade.json"))) { const int32 X = J->GetIntegerField(TEXT("X0")), Y = J->GetIntegerField(TEXT("Y0")); Furo = FIntRect(X, Y, X + J->GetIntegerField(TEXT("w")) / 256, Y + J->GetIntegerField(TEXT("h")) / 256); }
	if (const auto J = Le(TEXT("aeroportos.json")))
	{
		DoMenu = J->GetIntegerField(TEXT("menu")); for (auto& X : J->GetArrayField(TEXT("lista"))) { const auto& A = X->AsArray(); const double Z = FMath::Max(2., A[7]->AsNumber()) * 100; Aeroportos.Add({ A[0]->AsString(), A[1]->AsString(), A[2]->AsString(), FVector(A[3]->AsNumber() * 100, -A[4]->AsNumber() * 100, Z), FVector(A[5]->AsNumber() * 100, -A[6]->AsNumber() * 100, Z), A[8]->AsNumber(), int32(A[9]->AsNumber()) }); }
		if (const auto M = Le(TEXT("aero.json"))) for (FAeroporto& A : Aeroportos) { const TSharedPtr<FJsonObject>* Q; if (!M->TryGetObjectField(A.Sigla, Q)) continue; auto Pega = [&](const TCHAR* N, TArray<FVector4>& P) { for (auto& X : (*Q)->GetArrayField(N)) { const auto& V = X->AsArray(); P.Add(FVector4(V[0]->AsNumber(), V[1]->AsNumber(), V[2]->AsNumber(), V[3]->AsNumber())); } }; Pega(TEXT("plano"), A.Plano); int32 Gk; if ((*Q)->TryGetNumberField(TEXT("gen"), Gk)) { const auto& Em = (*Q)->GetArrayField(TEXT("em")); A.Obra = FString::Printf(TEXT("GEN%d"), Gk); A.ObraEm = FVector(Em[0]->AsNumber(), Em[1]->AsNumber(), Em[2]->AsNumber()); for (auto& X : M->GetArrayField(TEXT("GEN"))[Gk]->AsArray()) { const auto& V = X->AsArray(); A.Partes.Add(FVector4(V[0]->AsNumber(), V[1]->AsNumber(), V[2]->AsNumber(), V[3]->AsNumber())); } } else { A.Obra = A.Sigla; Pega(TEXT("ins"), A.Partes); } }
	}
	for (TActorIterator<AStaticMeshActor> I(GetWorld()); I; ++I)
	{
		auto* C = I->GetStaticMeshComponent(); const FString M = C && C->GetStaticMesh() ? C->GetStaticMesh()->GetName() : FString(); if (M.StartsWith(TEXT("Longe"))) { I->SetActorHiddenInGame(true); I->SetActorEnableCollision(false); } // o horizonte antigo parava a 90 km
		else if (M == TEXT("Agua")) { Mar = C; C->SetMobility(EComponentMobility::Movable); MatMar = C->CreateDynamicMaterialInstance(0); }
	}
	for (TObjectIterator<USkyAtmosphereComponent> I; I; ++I) if (I->GetWorld() == GetWorld()) { I->SetMobility(EComponentMobility::Movable); I->TransformMode = ESkyAtmosphereTransformMode::PlanetTopAtComponentTransform; I->MarkRenderStateDirty(); }
	// o que já foi baixado fica no disco; passou de 800 MB, sai o mais antigo
	Async(EAsyncExecution::ThreadPool, [D = FPaths::ProjectSavedDir() / TEXT("Mapa")] { auto& F = IFileManager::Get(); TArray<FString> L; F.FindFiles(L, *(D / TEXT("*")), true, false); TArray<TPair<FDateTime, FString>> O; int64 S = 0; for (const FString& X : L) { S += F.FileSize(*(D / X)); O.Emplace(F.GetTimeStamp(*(D / X)), X); } O.Sort([](auto& A, auto& B) { return A.Key < B.Key; }); for (const auto& X : O) { if (S < 800000000) break; S -= F.FileSize(*(D / X.Value)); F.Delete(*(D / X.Value)); } });
}

void AMundo::Pegar(const FString& Arq, const FString& Url, TFunction<void(TSharedPtr<FDados>)> Fim)
{
	TWeakObjectPtr<AMundo> Eu(this); Async(EAsyncExecution::ThreadPool, [=]
	{
		auto D = MakeShared<FDados>(); const FString Ext = FPaths::GetExtension(Url), Disco = FPaths::ProjectSavedDir() / TEXT("Mapa") / Arq; static const FString Fixo = FPaths::ProjectContentDir() / TEXT("Dados/mapa/t/");
		const bool bTem = FPaths::FileExists(Fixo + Arq) ? FFileHelper::LoadFileToArray(*D, *(Fixo + Arq)) : FPaths::FileExists(Disco) && FFileHelper::LoadFileToArray(*D, *Disco) && D->Num() > 100;
		AsyncTask(ENamedThreads::GameThread, [=]
		{
			if (!Eu.IsValid()) return; if (bTem) return Fim(D);
			Eu->Fila.Add([=]
			{
				Eu->Abertos++; auto R = FHttpModule::Get().CreateRequest(); R->SetURL(Url); R->SetHeader(TEXT("User-Agent"), TEXT("flight-sim/1.0")); R->SetTimeout(20);
				R->OnProcessRequestComplete().BindLambda([=](FHttpRequestPtr, FHttpResponsePtr S, bool bFoi)
				{
					if (!Eu.IsValid()) return; Eu->Abertos--; Eu->bSemRede = !bFoi; if (!bFoi || !S || S->GetResponseCode() != 200) { Fim(nullptr); return Eu->Soltar(); }
					auto X = MakeShared<FDados>(S->GetContent()); Async(EAsyncExecution::ThreadPool, [X, Disco] { FFileHelper::SaveArrayToFile(*X, *(Disco + TEXT(".p"))); IFileManager::Get().Move(*Disco, *(Disco + TEXT(".p")), true); }); Fim(X); Eu->Soltar();
				}); if (!R->ProcessRequest()) { Eu->Abertos--; Fim(nullptr); }
			}); Eu->Soltar();
		});
	});
}

void AMundo::Soltar() { while (Abertos < Simultaneos && Fila.Num()) { auto F = MoveTemp(Fila[0]); Fila.RemoveAt(0); F(); } }

void AMundo::Carregar(const FIntVector& K)
{
	FPedaco& P = Pedacos.FindOrAdd(K); P.Estado = 1; const int32 Z = K.X, X = K.Y, Y = K.Z; auto D = MakeShared<TArray<TSharedPtr<FDados>>>(); D->SetNum(5); auto Restam = MakeShared<int32>(5); TWeakObjectPtr<AMundo> Eu(this);
	auto Fim = [=]
	{
		TArray<FFaixa> Fx; if (Z > 9) for (const FAeroporto& A : Eu->Aeroportos) if (FMath::Abs(A.Ini.X - DeQuadro(Z, X + .5, Y).X) < 8e6) Fx.Add({ FVector2D(A.Ini.X, A.Ini.Y) / 100, FVector2D(A.Fim.X, A.Fim.Y) / 100, A.Ini.Z / 100 + (A.Plano.Num() ? .3 : 0), A.Largura / 2 + 80 }), Terreiro(A, 280, Fx);
		Async(EAsyncExecution::ThreadPool, [=, Fl = Eu->Flora, Bio = Eu->Biomas, Fx = MoveTemp(Fx)] { auto R = Monta(K, *D, Fx, Fl.Get(), Bio.Get()); AsyncTask(ENamedThreads::GameThread, [=] { if (Eu.IsValid()) Eu->Prontos.Add([=]
		{
			FPedaco* Q = Eu->Pedacos.Find(K); if (!Q) return; if (!R->bOk || !Eu->Material) { if ((*D)[0]) IFileManager::Get().Delete(*(FPaths::ProjectSavedDir() / TEXT("Mapa") / Nome(TEXT("r"), Z, X, Y)), false, true, true); /* pode ser arquivo estragado */ Q->Estado = 0; Q->Tentar = Eu->Agora + 20; return; }
			auto* C = NewObject<UProceduralMeshComponent>(Eu.Get()); C->SetupAttachment(Eu->RootComponent); C->bUseAsyncCooking = true; C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetVisibility(false); C->SetWorldLocation(R->O); C->RegisterComponent(); C->CreateMeshSection(0, R->V, R->T, R->Nm, R->Uv, {}, {}, false); if (R->Pt.Num()) { C->CreateMeshSection(1, R->Pv, R->Pt, R->Pn, R->Pu, R->Pw, {}, {}, {}, {}, false); C->SetMaterial(1, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Paredao.M_Paredao"))); }
			Q->Foto = Textura(R->Foto, 512, true); Q->Forma = Textura(R->Forma, 256, false); auto* M = UMaterialInstanceDynamic::Create(Eu->Material, C); M->SetTextureParameterValue(TEXT("Sat"), Q->Foto); M->SetTextureParameterValue(TEXT("Fo"), Q->Forma); M->SetScalarParameterValue(TEXT("Esc"), FMath::Pow(2.f, float(Fundo - Z))); C->SetMaterial(0, M); Q->Malha = C; Q->H = MoveTemp(R->H); Q->Cor = R->Cor; Q->bRaso = R->bRaso; Q->Estado = 2;
		}); }); });
	};
	auto Chega = [=](int32 I) { return [=](TSharedPtr<FDados> B) { (*D)[I] = B; if (--*Restam == 0) Fim(); }; };
	Pegar(Nome(TEXT("r"), Z, X, Y), UrlR(Z, X, Y), Chega(0));
	for (int32 I = 0; I < 4; I++) Pegar(Nome(TEXT("s"), Z + 1, 2 * X + I % 2, 2 * Y + I / 2), UrlS(Z + 1, 2 * X + I % 2, 2 * Y + I / 2), Chega(1 + I));
}

/** Desce na árvore até o detalhe que a distância pede. Só troca o pedaço grande pelos quatro menores quando todos chegaram: nunca abre buraco. */
bool AMundo::Visita(int32 Z, int32 X, int32 Y, bool bMostra)
{
	const int32 E = Z > 14 ? 0 : 1 << (14 - Z); if (X * E >= Furo.Min.X && (X + 1) * E <= Furo.Max.X && Y * E >= Furo.Min.Y && (Y + 1) * E <= Furo.Max.Y) return true; // inteiro dentro do Rio detalhado
	const FIntVector K(Z, X, Y); FPedaco& P = Pedacos.FindOrAdd(K); P.Visto = Agora; const bool bTem = P.bPronto(); if (P.Estado == 0 && Agora > P.Tentar) Quer.Add(K);
	const FVector A = DeQuadro(Z, X, Y), B = DeQuadro(Z, X + 1, Y + 1); const double Dx = FMath::Max3(A.X - Foco.X, Foco.X - B.X, 0.), Dy = FMath::Max3(A.Y - Foco.Y, Foco.Y - B.Y, 0.), D = FVector(Dx, Dy, Foco.Z * .8).Size() / 100, Lado = (B.X - A.X) / 100;
	const bool bToca = X * E < Furo.Max.X && (X + 1) * E > Furo.Min.X && Y * E < Furo.Max.Y && (Y + 1) * E > Furo.Min.Y;
	if (Z >= Fundo ? Z < Mais && D < 3 * Lado && Fino(Z, X, Y) : (D < Alcance * Lado || bToca && Z < Corte))
	{
		bool bTodos = true; for (int32 I = 0; I < 4; I++) { const FIntVector C(Z + 1, 2 * X + I % 2, 2 * Y + I / 2); const int32 F = E / 2; if (C.Y * F >= Furo.Min.X && (C.Y + 1) * F <= Furo.Max.X && C.Z * F >= Furo.Min.Y && (C.Z + 1) * F <= Furo.Max.Y) continue; FPedaco& Q = Pedacos.FindOrAdd(C); Q.Visto = Agora; if (!Q.bPronto()) { bTodos = false; Falta++; if (Q.Estado == 0 && Agora > Q.Tentar) Quer.Add(C); } }
		if (bTodos) { for (int32 I = 0; I < 4; I++) Visita(Z + 1, 2 * X + I % 2, 2 * Y + I / 2, bMostra); return true; }
	}
	if (bTem && bMostra && !(bToca && Z < Corte)) Mostra.Add(K); return bTem; // o pedaço grande que encosta no Rio não tem o buraco: taparia a cidade
}

void AMundo::Tick(float Dt)
{
	Super::Tick(Dt); Agora += Dt; for (int32 I = 0; I < 2 && Prontos.Num(); I++) { auto F = MoveTemp(Prontos[0]); Prontos.RemoveAt(0); F(); } // no máximo dois por quadro, para não engasgar
	if (Agora < Prox) return; Prox = Agora + .2; Quer.Reset(); Mostra.Reset(); Falta = 0;
	const FVector2D C = Merc(Foco) * (1 << Raiz); for (int32 J = -1; J < 2; J++) for (int32 I = -1; I < 2; I++) { const int32 Y = FMath::FloorToInt(C.Y) + J, X = FMath::FloorToInt(C.X) + I; if (Y >= 0 && Y < 1 << Raiz && X >= 0 && X < 1 << Raiz) Visita(Raiz, X, Y, true); }
	for (int32 Z = Raiz + 1; Z <= Fundo && !NoRio(Foco); Z++) { const FVector2D M = Merc(Foco) * (1 << (Z - 1)); for (int32 I = 0; I < 4; I++) { const FIntVector K(Z, 2 * FMath::FloorToInt(M.X) + I % 2, 2 * FMath::FloorToInt(M.Y) + I / 2); FPedaco& P = Pedacos.FindOrAdd(K); P.Visto = Agora; if (P.Estado == 0 && Agora > P.Tentar) Quer.AddUnique(K); } } // o caminho inteiro até o chão de uma vez: nível por nível, a primeira visita levava minutos
	int32 Ativos = 0; for (auto& X : Pedacos) if (X.Value.Estado == 1) Ativos++;
	TMap<FIntVector, double> Pr; for (const FIntVector& K : Quer) { const FVector A = DeQuadro(K.X, K.Y, K.Z), B = DeQuadro(K.X, K.Y + 1, K.Z + 1); Pr.Add(K, FVector2D(FMath::Max3(A.X - Foco.X, Foco.X - B.X, 0.), FMath::Max3(A.Y - Foco.Y, Foco.Y - B.Y, 0.)).Size() / (B.X - A.X) + K.X * .001); } Quer.Sort([&](const FIntVector& A, const FIntVector& B) { return Pr[A] < Pr[B]; }); // primeiro o que ocupa mais da vista: o caminho até o chão logo abaixo
	for (const FIntVector& K : Quer) { if (Ativos >= 12) break; if (Pedacos[K].Estado == 0) { Carregar(K); Ativos++; } }
	for (auto I = Pedacos.CreateIterator(); I; ++I) { FPedaco& P = I->Value; if (P.Malha) { const bool bV = Mostra.Contains(I->Key); if (P.Malha->IsVisible() != bV) P.Malha->SetVisibility(bV); } if (P.Estado != 1 && Agora - P.Visto > 25) { if (P.Malha) P.Malha->DestroyComponent(); I.RemoveCurrent(); } }
	for (auto I = Quadros.CreateIterator(); I; ++I) if (I->Value.Estado != 1 && Agora - I->Value.Visto > 30) I.RemoveCurrent();
	Plantar(); Quedas(); Recifes();
	for (int32 I = 0; I < Aeroportos.Num(); I++) { const double D = FVector::Dist2D(Aeroportos[I].Ini, Foco); if (D < 6e6 && !Pistas.Contains(I)) { Pista(Aeroportos[I]); Patio(I); } else if (D > 9e6) if (auto* Q = Pistas.Find(I)) { if (*Q) { TArray<USceneComponent*> Fi; (*Q)->GetChildrenComponents(true, Fi); for (auto* X : Fi) X->DestroyComponent(); (*Q)->DestroyComponent(); } Pistas.Remove(I); } }
	// o céu e o mar acompanham: sem isto, longe do Rio a câmera ficaria acima da atmosfera e fora da água
	if (FVector2D::Distance(CeuEm, FVector2D(Foco)) > 200000) { CeuEm = FVector2D(Foco); for (TObjectIterator<USkyAtmosphereComponent> I; I; ++I) if (I->GetWorld() == GetWorld()) I->SetWorldLocation(FVector(CeuEm, 0)); for (TObjectIterator<USkyLightComponent> I; I; ++I) if (I->GetWorld() == GetWorld()) I->SetWorldLocation(FVector(CeuEm, 50000)); /* fora do ar do planeta ela mede tudo preto */ }
	{ static const float Mi = [] { float V = .1f; FParse::Value(FCommandLine::Get(), TEXT("HzAr="), V); return V; }(); const float Ar = FMath::Lerp(1.f, Mi, float(FMath::SmoothStep(100000., 700000., Foco.Z))); if (FMath::Abs(Ar - ArEm) > .01f) { ArEm = Ar; for (TObjectIterator<USkyAtmosphereComponent> I; I; ++I) if (I->GetWorld() == GetWorld()) I->SetAerialPespectiveViewDistanceScale(Ar); } } // visto do alto, o azul do ar cobria a terra inteira
	{ // a base das nuvens fica acima do chão da região: numa cordilheira elas atravessavam a mata
		double So = 0; int32 Nc = 0; for (int32 I = 0; I < 9; I++) if (const auto H = Chao(FVector(Foco.X + (I % 3 - 1) * 9e5, Foco.Y + (I / 3 - 1) * 9e5, 0)); H.IsSet()) { So += FMath::Max(0., *H); Nc++; }
		const double Quer1 = 1.7 + (Nc ? So / Nc / 1000 : 0), Dif = Quer1 - BaseNuvem; if (Nc && FMath::Abs(Dif) > .02) { BaseNuvem = FMath::Abs(Dif) > 1.2 || Agora < 15 ? Quer1 : BaseNuvem + FMath::Clamp(Dif, -.006, .006); for (TObjectIterator<UVolumetricCloudComponent> I; I; ++I) if (I->GetWorld() == GetWorld()) I->SetLayerBottomAltitude(float(BaseNuvem)); }
	}
	if (Mar) { const double Pa = 2e6; FVector L = Foco.Size2D() < 4e6 ? FVector::ZeroVector : FVector(FMath::RoundToDouble(Foco.X / Pa) * Pa, FMath::RoundToDouble(Foco.Y / Pa) * Pa, 0); if (!Mar->GetComponentLocation().Equals(L, 1)) { Mar->SetWorldLocation(L); RasoDe = 0; if (MatMar) MatMar->SetVectorParameterValue(TEXT("Mar"), FLinearColor(FMath::Fmod(L.X / 100, 200000.), FMath::Fmod(L.Y / 100, 200000.), L.IsZero() ? 0 : 1)); } }
}

int32 AMundo::Detalhe(const FVector& P) const { FIntVector K; return NoRio(P) || bSemRede ? Fundo : Acha(P, K) ? K.X : 0; }

FPedaco* AMundo::Acha(const FVector& P, FIntVector& K) const
{
	const FVector2D M = Merc(P); for (int32 Z = Mais; Z >= Raiz; Z--) { K = FIntVector(Z, FMath::FloorToInt(M.X * (1 << Z)), FMath::FloorToInt(M.Y * (1 << Z))); if (Mostra.Contains(K)) if (auto* Q = const_cast<AMundo*>(this)->Pedacos.Find(K); Q && Q->bPronto()) return Q; } return nullptr;
}

TOptional<double> AMundo::Chao(const FVector& P, FVector* Normal) const
{
	FIntVector K; if (NoRio(P)) return {}; const FPedaco* Q = Acha(P, K); if (!Q || K.X < 9 && !bSemRede) return {}; /* longe demais do detalhe para servir de chão */ const int32 Nq = Malha(K.X); const FVector2D M = (Merc(P) * (1 << K.X) - FVector2D(K.Y, K.Z)) * Nq; const int32 X = FMath::Clamp(int32(M.X), 0, Nq - 1), Y = FMath::Clamp(int32(M.Y), 0, Nq - 1), L = Nq + 1; const double U = M.X - X, V = M.Y - Y; const float A = Q->H[Y * L + X], B = Q->H[Y * L + X + 1], C = Q->H[Y * L + L + X], D = Q->H[Y * L + L + X + 1];
	const double Gx = U > V ? B - A : D - C, Gy = U > V ? D - B : C - A, Cel = Tam(K.X) / Nq; if (Normal) *Normal = FVector(-Gx / Cel, -Gy / Cel, 1).GetSafeNormal(); double H = A + Gx * U + Gy * V; // os mesmos dois triângulos da malha
	for (const auto& I : Pistas) { const FAeroporto& W = Aeroportos[I.Key]; if (Seg(FVector2D(P) / 100, { FVector2D(W.Ini) / 100, FVector2D(W.Fim) / 100, 0, 0 }) < W.Largura / 2) { H = W.Ini.Z / 100; if (Normal) *Normal = FVector::UpVector; } else if (W.Plano.Num() && H < W.Ini.Z / 100 - .06 && H > W.Ini.Z / 100 - .5) { TArray<FFaixa> Fx; Terreiro(W, 250, Fx); if (Fx.ContainsByPredicate([&](const FFaixa& F) { return Seg(FVector2D(P) / 100, F) < F.W; })) H = W.Ini.Z / 100 - .06; } /* pátio e pista de táxi */ } return H;
}

void AMundo::Pista(const FAeroporto& A)
{
	auto* C = NewObject<UProceduralMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetWorldLocation(A.Ini); C->RegisterComponent(); const FVector D = (A.Fim - A.Ini).GetSafeNormal2D(), S(-D.Y, D.X, 0); const double L = FVector::Dist2D(A.Ini, A.Fim) / 100, W = A.Largura;
	TArray<FVector> V; TArray<FVector2D> U, U1; TArray<int32> T; for (int32 I = 0; I < 2; I++) for (int32 J : { -1, 1 }) { V.Add((D * L * I + S * J * W / 2) * 100); U.Add(FVector2D(J * W / 2, L * I)); U1.Add(FVector2D(W, L)); } T = { 0, 1, 3, 0, 3, 2, 0, 3, 1, 0, 2, 3 }; TArray<FVector> Nm; Nm.Init(FVector::UpVector, 4); TArray<FProcMeshTangent> Tg; Tg.Init(FProcMeshTangent(S, false), 4);
	C->CreateMeshSection(0, V, T, Nm, U, U1, {}, {}, {}, Tg, false); C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Pista.M_Pista"))); Pistas.Add(Aeroportos.IndexOfByPredicate([&](const FAeroporto& X) { return &X == &A; }), C);
}

void AMundo::Patio(int32 I)
{
	const FAeroporto& A = Aeroportos[I]; if (!A.Plano.Num()) return; static const TCHAR* const Kit[] = { TEXT("a320"), TEXT("b777"), TEXT("e195"), TEXT("atr"), TEXT("carrinhos"), TEXT("escada"), TEXT("caminhao"), TEXT("mastro") }; constexpr int32 Nk = UE_ARRAY_COUNT(Kit);
	TArray<FSoftObjectPath> L{ FSoftObjectPath(FString::Printf(TEXT("/Game/Aeroportos/%s.%s"), *A.Obra, *A.Obra)) }; for (const TCHAR* K : Kit) L.Add(FSoftObjectPath(FString::Printf(TEXT("/Game/Aeroportos/Kit/%s.%s"), K, K))); TWeakObjectPtr<AMundo> Eu(this);
	UAssetManager::GetStreamableManager().RequestAsyncLoad(L, [=]
	{
		auto* Pai = Eu.IsValid() ? Eu->Pistas.Find(I) : nullptr; if (!Pai || !*Pai) return; const FAeroporto& W = Eu->Aeroportos[I]; auto* M = Cast<UStaticMesh>(L[0].ResolveObject()); if (!M) { UE_LOG(LogTemp, Error, TEXT("HZ sem aeroporto %s %s"), *W.Sigla, *W.Obra); return; }
		auto Nasce = [&](UStaticMeshComponent* C, UStaticMesh* S) { C->SetupAttachment(*Pai); C->SetRelativeLocationAndRotation(FVector(W.ObraEm.X, -W.ObraEm.Y, 0) * 100, FRotator(0, -W.ObraEm.Z, 0)); C->SetStaticMesh(S); C->SetCollisionProfileName(TEXT("BlockAll")); C->SetAffectDistanceFieldLighting(false); C->RegisterComponent(); }; Nasce(NewObject<UStaticMeshComponent>(Eu.Get()), M);
		for (int32 K = 0; K < Nk; K++) { TArray<FTransform> T; for (const FVector4& P : W.Partes) if (int32(P.X) == K) T.Add(FTransform(FRotator(0, -P.W, 0), FVector(P.Y, -P.Z, -.06) * 100)); if (auto* S = Cast<UStaticMesh>(L[K + 1].ResolveObject()); S && T.Num()) { auto* C = NewObject<UInstancedStaticMeshComponent>(Eu.Get()); Nasce(C, S); C->AddInstances(T, false); } }
		UE_LOG(LogTemp, Display, TEXT("HZ aeroporto %s, %d partes"), *W.Sigla, W.Partes.Num());
	});
}

UTexture2D* AMundo::Imagem(int32 Z, int32 X, int32 Y, FBox2D& Uv)
{
	Uv = FBox2D(FVector2D(0, 0), FVector2D(1, 1)); const int32 M = 1 << Z; if (Y < 0 || Y >= M) return nullptr; X = ((X % M) + M) % M;
	for (int32 I = 0; Z >= 5; I++, Z--, X /= 2, Y /= 2)
	{
		const FIntVector K(Z, X, Y); FQuadroMapa& Q = Quadros.FindOrAdd(K); Q.Visto = Agora; if (Q.Foto) return Q.Foto;
		if (Q.Estado == 0 && Agora >= Q.Tentar) { Q.Estado = 1; TWeakObjectPtr<AMundo> Eu(this); Pegar(Nome(TEXT("s"), Z, X, Y), UrlS(Z, X, Y), [=](TSharedPtr<FDados> D) { auto* W = Eu->Quadros.Find(K); if (!W) return; FImage F; W->Estado = 0; W->Tentar = Eu->Agora + 15; if (D && Abre(*D, F)) { TArray<FColor> C(F.AsBGRA8()); W->Foto = Textura(Reduz(MoveTemp(C), 256), 256, true); W->Estado = 2; } }); }
		const FVector2D O(X % 2, Y % 2); Uv = FBox2D((Uv.Min + O) / 2, (Uv.Max + O) / 2); if (I > 6) break;
	}
	return nullptr;
}

// ---------------------------------------------------------------- vegetação: a foto diz onde há mata, campo ou cidade; o bioma diz quais plantas
namespace
{
	const TCHAR* const NomesPlanta[] = { TEXT("Arvore0"), TEXT("Arvore1"), TEXT("Arvore2"), TEXT("Coqueiro"), TEXT("Arbusto"), TEXT("Capim"), TEXT("Acacia"), TEXT("Torta"), TEXT("Eucalipto"), TEXT("Betula"), TEXT("Conifera"), TEXT("Pinheiro"), TEXT("Araucaria"), TEXT("Cacto"), TEXT("Espinho"), TEXT("Cipreste"), TEXT("Mandacaru"), TEXT("Xique"), TEXT("Jurema"), TEXT("Umbuzeiro"), TEXT("Copa0"), TEXT("Copa1"), TEXT("Emergente"), TEXT("Embauba"), TEXT("Palmito"), TEXT("Feto"), TEXT("PedraNeve0"), TEXT("PedraNeve1"), TEXT("PedraNeve2"), TEXT("Pedra0"), TEXT("Pedra1") };
	constexpr int32 Capim = 5, Nevado = 26 /* daqui em diante: 3 pedras com neve, 2 pedras nuas */, ZCant[] = { 15, 16, 14, 13 }; // canteiros de uns 1100, 560, 2250 e 4500 m de lado: árvores, arbusto e capim, árvores ao longe, mata das serras no horizonte
	int32 IdPlanta(const FString& N) { for (int32 I = 0; I < int32(UE_ARRAY_COUNT(NomesPlanta)); I++) if (N == NomesPlanta[I]) return I; UE_LOG(LogTemp, Error, TEXT("HZ planta desconhecida %s"), *N); return 0; }
	using FMudas = TMap<int32, TArray<FTransform>>;

	/** Roda fora do quadro do jogo. K: camada, x e y do canteiro; T: pedaço de relevo que o contém. */
	TSharedPtr<FMudas> Semeia(FIntVector K, FIntVector T, const TArray<float>& H, const TArray<FColor>& Cor, const TArray<FReceita>& Fl, const TArray<uint8>& Bio, const TArray<FFaixa>& Fx, FVector O)
	{
		auto R = MakeShared<FMudas>(); const bool bChao = K.X == 1; const int32 Zc = ZCant[K.X], Div = 1 << (Zc - T.X), Nq = Malha(T.X); FRandomStream Rd(GetTypeHash(K)); const double Pb = Fl[FMath::Min(BiomaEm(Bio, AMundo::LatLon(O)), Fl.Num() - 1)].Passo, Longe = K.X == 3 ? FMath::Max(80., Pb * 6) : FMath::Max(24., Pb * 2.13), Passo = bChao ? 8 : K.X ? Longe : Pb, Ralo = FMath::Square(Pb / 15), Lado = (DeQuadro(Zc, K.Y + 1, K.Z).X - DeQuadro(Zc, K.Y, K.Z).X) / 100; const int32 N = FMath::Max(1, int32(Lado / Passo)), L = Nq + 1;
		for (int32 J = 0; J < N; J++) for (int32 I = 0; I < N; I++)
		{
			const double A = (I + Rd.FRand()) / N, B = (J + Rd.FRand()) / N, Mx = K.Y + A, My = K.Z + B, U = (Mx / Div - T.Y), V = (My / Div - T.Z); const float Sorte = Rd.FRand(), Tam1 = Rd.FRandRange(.75f, 1.35f), Giro = Rd.FRandRange(0, 360), Qual = Rd.FRand(), Dx = Rd.FRandRange(-.04f, .04f), Dy = Rd.FRandRange(-.04f, .04f);
			const double E = double(1 << 14) / (1 << Zc); if (Mx * E > Furo.Min.X && Mx * E < Furo.Max.X && My * E > Furo.Min.Y && My * E < Furo.Max.Y) continue; // dentro do Rio detalhado a mata é outra
			const int32 X = FMath::Clamp(int32(U * Nq), 0, Nq - 1), Y = FMath::Clamp(int32(V * Nq), 0, Nq - 1); const double Fu = U * Nq - X, Fv = V * Nq - Y; const float H0 = H[Y * L + X], H1 = H[Y * L + X + 1], H2 = H[Y * L + L + X], H3 = H[Y * L + L + X + 1]; const double Gx = Fu > Fv ? H1 - H0 : H3 - H2, Gy = Fu > Fv ? H3 - H1 : H2 - H0, Alt = H0 + Gx * Fu + Gy * Fv; // a mesma conta de Chao()
			if (FMath::Min(FMath::Min(H0, H1), FMath::Min(H2, H3)) < 0) continue; const double Decl = FMath::Sqrt(Gx * Gx + Gy * Gy) / (Tam(T.X) / Nq); const FVector Inclina = FVector(-Gx, -Gy, Tam(T.X) / Nq).GetSafeNormal();
			const FColor C = Cor[FMath::Clamp(int32(V * 256), 0, 255) * 256 + FMath::Clamp(int32(U * 256), 0, 255)]; if (C.A > 60) continue; { bool bMolha = false; for (const auto& [Du, Dv] : { TPair<int32, int32>(1, 0), TPair<int32, int32>(-1, 0), TPair<int32, int32>(0, 1), TPair<int32, int32>(0, -1) }) bMolha |= Cor[FMath::Clamp(int32(V * 256) + Dv, 0, 255) * 256 + FMath::Clamp(int32(U * 256) + Du, 0, 255)].A > 60; if (bMolha) continue; } // nem na água nem com a copa por cima da beira
			FVector P = DeQuadro(Zc, Mx, My); P.Z = Alt * 100; const FVector2D La = AMundo::LatLon(P); const int32 Rc = BiomaEm(Bio, La + FVector2D(Dx, Dy)); const FReceita& F = Fl[FMath::Min(Rc, Fl.Num() - 1)]; const bool bNua = F.Arvores.IsEmpty() || F.Mata + F.Arb + F.Cap <= 0; // o sorteio na posição mistura um bioma no outro na divisa
			const float Lum = .3f * C.R + .59f * C.G + .11f * C.B, Verde = C.G - FMath::Max(C.R, C.B), Mata = FMath::Clamp((Verde + 3) / 6, 0.f, 1.f) * FMath::Clamp((88 - Lum) / 34, 0.f, 1.f), Seca = FMath::Max3(C.R, C.G, C.B) - FMath::Min3(C.R, C.G, C.B); const bool bCidade = Lum > 62 && Seca < 15 && Verde < 3; const float Solo = FMath::Clamp((205 - Lum) / 60, 0.f, 1.f) * (bCidade ? .15f : 1.f);
			const double Limite = AltMata(FMath::Abs(La.X));
			double Pista = 1e9; for (const FFaixa& Q : Fx) Pista = FMath::Min(Pista, Seg(FVector2D(P.X, P.Y) / 100, Q) - Q.W); if (Pista < (bChao ? 12 : 75)) continue;
			// neve: clara e sem cor na foto, em altitude ou latitude de neve. shortcut: salina em ladeira ou nuvem na foto passa por neve, trocar por mapa de neve se incomodar
			const double LaA = FMath::Abs(La.X), Linha = 5200 * FMath::Clamp((75 - LaA) / 50, 0., 1.); auto Branca = [&](int32 Du, int32 Dv) { const FColor& X = Cor[FMath::Clamp(int32(V * 256) + Dv, 0, 255) * 256 + FMath::Clamp(int32(U * 256) + Du, 0, 255)]; const int32 Lo = FMath::Min3(X.R, X.G, X.B); return X.A == 0 && (Lo > 138 || Lo > 96 && X.B >= X.G && X.G >= X.R /* na sombra */) && FMath::Max3(X.R, X.G, X.B) - Lo < 45; };
			const bool bFrio = Alt > Linha * .35 && (LaA > 50 || Decl > .06 || Alt > Linha * .85), bNeve = bFrio && Branca(0, 0), bPerto = bNeve || Alt > 950 && P.Size2D() < 1.8e7 /* picos em volta do Rio: a neve é do M_Longe, a foto não a tem */ || bFrio && (Branca(4, 0) || Branca(-4, 0) || Branca(0, 4) || Branca(0, -4)); const float Serra = FMath::Clamp((Decl - .18) / .25, 0., 1.);
			int32 M = -1; float Es = Tam1; const float Rocha1 = (bChao ? .012f : K.X ? .004f : .010f) * (bNeve ? .5f + Serra : Serra) * (Alt > Limite || bNeve ? 1.f : .35f);
			if (Sorte > 1 - Rocha1 && Decl < 2.2) { M = (bPerto ? Nevado + int32(Qual * 3) : Nevado + 3 + int32(Qual * 2)); Es *= (bPerto ? 1 : 1.5f) * (bChao ? .55f : 1.3f + 1.6f * FMath::Square(Qual * 7 - int32(Qual * 7))); }
			if (M >= 0) {} else if (bNua || bPerto) continue; /* na neve só há pedra */ else if (!bChao)
			{
				if (Decl > 2.1 || Alt > Limite * (.92 + .16 * Qual) || Sorte > FMath::Max(F.Mata * Mata + F.Esparsa * (1 - Mata) * Solo * Ralo, .45f * Serra * F.Mata * Solo)) continue; /* serra tem mata mesmo onde a foto só mostra pasto ou barranco */ float S = Qual * F.Soma; int32 W = 0; while (W < F.Arvores.Num() - 1 && (S -= F.Arvores[W].Get<1>()) > 0) W++; M = F.Arvores[W].Get<0>(); Es *= F.Arvores[W].Get<2>();
			}
			else { if (Decl > 1.5 || Alt > Limite + 700) continue; const float Pa = Mata > .5f && F.Sub > 0 ? F.Sub : F.Arb * Solo, Pc = F.Cap * Solo * (1 - .8f * Mata); if (Sorte < Pa * .55f) { static const int32 Feto = IdPlanta(TEXT("Feto")); const bool bMata = Mata > .5f && F.Sub > 0; M = bMata && F.Sub > .75f && Qual < .45f ? Feto : F.Arbusto; if (bMata) Es *= 1.5f; } else if (Sorte < Pa * .55f + Pc * .6f) M = Capim; else continue; Es *= M == Capim ? 1.25f : 1; }
			const bool bPedra = M >= Nevado; const FQuat Gi = bPedra ? FQuat::FindBetweenNormals(FVector::UpVector, Inclina) * FQuat(FVector::UpVector, FMath::DegreesToRadians(Giro)) : FQuat(FRotator(0, Giro, 0)); // pedra deita na ladeira
			R->FindOrAdd(FMath::Min(Rc, Fl.Num() - 1) * 64 + M).Add(FTransform(Gi, P - O - FVector(0, 0, bChao ? 8 : 30), K.X > 1 && !bPedra ? FVector(Es * .92 * Longe / Pb, Es * .92 * Longe / Pb, Es * (K.X == 3 ? 1.9 : 1.25)) : FVector(Es))); // ao longe uma copa vale por várias
		}
		return R;
	}
}

void AMundo::LerFlora()
{
	const FString D = FPaths::ProjectContentDir() / TEXT("Dados/mapa"); TArray<uint8> Bruto; FImage I; TArray<TSharedPtr<FJsonValue>> J; FString Tx;
	if (!FFileHelper::LoadFileToArray(Bruto, *(D / TEXT("biomas.png"))) || !FModuleManager::GetModuleChecked<IImageWrapperModule>("ImageWrapper").DecompressImage(Bruto.GetData(), Bruto.Num(), I) || I.SizeX != Bl || I.SizeY != Ba || I.Format != ERawImageFormat::G8 || !FFileHelper::LoadFileToString(Tx, *(D / TEXT("flora.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Tx), J)) { UE_LOG(LogTemp, Error, TEXT("HZ sem mapa/biomas.png ou flora.json")); return; }
	for (const TCHAR* N : NomesPlanta) { UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Objetos/%s.%s"), N, N)); if (!M) { UE_LOG(LogTemp, Error, TEXT("HZ sem planta %s"), N); return; } Plantas.Add(M); }
	auto L = MakeShared<TArray<FReceita>>(); for (const auto& V : J)
	{
		const auto O = V->AsObject(); FReceita& F = L->AddDefaulted_GetRef(); F.Nome = O->GetStringField(TEXT("nome")); auto N = [&](const TCHAR* K) { return float(O->GetNumberField(K)); }; auto C = [&](const TCHAR* K) { const auto& A = O->GetArrayField(K); return FLinearColor(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()); };
		F.Mata = N(TEXT("mata")); F.Esparsa = N(TEXT("esparsa")); F.Arb = N(TEXT("arb")); F.Cap = N(TEXT("cap")); F.Flor = N(TEXT("flor")); F.Passo = N(TEXT("passo")); F.Sub = N(TEXT("sub")); F.Va = C(TEXT("va")); F.Vb = C(TEXT("vb")); F.Vc = C(TEXT("vc")); F.Casca = C(TEXT("casca")); F.Arbusto = IdPlanta(O->GetStringField(TEXT("arbusto")));
		for (const auto& X : O->GetArrayField(TEXT("arvores"))) { const auto& A = X->AsArray(); F.Arvores.Emplace(IdPlanta(A[0]->AsString()), A[1]->AsNumber(), A[2]->AsNumber()); F.Soma += A[1]->AsNumber(); }
	}
	Biomas = MakeShared<TArray<uint8>>(I.RawData.GetData(), I.RawData.Num()); Flora = L;
}

FString AMundo::Vegetacao(const FVector& P) const { int32 N[4] = {}; for (const auto& X : Canteiros) N[X.Key.X] += X.Value.Quantas; return FString::Printf(TEXT("bioma %s, %d arvores, %d arbustos e capins, %d ao longe, %d canteiros"), Flora && Biomas ? *(*Flora)[FMath::Min<int32>(BiomaEm(*Biomas, LatLon(P)), Flora->Num() - 1)].Nome : TEXT("?"), N[0], N[1], N[2] + N[3], Canteiros.Num()); }

/** Planta em volta da aeronave e recolhe o que ficou para trás. */
void AMundo::Plantar()
{
	auto Sob = [&](const FIntVector& K) { for (int32 Z = FMath::Min(Mais, ZCant[K.X]); Z >= (K.X > 1 ? Fundo - 2 : Fundo) /* a mata ao longe não espera o relevo fino: a serra ficava pelada na primeira visita */; Z--) { const int32 S = ZCant[K.X] - Z; if (Mostra.Contains(FIntVector(Z, K.Y >> S, K.Z >> S))) return Z; } return 0; }; // o relevo mais fino à mostra
	if (!Flora) return; const double Raios[] = { 3000 * Alcance, 1150 * Alcance, 8000 * Alcance, 16000 * Alcance }; const TOptional<double> Hc = Chao(Foco); const double Acima = FMath::Max(0., Foco.Z / 100 - (Hc.IsSet() ? *Hc : 0.)); int32 Ativos = 0; for (const auto& X : Canteiros) Ativos += X.Value.Estado == 1; TArray<TPair<double, FIntVector>> Falta1;
	for (int32 Ca = 0; Ca < 4; Ca++)
	{
		const int32 Zc = ZCant[Ca]; const double Ld = Tam(Zc) * FMath::Cos(FMath::DegreesToRadians(LatLon(Foco).X)) / FMath::Cos(FMath::DegreesToRadians(La0)), Lx = Tam(Zc); /* leste-oeste o mapa plano não encolhe */ const FVector2D C = Merc(Foco) * (1 << Zc); const int32 Nx = FMath::CeilToInt(Raios[Ca] / Lx) + 1, Ny = FMath::Min(FMath::CeilToInt(Raios[Ca] / FMath::Max(Ld, 50.)) + 1, 40); if (Acima > Raios[Ca]) continue;
		for (int32 J = -Ny; J <= Ny; J++) for (int32 I = -Nx; I <= Nx; I++)
		{
			const int32 X = FMath::FloorToInt(C.X) + I, Y = FMath::FloorToInt(C.Y) + J; const double Dx = FMath::Max3(X - C.X, C.X - X - 1, 0.) * Lx, Dy = FMath::Max3(Y - C.Y, C.Y - Y - 1, 0.) * Ld, D = FMath::Sqrt(Dx * Dx + Dy * Dy + Acima * Acima); if (D > Raios[Ca] || Y < 0 || Y >= 1 << Zc) continue; if (Ca > 1 && FMath::Square(FMath::Max(C.X - X, X + 1 - C.X) * Lx) + FMath::Square(FMath::Max(C.Y - Y, Y + 1 - C.Y) * Ld) + Acima * Acima < FMath::Square(Raios[Ca == 2 ? 0 : 2])) continue; // aqui as de perto já bastam
			if (const double E = (1 << Zc) / 16384.; X / E >= Furo.Min.X && (X + 1) / E <= Furo.Max.X && Y / E >= Furo.Min.Y && (Y + 1) / E <= Furo.Max.Y) continue; const FIntVector K(Ca, X, Y); if (auto* Q = Canteiros.Find(K)) { if (Sob(K) <= Q->De) Q->Visto = Agora; /* relevo ficou mais fino: deixa vencer e planta de novo */ } else Falta1.Emplace(D, K);
		}
	}
	Falta1.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
	for (const auto& X : Falta1)
	{
		if (Ativos >= 8) break; const FIntVector K = X.Value; const int32 Zt = Sob(K); if (!Zt) continue; const int32 S = ZCant[K.X] - Zt; const FIntVector T(Zt, K.Y >> S, K.Z >> S); const FPedaco* P = Pedacos.Find(T); if (!P || !P->bPronto() || !P->Cor || !Mostra.Contains(T)) continue; // só em cima do relevo mais fino, senão a planta flutua
		Ativos++; FCanteiro& Q = Canteiros.Add(K); Q.Estado = 1; Q.De = Zt; Q.Visto = Agora; const FVector O = DeQuadro(ZCant[K.X], K.Y + .5, K.Z + .5); TArray<FFaixa> Fx; for (const auto& I : Pistas) { const FAeroporto& W = Aeroportos[I.Key]; Fx.Add({ FVector2D(W.Ini) / 100, FVector2D(W.Fim) / 100, 0, W.Largura / 2 }); Terreiro(W, 260, Fx); } for (const FQueda& W : Saltos) if (FVector2D::Distance(W.Canal[0][0], FVector2D(O) / 100) < 5000) { for (const auto& B : W.Canal) for (int32 J = 1; J < B.Num(); J++) Fx.Add({ B[J - 1], B[J], 0, W.W + 6 }); for (const auto& B : W.Bordas) for (int32 J = 1; J < B.Num(); J++) Fx.Add({ B[J - 1], B[J], 0, 52 }); }
		TWeakObjectPtr<AMundo> Eu(this); Async(EAsyncExecution::ThreadPool, [=, H = P->H, Cor = P->Cor, Fl = Flora, Bio = Biomas, Fx = MoveTemp(Fx)]
		{
			auto R = Semeia(K, T, H, *Cor, *Fl, *Bio, Fx, O); AsyncTask(ENamedThreads::GameThread, [=] { if (Eu.IsValid()) Eu->Prontos.Add([=]
			{
				FCanteiro* G = Eu->Canteiros.Find(K); if (!G) return; G->Estado = 2;
				for (auto& V : *R)
				{
					const int32 M = V.Key % 64; const FReceita& F = (*Fl)[V.Key / 64]; TObjectPtr<UMaterialInstanceDynamic>& Mt = Eu->Tintas.FindOrAdd(V.Key);
					if (!Mt) { Mt = UMaterialInstanceDynamic::Create(Eu->Plantas[M]->GetMaterial(0), Eu.Get()); Mt->SetVectorParameterValue(TEXT("Verde"), M == IdPlanta(TEXT("Embauba")) ? FLinearColor(.115f, .145f, .095f) : M == IdPlanta(TEXT("Palmito")) || M == IdPlanta(TEXT("Feto")) ? FLinearColor(.038f, .085f, .014f) : M == Capim ? F.Vc : K.X == 1 ? F.Vb : F.Va); Mt->SetVectorParameterValue(TEXT("Casca"), M == IdPlanta(TEXT("Cacto")) || M == IdPlanta(TEXT("Mandacaru")) || M == IdPlanta(TEXT("Xique")) ? FLinearColor(.060f, .085f, .040f) : M == IdPlanta(TEXT("Betula")) ? FLinearColor(.50f, .48f, .44f) : F.Casca); Mt->SetScalarParameterValue(TEXT("Flor"), M < 3 || M == IdPlanta(TEXT("Copa0")) || M == IdPlanta(TEXT("Copa1")) ? F.Flor : 0); Mt->SetScalarParameterValue(TEXT("Neve"), 0); }
					auto* C = NewObject<UInstancedStaticMeshComponent>(Eu.Get()); C->SetMobility(EComponentMobility::Static); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetStaticMesh(Eu->Plantas[M]); C->SetMaterial(0, Mt); C->SetCastShadow(M != Capim && K.X < 2); C->WorldPositionOffsetDisableDistance = K.X == 1 ? 50000 : 120000; C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; if (K.X == 1) C->InstanceEndCullDistance = int32((M == Capim ? 65000 : 115000) * Eu->Alcance); // os mesmos ajustes de ABosque
					C->SetWorldLocation(O); C->AddInstances(V.Value, false); C->RegisterComponent(); G->Malhas.Add(C); G->Quantas += V.Value.Num();
				}
			}); });
		});
	}
	for (auto I = Canteiros.CreateIterator(); I; ++I) if (I->Value.Estado == 2 && Agora - I->Value.Visto > 4) { for (auto& C : I->Value.Malhas) if (C) C->DestroyComponent(); I.RemoveCurrent(); }
}

// ---------------------------------------------------------------- belezas naturais
void AMundo::LerBelezas()
{
	FString T; TSharedPtr<FJsonObject> J; if (FFileHelper::LoadFileToString(T, *(FPaths::ProjectContentDir() / TEXT("Dados/mapa/belezas.json")))) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), J); if (!J) { UE_LOG(LogTemp, Error, TEXT("HZ sem mapa/belezas.json")); return; }
	auto Em = [](double La, double Lo) { return FVector((Lo - Lo0) * Kx, (La0 - La) * Ky, 0) * 100; }; auto Em2 = [&](const TSharedPtr<FJsonValue>& V) { const auto& A = V->AsArray(); return FVector2D(Em(A[0]->AsNumber(), A[1]->AsNumber())) / 100; };
	for (const auto& X : J->GetArrayField(TEXT("lugares"))) { const auto& A = X->AsArray(); const double La = A[1]->AsNumber(), Lo = A[2]->AsNumber(), R = FMath::DegreesToRadians(A[4]->AsNumber()), D = A[5]->AsNumber(); const FVector Z(0, 0, A[3]->AsNumber() * 100); Belezas.Add({ A[0]->AsString(), Em(La, Lo) + Z, Em(La - FMath::Cos(R) * D / Ky, Lo - FMath::Sin(R) * D / (Ky * FMath::Cos(FMath::DegreesToRadians(La)))) + Z }); }
	Saltos.Reset(); auto Linha = [&](const TSharedPtr<FJsonValue>& V) { TArray<FVector2D> L; for (const auto& P : V->AsArray()) L.Add(Em2(P)); return L; };
	for (const auto& X : J->GetArrayField(TEXT("quedas"))) { const auto O = X->AsObject(); FQueda& Q = Saltos.AddDefaulted_GetRef(); Q.Topo = O->GetNumberField(TEXT("topo")); Q.Base = O->GetNumberField(TEXT("base")); Q.W = O->GetNumberField(TEXT("w")); Q.Cw = 0; for (const auto& V : O->GetArrayField(TEXT("canal"))) Q.Canal.Add(Linha(V)); for (const auto& V : O->GetArrayField(TEXT("bordas"))) Q.Bordas.Add(Linha(V)); if (O->HasField(TEXT("cima"))) { Q.Cima = Linha(O->TryGetField(TEXT("cima"))); Q.Cw = O->GetNumberField(TEXT("cw")); } }
	Corais.Reset(); for (const auto& X : J->GetArrayField(TEXT("recifes"))) { auto& C = Corais.AddDefaulted_GetRef(); for (const auto& V : X->AsArray()) C.Add(V->AsNumber()); }
}

void AMundo::Recifes()
{
	constexpr int32 N = 2048; constexpr double Lado = LadoRaso, Px = Lado / N; if (!MatMar || bRasoIndo || Agora < ProxRaso) return; ProxRaso = Agora + 1.5;
	const FVector2D Ce(FMath::RoundToDouble(Foco.X / 8e5) * 8000, FMath::RoundToDouble(Foco.Y / 8e5) * 8000), Or = Ce - FVector2D(Lado, Lado) / 2; TArray<TPair<FIntVector, TSharedPtr<TArray<FColor>>>> L; uint32 De = GetTypeHash(Ce); bool bTem = false;
	for (const FIntVector& K : Mostra) if (const FPedaco* P = Pedacos.Find(K); P && P->Cor) { const FVector A = DeQuadro(K.X, K.Y, K.Z) / 100, B = DeQuadro(K.X, K.Y + 1, K.Z + 1) / 100; if (B.X < Or.X || B.Y < Or.Y || A.X > Or.X + Lado || A.Y > Or.Y + Lado) continue; L.Emplace(K, P->Cor); De ^= GetTypeHash(K) * 2654435761u; bTem |= P->bRaso; }
	if (!bTem) L.Reset(); if (L.IsEmpty()) De = 0; if (De == RasoDe) return; RasoDe = De; if (L.IsEmpty()) { MatMar->SetVectorParameterValue(TEXT("RecP"), FLinearColor(0, 0, 0, 0)); return; }
	bRasoIndo = true; L.Sort([](const auto& A, const auto& B) { return A.Key.X < B.Key.X; }); TWeakObjectPtr<AMundo> Eu(this);
	Async(EAsyncExecution::ThreadPool, [=]
	{
		TArray<FColor> T; T.Init(FColor(24, 44, 77, 0), N * N);
		for (const auto& [K, Cor] : L)
		{
			const FVector2D A = (FVector2D(DeQuadro(K.X, K.Y, K.Z)) / 100 - Or) / Px, B = (FVector2D(DeQuadro(K.X, K.Y + 1, K.Z + 1)) / 100 - Or) / Px;
			for (int32 Y = FMath::Max(0, FMath::CeilToInt(A.Y)); Y < FMath::Min<double>(N, B.Y); Y++) for (int32 X = FMath::Max(0, FMath::CeilToInt(A.X)); X < FMath::Min<double>(N, B.X); X++)
			{
				const double U = FMath::Clamp((X - A.X) / (B.X - A.X) * 256 - .5, 0., 254.99), V = FMath::Clamp((Y - A.Y) / (B.Y - A.Y) * 256 - .5, 0., 254.99); const FColor* Q = &(*Cor)[int32(V) * 256 + int32(U)]; const FLinearColor Me = FMath::Lerp(FMath::Lerp(Q[0].ReinterpretAsLinear(), Q[1].ReinterpretAsLinear(), float(FMath::Frac(U))), FMath::Lerp(Q[256].ReinterpretAsLinear(), Q[257].ReinterpretAsLinear(), float(FMath::Frac(U))), float(FMath::Frac(V))); // sem isto o recife aparecia em quadradinhos
				FColor C = Me.ToFColor(false); FColor& S = T[Y * N + X]; float R = Raso(C);
				if (SemFoto(C))
				{
					const FVector2D P = Or + FVector2D(X, Y) * Px, Pw = P + FVector2D(FMath::PerlinNoise2D(P / 700.), FMath::PerlinNoise2D(P / 700. + FVector2D(31, 17))) * 260; const float G = FMath::PerlinNoise2D(Pw / 3400.) + .45f * FMath::PerlinNoise2D(Pw / 1100. + FVector2D(7, 3)) + .22f * FMath::PerlinNoise2D(P / 300.) + .12f * FMath::PerlinNoise2D(P / 90.);
					if (G > .14f && Coral(AMundo::LatLon(FVector(P * 100, 0)))) { const float Orla = FMath::SmoothStep(.14f, .24f, G), Meio = FMath::SmoothStep(.32f, .60f, G), Man = .5f + .5f * FMath::PerlinNoise2D(P / 160. + FVector2D(3, 9)), V1 = Orla * (1 - .55f * Meio) * (.75f + .4f * Man); R = Orla * (1 - .3f * Meio); C = FColor(FMath::Min(255.f, 24 + V1 * 92), FMath::Min(255.f, 44 + V1 * 158), FMath::Min(255.f, 77 + V1 * 112)); } // borda clara, lagoa mais funda no meio
				}
				S = FColor(C.R, C.G, C.B, uint8(R * 255));
			}
		}
		auto M = MakeShared<TArray<TArray<FColor>>>(Reduz(MoveTemp(T), N)); AsyncTask(ENamedThreads::GameThread, [=] { if (!Eu.IsValid()) return; Eu->bRasoIndo = false; Eu->TexRaso = Textura(*M, N, true); Eu->RasoEm = Or; Eu->MatMar->SetTextureParameterValue(TEXT("Rec"), Eu->TexRaso); const FVector2D L0 = FVector2D(Eu->Mar->GetComponentLocation()) / 100, Mo(FMath::Fmod(L0.X, 200000.), FMath::Fmod(L0.Y, 200000.)), Q = Or - L0 + Mo; Eu->MatMar->SetVectorParameterValue(TEXT("RecP"), FLinearColor(Q.X, Q.Y, 1 / Lado, 1)); });
	});
}

/** Monta as cataratas em volta. A física roda na placa de vídeo (materiais M_Cachoeira, M_Gota, M_Rapido): cada vértice leva de onde sai, com que velocidade e em que hora do ciclo está. */
void AMundo::Quedas()
{
	constexpr double G = 9.8, Vt = 42; // Vt: velocidade final de um bloco de água no ar, m/s
	Rugido = 0; for (int32 I = 0; I < Saltos.Num(); I++)
	{
		const FQueda& Q = Saltos[I]; const FVector Ce(Q.Canal[0][0] * 100, 0); const double Longe = FVector::Dist2D(Ce, Foco), Al = Q.Topo - Q.Base; if (Longe > 1.4e6) { if (auto* C = Cachoeiras.Find(I)) { for (USceneComponent* F : TArray<USceneComponent*>((*C)->GetAttachChildren())) F->DestroyComponent(); (*C)->DestroyComponent(); Cachoeiras.Remove(I); } continue; }
		if (Longe < 4e5) { double D = 1e9; for (const auto& B : Q.Bordas) D = FMath::Min(D, AteLinha(FVector2D(Foco) / 100, B)); D = FVector2D(D, FMath::Max(0., Foco.Z / 100 - Q.Topo)).Size(); Rugido = FMath::Max(Rugido, float(FMath::Square(1 / (1 + D / 260)))); }
		const bool bChao = Detalhe(Ce) >= FMath::Min(Fundo, 13); /* sem o relevo no lugar a queda ficava flutuando */ if (auto* C = Cachoeiras.Find(I)) { if ((*C)->IsVisible() != bChao) (*C)->SetVisibility(bChao, true); const bool bV = Longe < 5e5; for (int32 K : { 2, 3 }) if ((*C)->IsMeshSectionVisible(K) != bV) (*C)->SetMeshSectionVisible(K, bV); continue; } if (Longe > 1.1e6) continue;
		auto* C = NewObject<UProceduralMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetBoundsScale(1.5f); const FVector O(Ce.X, Ce.Y, Q.Base * 100); C->SetWorldLocation(O); C->RegisterComponent();
		struct FParte { TArray<FVector> V, N; TArray<FVector2D> A, B, C, D; TArray<int32> T; } Pt[5]; FRandomStream Rd(I + 5); // cortina, névoa, blocos que caem, respingos, corredeira
		// Um quadradinho que voa: P de onde sai (cm), Dir * Vel m/s, dura Vida s, Tam m; Fim 0 cai da borda, 1 respinga do poço, 2 gotícula que o vento leva
		auto Gota = [&](FParte& F, const FVector& P, const FVector& Dir, double Vel, double Vida, double Tam1, double Fim) { const int32 W = F.V.Num(); const float Fase = Rd.FRand(), Ac = Rd.FRand(); for (int32 Y = 0; Y < 2; Y++) for (int32 X = 0; X < 2; X++) { F.V.Add(P); F.N.Add(Dir); F.A.Add(FVector2D(X, Y)); F.B.Add(FVector2D(Fase, Vel)); F.C.Add(FVector2D(Vida, Tam1)); F.D.Add(FVector2D(Fim, Ac)); } F.T.Append({ W, W + 1, W + 3, W, W + 3, W + 2 }); };
		TArray<FTransform> Ro[7]; // Barranco0-2, Pedra0-1, arbusto, samambaia
		const double Queda1 = Vt / G * FMath::Loge(FMath::Exp(Al * G / (Vt * Vt)) + FMath::Sqrt(FMath::Exp(2 * Al * G / (Vt * Vt)) - 1)); // tempo de queda com o ar freando
		for (const auto& B : Q.Bordas)
		{
			TArray<FVector2D> P, Nm; double Sm = 0; for (int32 J = 1; J < B.Num(); J++) Sm += FVector2D::Distance(B[J - 1], B[J]); const double Passo = FMath::Min(4., Sm / 8); for (int32 J = 1; J < B.Num(); J++) { const int32 N = FMath::Max(1, FMath::RoundToInt(FVector2D::Distance(B[J - 1], B[J]) / Passo)); for (int32 M = J > 1; M <= N; M++) P.Add(FMath::Lerp(B[J - 1], B[J], double(M) / N)); }
			for (int32 J = 0; J < P.Num(); J++) { FVector2D K; AteCanal(Q, P[J], &K); const FVector2D N = (P[J] - K).GetSafeNormal(); double Re = 0; for (int32 W = 0; W < 5; W++) Re = Recorte(K + N * (Q.W + Re)); P[J] = K + N * (Q.W + 14 + Re); Nm.Add(-N); } // a borda acompanha a parede esculpida em Monta
			{
				// barranco de pedra modelado no Blender: acompanha a borda e sobra 90 m para cada lado, em andares recuados
				auto Beira = [&](FVector2D X, FVector2D& N) { FVector2D K; AteCanal(Q, X, &K); const FVector2D F = (X - K).GetSafeNormal(); double Re = 0; for (int32 W = 0; W < 5; W++) Re = Recorte(K + F * (Q.W + Re)); N = -F; return K + F * (Q.W + Re); };
				TArray<FVector2D> L = P; for (int32 La1 = 0; La1 < 2; La1++) { FVector2D X = La1 ? P.Last() : P[0], V = (X - (La1 ? P.Last(1) : P[1])).GetSafeNormal(), M; for (int32 W = 0; W < 36; W++) { const FVector2D Y = Beira(X + V * 4, M); V = (Y - X).GetSafeNormal(); X = Y; La1 ? L.Add(X) : L.Insert(X, 0); } }
				double S = 0, Pr = 0, Pp = 0; const int32 An = FMath::Max(1, FMath::RoundToInt(Al / 25)); const double Az = (Al + 1.5) / An; for (int32 J = 0; J < L.Num(); J++)
				{
					if (J) S += FVector2D::Distance(L[J - 1], L[J]); FVector2D M; const FVector2D X = Beira(L[J], M); const double Fz = 1 - .82 * FMath::SmoothStep(35., 140., FMath::Max(36 - J, J - L.Num() + 37) * 4.); /* o barranco baixa até sumir na encosta */ const double Giro = FMath::RadiansToDegrees(FMath::Atan2(M.Y, M.X)) - 90;
					if (S >= Pr) { Pr += 14; for (int32 A = 0; A < An; A++) Ro[Rd.RandRange(0, 2)].Add(FTransform(FRotator(0, Giro + Rd.FRandRange(-9.f, 9.f), 0), FVector((X + M * (4.5 - A * 2.2 + Rd.FRandRange(-1.2f, 1.2f))) * 100, (Q.Base - 1 + (A * Az - (A ? Rd.FRandRange(0.f, 8.f) : 0)) * Fz) * 100) - O, FVector(Rd.FRandRange(.9f, 1.15f), 1, Az / 23.2 * Fz * (A ? 1 : Rd.FRandRange(1.f, 1.35f))))); }
					if (S >= Pp) { Pp += 5; const double Lg = Rd.FRandRange(10, 32), Es = .8 + 3.2 * FMath::Square(Rd.FRand()); Ro[Rd.RandRange(3, 4)].Add(FTransform(FRotator(Rd.FRandRange(-20.f, 20.f), Rd.FRandRange(0, 360), 0), FVector((X + M * Lg) * 100, (Q.Base + .9) * 100) - O, FVector(Es, Es * Rd.FRandRange(.8f, 1.2f), Es * .8))); }
					if (J < 36 || J >= L.Num() - 36 || Ilhota(X - M * 14) > .5) for (int32 W = 0; W < 5; W++) { const int32 A = Rd.RandRange(1, An); Ro[Rd.RandRange(5, 6)].Add(FTransform(FRotator(0, Rd.FRandRange(0, 360), 0), FVector((X + M * (5.5 - A * 2.4 - Rd.FRandRange(0, 9) * (A == An))) * 100, (Q.Base + A * Az * Fz - .4) * 100) - O, FVector(Rd.FRandRange(1.2f, 2.6f)))); }
				}
			}
			for (int32 W = 0; W < 6; W++) { const auto A = P, M = Nm; for (int32 J = 1; J < P.Num() - 1; J++) { P[J] = (A[J - 1] + A[J] * 2 + A[J + 1]) / 4; Nm[J] = (M[J - 1] + M[J] * 2 + M[J + 1]).GetSafeNormal(); } } const int32 Np = P.Num(); Sm = 0; for (int32 J = 1; J < Np; J++) Sm += FVector2D::Distance(P[J - 1], P[J]);
			for (int32 Cam = 0; Cam < 3; Cam++) // três cortinas, cada uma mais rala: vista de lado a água tem espessura
			{
				constexpr int32 Li = 26, Li0 = 4; FParte& F = Pt[0]; const int32 V0 = F.V.Num(); double S = Cam * 57.3; for (int32 J = 0; J < Np; J++)
				{
					if (J) S += FVector2D::Distance(P[J - 1], P[J]); const float Ponta = FMath::Clamp(FMath::Min(J, Np - 1 - J) / 5.f, 0.f, 1.f) * (1 - Ilhota(P[J]));
					for (int32 R = 0; R < Li; R++)
					{
						const double T1 = FMath::Clamp((R - Li0) / double(Li - 1 - Li0), 0., 1.), Tq = T1 * Queda1, Cai = Vt * Vt / G * FMath::Loge(FMath::Cosh(G * Tq / Vt)), Vai = R < Li0 ? TArrayView<const double>({ -62., -36., -16., 12. })[R] : 22 + Cam * 1.6 + (3.2 + .7 * Cam) * Vt / G * (1 - FMath::Exp(-G * Tq / Vt)); // a mesma trajetória dos blocos
						F.V.Add(FVector((P[J] + Nm[J] * Vai) * 100, FMath::Max(R < Li0 ? Q.Topo + .9 + Cam * .15 : Q.Topo + .7 - Cai, Q.Base + .5) * 100) - O); F.N.Add(R < Li0 ? FVector::UpVector : FVector(Nm[J], .3).GetSafeNormal()); F.A.Add(FVector2D(S, R < Li0 ? (Vai - 22) / 5 : Tq)); F.B.Add(FVector2D(R < Li0 ? Vai / 62 - .4 : T1, Ponta)); F.C.Add(FVector2D(Cam, Al)); F.D.Add(FVector2D::ZeroVector);
					}
					if (J) for (int32 R = 0; R < Li - 1; R++) { const int32 A = V0 + (J - 1) * Li + R, D = V0 + J * Li + R; F.T.Append({ A, D, D + 1, A, D + 1, A + 1 }); }
				}
			}
			auto Ao = [&](double D, FVector2D& N) { const double X = D / Sm * (Np - 1); const int32 J = FMath::Clamp(int32(X), 0, Np - 2); N = Nm[J]; return FMath::Lerp(P[J], P[J + 1], X - J); }; FVector2D N;
			for (int32 K = 0, Nk = FMath::Min(7000, int32(Sm * 9)); K < Nk; K++) { const FVector2D A = Ao(Rd.FRand() * Sm, N); if (Ilhota(A) > .5) continue; Gota(Pt[2], FVector((A + N * 21) * 100, (Q.Topo + .6) * 100) - O, FVector(N, Rd.FRandRange(-.05f, .25f)), Rd.FRandRange(2.8f, 5.5f), Queda1 * Rd.FRandRange(.97f, 1.05f), Rd.FRandRange(.6f, 1.9f), 0); }
			for (int32 K = 0, Nk = FMath::Min(6000, int32(Sm * 8)); K < Nk; K++) { const FVector2D A = Ao(Rd.FRand() * Sm, N); if (Ilhota(A) > .5) continue; const double Vp = Rd.FRandRange(5.f, 16.f) * FMath::Clamp(Al / 80, .7, 1.4); const FVector Di = FVector(N * Rd.FRandRange(-.2f, .8f) + FVector2D(Rd.FRandRange(-.4f, .4f), Rd.FRandRange(-.4f, .4f)), 1).GetSafeNormal(); Gota(Pt[3], FVector((A + N * Rd.FRandRange(32, 42)) * 100, 100) - FVector(Ce.X, Ce.Y, 0), Di, Vp, 2 * Vp * Di.Z / G, Rd.FRandRange(.5f, 1.6f), 1); }
			for (int32 K = 0, Nk = FMath::Min(5000, int32(Sm * 6)); K < Nk; K++) { const FVector2D A = Ao(Rd.FRand() * Sm, N); if (Ilhota(A) > .5) continue; Gota(Pt[3], FVector((A + N * Rd.FRandRange(30, 75)) * 100, Rd.FRandRange(0, Al * .5) * 100) - FVector(Ce.X, Ce.Y, 0), FVector(N * .5, 1).GetSafeNormal(), Rd.FRandRange(3.f, 9.f), Rd.FRandRange(5.f, 9.f), Rd.FRandRange(.10f, .28f), 2); }
			const double La = FMath::Clamp(Al * .55, 28., 60.); for (double D = 0; D <= Sm; D += La * .2) { const FVector2D A = Ao(FMath::Min(D, Sm), N); Gota(Pt[1], FVector((A + N * Rd.FRandRange(34, 62)) * 100, Rd.FRandRange(0, 12) * 100) - FVector(Ce.X, Ce.Y, 0), FVector(N * .35, 1).GetSafeNormal(), FMath::Clamp(Al / 14, 3., 9.) * Rd.FRandRange(.7f, 1.2f), Rd.FRandRange(13.f, 19.f), La, 3); } // rolos de névoa que sobem, crescem e se desfazem
		}
		for (const auto& L : Q.Canal) // corredeira no fundo do cânion: v desce o rio
		{
			TArray<FVector2D> P; for (int32 J = 1; J < L.Num(); J++) { const int32 N = FMath::Max(1, FMath::RoundToInt(FVector2D::Distance(L[J - 1], L[J]) / 7)); for (int32 M = J > 1; M <= N; M++) P.Add(FMath::Lerp(L[J - 1], L[J], double(M) / N)); }
			{ const FVector2D D = (P[0] - P[1]).GetSafeNormal(); for (int32 K = 1; K * 7 < Q.W + 4; K++) P.Insert(L[0] + D * K * 7, 0); } for (int32 W = 0; W < 12; W++) { const auto A = P; for (int32 J = 1; J < P.Num() - 1; J++) P[J] = (A[J - 1] + A[J] * 2 + A[J + 1]) / 4; }
			FParte& F = Pt[4]; const int32 V0 = F.V.Num(), Nc = FMath::RoundToInt((Q.W + 38) * 2 / 6), Lc = Nc + 1; double S = 0; for (int32 J = 0; J < P.Num(); J++)
			{
				if (J) S += FVector2D::Distance(P[J - 1], P[J]); const FVector2D D = (P[FMath::Min(J + 1, P.Num() - 1)] - P[FMath::Max(J - 1, 0)]).GetSafeNormal(), Ld(-D.Y, D.X);
				for (int32 K = 0; K <= Nc; K++) { const double X = (double(K) / Nc * 2 - 1) * (Q.W + 38); const FVector2D A = P[J] + Ld * X; double Pe = 1e9; for (const auto& B : Q.Bordas) Pe = FMath::Min(Pe, AteLinha(A, B)); F.V.Add(FVector(A * 100, (Q.Base + 1.1) * 100) - O); F.N.Add(FVector::UpVector); F.A.Add(FVector2D(X, S)); F.B.Add(FVector2D(Pe, FMath::Min(1., (P.Num() - 1 - J) / 12.))); F.C.Add(FVector2D(D)); F.D.Add(FVector2D(X / (Q.W + 38), 0)); }
				if (J) for (int32 K = 0; K < Nc; K++) { const int32 A = V0 + (J - 1) * Lc + K, B = V0 + J * Lc + K; F.T.Append({ A, A + 1, B + 1, A, B + 1, B }); }
			}
		}
		static const TCHAR* const Nomes[] = { TEXT("M_Cachoeira"), TEXT("M_Nevoa"), TEXT("M_Gota"), TEXT("M_Gota"), TEXT("M_Rapido"), TEXT("M_ArcoIris") }; int32 Tot = 0;
		for (int32 K = 0; K < 5; K++) { FParte& F = Pt[K]; Tot += F.V.Num(); C->CreateMeshSection(K, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false); C->SetMaterial(K, LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Materiais/%s.%s"), Nomes[K], Nomes[K]))); }
		{ const double Ra = FMath::Clamp(Al * 1.9, 130., 420.); FParte F; for (int32 Y = 0; Y < 2; Y++) for (int32 X = 0; X < 2; X++) { F.V.Add(FVector(0, 0, Al * 50)); F.N.Add(FVector::UpVector); F.A.Add(FVector2D(X, Y)); F.B.Add(FVector2D(Ra, Al)); } F.T = { 0, 1, 3, 0, 3, 2 }; C->CreateMeshSection(5, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false); C->SetMaterial(5, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_ArcoIris.M_ArcoIris"))); }
		static const TCHAR* const Pecas[] = { TEXT("Barranco0"), TEXT("Barranco1"), TEXT("Barranco2"), TEXT("Pedra0"), TEXT("Pedra1"), TEXT("Arbusto"), TEXT("Feto") }; for (int32 K = 0; K < 7; K++)
		{
			UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Objetos/%s.%s"), Pecas[K], Pecas[K])); if (!M) { UE_LOG(LogTemp, Error, TEXT("HZ sem %s"), Pecas[K]); continue; } if (K < 5) UE_LOG(LogTemp, Display, TEXT("HZ queda peca %s: %d, centro %s"), Pecas[K], Ro[K].Num(), *M->GetBounds().Origin.ToCompactString());
			auto* F = NewObject<UInstancedStaticMeshComponent>(this); F->SetupAttachment(C); F->SetCollisionEnabled(ECollisionEnabled::NoCollision); F->SetStaticMesh(M); F->SetAffectDistanceFieldLighting(false); if (K < 5) F->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Paredao.M_Paredao"))); F->RegisterComponent(); F->AddInstances(Ro[K], false);
		}
		Cachoeiras.Add(I, C); UE_LOG(LogTemp, Display, TEXT("HZ queda %d pronta, %d vertices"), I, Tot);
	}
}

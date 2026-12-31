#include "Som.h"
#include "Idioma.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <sapi.h>
#include "Windows/HideWindowsPlatformTypes.h"

namespace
{
	// serra Hz, +Hz, ganho; apito Hz, +Hz, ganho; ruído Hz, +Hz, ganho; tremor Hz, fundo
	const TCHAR* const TiposSom[] = { TEXT("pistao"), TEXT("merlin"), TEXT("tprop"), TEXT("jato"), TEXT("caca"), TEXT("heli"), TEXT("plasma"), TEXT("vento") };
	const float Receita[][11] = { { 34, 62, .30f, 0, 0, 0, 260, 500, .10f, 17, .35f }, { 26, 46, .42f, 900, 900, .012f, 220, 420, .16f, 12, .4f }, { 62, 44, .16f, 1500, 1500, .016f, 600, 900, .16f, 24, .2f }, { 0, 0, 0, 900, 2300, .018f, 320, 900, .30f, 0, 0 }, { 38, 20, .08f, 1300, 2500, .016f, 210, 900, .44f, 0, 0 }, { 42, 12, .12f, 2300, 700, .012f, 130, 90, .42f, 13, .9f }, { 58, 74, .14f, 340, 520, .05f, 900, 900, .07f, 6, .25f }, { 0, 0, 0, 0, 0, 0, 300, 0, 0, 0, 0 } };
	const TCHAR* const Gravados[] = { TEXT("raio0"), TEXT("raio1"), TEXT("raio2"), TEXT("trovao0"), TEXT("trovao1"), TEXT("trovao2"), TEXT("trovao3") }; constexpr int32 NumRaios = 3;
	const TArray<TArray<int16>>& Gravacoes() // a primeira chamada (Estronda, na linha principal) lê do disco; depois ninguém mais escreve
	{
		static const TArray<TArray<int16>> L = [] { TArray<TArray<int16>> R; for (const TCHAR* N : Gravados) { TArray<uint8> B; TArray<int16>& A = R.AddDefaulted_GetRef(); if (!FFileHelper::LoadFileToArray(B, *(FPaths::ProjectContentDir() / TEXT("Dados/sons") / N + TEXT(".pcm")))) UE_LOG(LogTemp, Error, TEXT("HZ sem gravacao %s"), N); A.SetNumUninitialized(B.Num() / 2); FMemory::Memcpy(A.GetData(), B.GetData(), A.Num() * 2); } return R; }();
		return L;
	}
}

void FSintese::FFiltro::Passa(float X, float Gf, float Rf, float& Baixo, float& Faixa) { const float H = (X - (2 * Rf + Gf) * A - B) / (1 + 2 * Rf * Gf + Gf * Gf), Fx = Gf * H + A; A = Gf * H + Fx; const float Bx = Gf * Fx + B; B = Gf * Fx + Bx; Baixo = Bx; Faixa = Fx * 2 * Rf; }

void FSintese::Gera(float* Sai, int32 Quadros)
{
	FToque N; while (Pedidos.Dequeue(N)) if (Vozes.Num() < 16) { FVoz W; W.T = N; Vozes.Add(W); }
	const float* Q = Receita[FMath::Clamp(Tipo.load(), 0, 7)]; const float Dt = 1.f / Taxa, Ga = bAtivo ? Vol.load() : 0, Rq = FMath::Max(0.f, Rpm.load()), Tq = Pot, Aq = Pos, Vq = FMath::Min(1.4f, Vel.load() / 160), Cq = Chuva, W = bDentro ? .55f : 1; const bool bB = bBuzina, bJato = Tipo == 3 || Tipo == 4, bVento = Tipo == 7;
	auto Gf = [&](float F) { return FMath::Tan(PI * FMath::Min(F, Taxa * .45f) * Dt); }; auto Vai = [&](float& X, float A, float T) { X += (A - X) * FMath::Min(1.f, Dt / T); }; auto Onda = [&](float& P, float F) { P += F * Dt; P -= FMath::FloorToFloat(P); return P; };
	const float Ks = Gf(260 + 900 * R + Th * 500), Kn = Gf(FMath::Max(30.f, Q[6] + Q[7] * R)), Kr = Gf(130), Kv = Gf(300 + V * 900), Kc = Gf(bDentro ? 900 : 16000), Kb = Gf(1400), Kh = Gf(2600), Ka = Gf(420), Wa = Agua * (bDentro ? .35f : .6f); float Lx, Fx;
	Mudo = FMath::Max(Mudo, Cala.exchange(0)); for (int32 I = 0; I < Quadros; I++)
	{
		Mudo = FMath::Max(0.f, Mudo - Dt / 2.2f);
		Vai(G, Ga, .15f); Vai(R, Rq, .08f); Vai(Th, Tq, .08f); Vai(Ab, Aq, .08f); Vai(V, Vq, .08f); Vai(Ch, Cq, .3f); Tm += Dt; Vai(Bz, bB && FMath::Fmod(Tm, .5) < .3 ? .05f : 0, .01f);
		auto Ruido = [&] { Semente = Semente * 1664525u + 1013904223u; return float(int32(Semente)) / 2147483648.f; };
		const float Fq = Q[0] + Q[1] * R, Serra = (Onda(P1, Fq) + Onda(P2, Fq * 1.009f)) * 2 - 2; Fs.Passa(Serra, Ks, .7f, Lx, Fx); float M = Lx * Q[2] * (.25f + .75f * R) * (R > .03f);
		Fn.Passa(Ruido(), Kn, 1, Lx, Fx); M += Fx * 2 * Q[8] * R * R * (.5f + .5f * Th); const float Lf = FMath::Sin(2 * PI * Onda(Pt, Q[9] * (.4f + .6f * R))); M *= 1 + Q[10] * .5f * Lf;
		M += FMath::Sin(2 * PI * Onda(P3, Q[3] + Q[4] * R)) * Q[5] * FMath::Min(1.f, R * 2); Fr.Passa(Ruido(), Kr, .7f, Lx, Fx); M += Lx * (Ab * 1.5f + (bJato ? R * R * .35f : 0)) * 3; Fc.Passa(M * W, Kc, .7f, Lx, Fx); float X = Lx * (1 - .8f * FMath::Min(1.f, Mudo * 1.6f));
		Fv.Passa(Ruido(), Kv, 1.2f, Lx, Fx); X += Fx * 2 * (V * V * .2f * (bDentro ? 1.1f : .8f) + (bVento ? V * .16f : 0)); Fb.Passa(Onda(Pb, 440) < .5f ? 1.f : -1.f, Kb, .7f, Lx, Fx); X += Lx * Bz; const float Z = Ruido(); Fh.Passa(Z, Kh, .7f, Lx, Fx); X += (Z - Lx) * Ch * .05f; Fa.Passa(Ruido(), Ka, .6f, Lx, Fx); X += (Lx * 2.2f + (Z - Lx) * .05f) * Wa; /* catarata: ronco grave e chiado */
		for (int32 K = Vozes.Num() - 1; K >= 0; K--)
		{
			FVoz& U = Vozes[K]; FToque& T = U.T; if (T.Espera > 0) { T.Espera -= Dt; continue; }
			if (T.Onda >= 10) { const TArray<int16>& Gr = Gravacoes()[T.Onda - 10]; const float Px = T.Em * 44100; const int32 J = int32(Px); T.Em += Dt; if (J + 1 >= Gr.Num()) { Vozes.RemoveAtSwap(K); continue; } U.F.Passa(FMath::Lerp(float(Gr[J]), float(Gr[J + 1]), Px - J) / 32768, Gf(bDentro ? FMath::Min(T.F, 1800.f) : T.F), .7f, Lx, Fx); X += Lx * T.V; continue; }
			const float E = T.V * FMath::Exp(-6.9f * T.Em / T.T); T.Em += Dt; if (T.Em > T.T) { Vozes.RemoveAtSwap(K); continue; }
			if (T.Onda == 2) X += FMath::Sin(2 * PI * Onda(U.Fase, FMath::Lerp(T.F, T.F1 > 0 ? T.F1 : T.F, T.Em / T.T))) * E; else { U.F.Passa(Ruido(), Gf(T.F), T.Onda ? .5f / T.Q : .7f, Lx, Fx); X += (T.Onda ? Fx * 2 : Lx * 3) * E; }
		}
		X *= G; Sai[I] = X / (1 + FMath::Abs(X)); // limita sem estalar
	}
}

void USom::Usa(const FString& Tipo) { for (int32 I = 0; I < 8; I++) if (Tipo == TiposSom[I]) S.Tipo = I; }

void USom::Toca(const TCHAR* Qual)
{
	static const TMap<FString, TArray<FSintese::FToque>> L = { { TEXT("toque"), { { 1700, .35f, .5f, 3, 1 }, { 120, .3f, .7f, .7f, 0 } } }, { TEXT("trem"), { { 320, 1.4f, .22f, 2, 1 } } }, { TEXT("flap"), { { 520, .6f, .1f, 4, 1 } } }, { TEXT("clique"), { { 900, .04f, .05f, 1, 2, 700 } } }, { TEXT("anel"), { { 660, .16f, .14f, 1, 2, 990 }, { 990, .2f, .12f, 1, 2, 1320, .09f } } }, { TEXT("vitoria"), { { 523, .3f, .12f, 1, 2 }, { 659, .3f, .12f, 1, 2, 0, .11f }, { 784, .3f, .12f, 1, 2, 0, .22f }, { 1046, .4f, .12f, 1, 2, 0, .33f } } }, { TEXT("batida"), { { 90, 2.2f, 1.4f, .5f, 0 }, { 900, .9f, .6f, .5f, 1 } } }, { TEXT("piloto"), { { 700, .09f, .1f, 1, 2 }, { 520, .14f, .1f, 1, 2, 0, .11f } } }, { TEXT("estrondo"), { { 5200, .10f, 5, 1, 0 }, { 1100, .45f, 10, 1, 0 }, { 230, 1.5f, 9, 1, 0 }, { 5200, .10f, 5, 1, 0, 0, .14f }, { 1100, .55f, 10, 1, 0, 0, .14f }, { 230, 2.4f, 9, 1, 0, 0, .14f }, { 85, 4, 6, 1, 0, 0, .2f }, { 900, 0, 2.6f, 1, 13, 0, .22f } } } };
	if (!FCString::Strcmp(Qual, TEXT("estrondo"))) { Gravacoes(); S.Cala = 1; } // onda em N: estala no nariz e de novo na cauda; o motor abaixa para o estouro aparecer
	if (const auto* X = L.Find(Qual)) for (const auto& T : *X) S.Pedidos.Enqueue(T); else UE_LOG(LogTemp, Error, TEXT("HZ sem som %s"), Qual);
}

void USom::Estronda(bool bRaio, double Perto, double Espera)
{
	const int32 I = bRaio ? FMath::RandRange(0, NumRaios - 1) : FMath::RandRange(NumRaios, int32(UE_ARRAY_COUNT(Gravados)) - 1); if (Gravacoes()[I].Num() < 2) return;
	S.Pedidos.Enqueue({ float(bRaio ? 1500 + 12000 * Perto * Perto : 700), 0, float(bRaio ?   .6 + 1.9 * Perto : .9 + 1.2 * Perto), 1, 10 + I, 0, float(Espera) }); // longe o ar já comeu o agudo do estalo
}

void USom::Fala(const FString& Frase)
{
	if (!bVoz || S.Vol <= 0 || !FApp::CanEverRenderAudio() || FParse::Param(FCommandLine::Get(), TEXT("nosound"))) return; // teste mudo não fala
	static ISpVoice* Voz = [] { ISpVoice* X = nullptr; CoInitializeEx(nullptr, COINIT_MULTITHREADED); CoCreateInstance(CLSID_SpVoice, nullptr, CLSCTX_ALL, IID_ISpVoice, reinterpret_cast<void**>(&X)); return X; }(); if (!Voz) return;
	Voz->SetVolume(USHORT(S.Vol * 100)); Voz->Speak(*(TEXT("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='") + FString(Idioma::Qual ? TEXT("en-US") : TEXT("pt-BR")) + TEXT("'>") + Idioma::T(Frase) + TEXT("</speak>")), SPF_ASYNC | SPF_IS_XML, nullptr);
}

bool USom::Prova()
{
	bool bBom = true; TArray<float> A; A.SetNum(96000); for (int32 I = 0; I < 8; I++) { FSintese X; X.Tipo = I; X.Rpm = 1; X.Pot = 1; X.Pos = I == 4; X.Vel = 120; X.bAtivo = true; X.Gera(A.GetData(), 96000); double E = 0; float M = 0; for (int32 K = 48000; K < 96000; K++) { E += A[K] * A[K]; M = FMath::Max(M, FMath::Abs(A[K])); } E = FMath::Sqrt(E / 48000); bBom &= E > .01 && E < .5 && M < 1 && FMath::IsFinite(E); UE_LOG(LogTemp, Display, TEXT("HZ som %s: medio %.3f, pico %.2f"), TiposSom[I], E, M); }
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Gravados)); I++) { FSintese X; X.bAtivo = true; X.Tipo = 7; X.Pedidos.Enqueue({ 9000, 0, 1, 1, 10 + I }); if (Gravacoes()[I].Num() < 44100) { bBom = false; continue; } X.Gera(A.GetData(), 96000); double E = 0; float M = 0; for (float V : A) { E += V * V; M = FMath::Max(M, FMath::Abs(V)); } E = FMath::Sqrt(E / 96000); bBom &= E > .02 && M < 1; UE_LOG(LogTemp, Display, TEXT("HZ som %s: medio %.3f, pico %.2f"), Gravados[I], E, M); }
	{ // o estrondo tem de vencer o caça a pleno, com pós-combustão, e o vento de Mach 1
		USom* C = NewObject<USom>(); auto Mede = [&](bool bToca) { C->S.Tipo = 4; C->S.Rpm = C->S.Pot = C->S.Pos = 1; C->S.Vel = 340; C->S.bAtivo = true; C->S.Gera(A.GetData(), 96000); if (bToca) C->Toca(TEXT("estrondo")); C->S.Gera(A.GetData(), 96000); double E = 0; for (int32 K = 0; K < 24000; K++) E += A[K] * A[K]; return FMath::Sqrt(E / 24000); };
		const double Motor = Mede(false), Estouro = Mede(true); bBom &= Estouro > Motor * 2; UE_LOG(LogTemp, Display, TEXT("HZ som estrondo: %.3f contra %.3f do motor"), Estouro, Motor); TArray<uint8> W; W.Append(reinterpret_cast<const uint8*>(A.GetData()), A.Num() * 4); FFileHelper::SaveArrayToFile(W, *(FPaths::ProjectSavedDir() / TEXT("Teste/estrondo.f32")));
	}
	return bBom;
}

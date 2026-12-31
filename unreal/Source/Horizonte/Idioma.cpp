#include "Idioma.h"
#include "Dom/JsonObject.h"
#include "Internationalization/LocKeyFuncs.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

int32 Idioma::Qual = 0;

namespace
{
	using FMapa = TMap<FString, FString, FDefaultSetAllocator, FLocKeyMapFuncs<FString>>; // TREM e Trem são frases diferentes
	struct FMolde { TArray<FString> P; FString Para; };
	FMapa Dic; TArray<FMolde> Moldes;

	void Ler()
	{
		FString S; TArray<TSharedPtr<FJsonValue>> J; if (FFileHelper::LoadFileToString(S, *(FPaths::ProjectContentDir() / TEXT("Dados/ingles.json")))) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(S), J); if (J.IsEmpty()) UE_LOG(LogTemp, Error, TEXT("HZ sem ingles.json"));
		for (const auto& X : J) { const auto& P = X->AsArray(); const FString De = P[0]->AsString(), Para = P[1]->AsString(); if (!De.Contains(TEXT("*"))) { Dic.Add(De, Para); continue; } FMolde& M = Moldes.AddDefaulted_GetRef(); De.ParseIntoArray(M.P, TEXT("*"), false); M.Para = Para; }
	}

	/** Troca cada marca de Onde, na ordem, por um dos pedaços. */
	FString Poe(const FString& Onde, TCHAR Marca, const TArray<FString>& L) { FString R; int32 K = 0; for (TCHAR C : Onde) if (C == Marca && K < L.Num()) R += L[K++]; else R += C; return R; }

	/** S já vem com os números trocados por #. */
	FString Troca(const FString& S)
	{
		if (const FString* X = Dic.Find(S)) return *X; FString R = S; bool bFoi = false;
		if (S.Len() && FChar::IsLower(S[0])) { FString M = S; M[0] = FChar::ToUpper(M[0]); if (const FString* X = Dic.Find(M)) { R = *X; R[0] = FChar::ToLower(R[0]); bFoi = true; } }
		if (!bFoi) for (const FMolde& M : Moldes)
		{
			if (!S.StartsWith(M.P[0], ESearchCase::CaseSensitive)) continue; TArray<FString> L; int32 De = M.P[0].Len();
			for (int32 I = 1; I < M.P.Num(); I++) { const FString& F = M.P[I]; const int32 Em = I + 1 == M.P.Num() ? (F.IsEmpty() || S.EndsWith(F, ESearchCase::CaseSensitive) ? S.Len() - F.Len() : -1) : S.Find(F, ESearchCase::CaseSensitive, ESearchDir::FromStart, De); if (Em <= De) break; L.Add(Troca(S.Mid(De, Em - De))); De = Em + F.Len(); }
			if (L.Num() + 1 == M.P.Num()) { R = Poe(M.Para, '*', L); bFoi = true; break; }
		}
		static const bool bConta = FParse::Param(FCommandLine::Get(), TEXT("HzSemTraducao")); if (bConta && !bFoi) UE_LOG(LogTemp, Display, TEXT("HZ sem traducao: %s"), *S);
		return Dic.Add(S, R); // da próxima vez sai direto
	}

	/** 78.740 vira 78,740 e 1,5 vira 1.5; versões como 2.0.3 ficam. */
	FString Numero(const FString& N)
	{
		int32 V; if (N.FindChar(',', V)) return N.Len() - V < 4 ? N.Replace(TEXT(","), TEXT(".")) : N;
		TArray<FString> G; N.ParseIntoArray(G, TEXT(".")); if (G.Num() < 2 || G[0].Len() > 3) return N; for (int32 I = 1; I < G.Num(); I++) if (G[I].Len() != 3) return N; return FString::Join(G, TEXT(","));
	}
}

FString Idioma::T(const FString& S)
{
	if (!Qual || S.IsEmpty()) return S; if (Dic.IsEmpty()) Ler(); if (const FString* X = Dic.Find(S)) return *X;
	if (int32 A = S.Find(TEXT("   ")); A >= 0) { int32 B = A; while (B < S.Len() && S[B] == ' ') B++; return T(S.Left(A)) + S.Mid(A, B - A) + T(S.Mid(B)); }
	FString M; TArray<FString> Ns; for (int32 I = 0; I < S.Len();) { if (!FChar::IsDigit(S[I])) { M += S[I++]; continue; } int32 F = I; while (F < S.Len() && (FChar::IsDigit(S[F]) || (S[F] == '.' || S[F] == ',') && F + 1 < S.Len() && FChar::IsDigit(S[F + 1]))) F++; Ns.Add(Numero(S.Mid(I, F - I))); M += '#'; I = F; }
	return Poe(Troca(M), '#', Ns);
}

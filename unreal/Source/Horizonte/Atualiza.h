#pragma once
#include "CoreMinimal.h"
#include "Async/Async.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"

/** Atualização: lê o latest.yml da última versão no GitHub (o mesmo arquivo do jogo antigo), baixa o instalador quando a pessoa pede, confere o SHA-512 dele e só então deixa abrir. */
namespace Atualiza
{
	inline FString Nova, Url, Soma; inline int64 Bytes = 0; inline int32 Parte = -1; /* -1 não baixou, 0 a 99 baixando, 100 conferindo, 101 pronta */ inline bool bAviso = false; // há novidade para mostrar na tela
	inline FString Arquivo() { return FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Atualizacao.exe")); }
	inline FString Atual() { FString V; if (!FParse::Value(FCommandLine::Get(), TEXT("HzVersao="), V)) GConfig->GetString(TEXT("/Script/EngineSettings.GeneralProjectSettings"), TEXT("ProjectVersion"), V, GGameIni); return V; }
	inline bool MaisNova(const FString& A, const FString& B)
	{
		TArray<FString> X, Y; A.ParseIntoArray(X, TEXT(".")); B.ParseIntoArray(Y, TEXT("."));
		for (int32 I = 0; I < 3; I++) { const int32 P = X.IsValidIndex(I) ? FCString::Atoi(*X[I]) : 0, Q = Y.IsValidIndex(I) ? FCString::Atoi(*Y[I]) : 0; if (P != Q) return P > Q; }
		return false;
	}
	FString Sha512(const FString& Caminho); // em base64, como no latest.yml; vazio se não deu para ler
	/** Só libera o instalador se for byte a byte o publicado; senão apaga. Fora da thread do jogo: são quase 2 GB. */
	inline void Confere()
	{
		Parte = 100;
		Async(EAsyncExecution::Thread, [Certa = Soma]
		{
			const bool bBom = !Certa.IsEmpty() && Sha512(Arquivo()).Equals(Certa, ESearchCase::CaseSensitive);
			AsyncTask(ENamedThreads::GameThread, [bBom] { if (!bBom) IFileManager::Get().Delete(*Arquivo(), false, true, true); Parte = bBom ? 101 : -1; bAviso = true; UE_LOG(LogTemp, Display, TEXT("HZ atualizador: %s"), bBom ? TEXT("instalador conferido") : TEXT("instalador recusado: SHA-512 diferente")); });
		});
	}
	inline void Baixa();
	inline void Procura()
	{
		check(MaisNova(TEXT("2.0.10"), TEXT("2.0.9")) && MaisNova(TEXT("2.1"), TEXT("2.0.9")) && !MaisNova(TEXT("2.0.0"), TEXT("2.0.0")) && !MaisNova(TEXT("1.9.9"), TEXT("2.0.0")));
		auto R = FHttpModule::Get().CreateRequest(); R->SetURL(TEXT("https://github.com/Gustav4k/Horizonte/releases/latest/download/latest.yml")); R->SetHeader(TEXT("User-Agent"), TEXT("flight-sim/1.0"));
		R->OnProcessRequestComplete().BindLambda([](FHttpRequestPtr, FHttpResponsePtr P, bool bOk)
		{
			if (!bOk || !P || P->GetResponseCode() != 200) { UE_LOG(LogTemp, Display, TEXT("HZ sem resposta do atualizador")); return; }
			FString V, U, H; int64 T = 0; TArray<FString> L; P->GetContentAsString().ParseIntoArrayLines(L);
			for (FString& X : L) { X.TrimStartAndEndInline(); X.RemoveFromStart(TEXT("- ")); if (X.StartsWith(TEXT("version: "))) V = X.Mid(9); else if (X.StartsWith(TEXT("url: "))) U = X.Mid(5); else if (X.StartsWith(TEXT("sha512: "))) H = X.Mid(8); else if (X.StartsWith(TEXT("size: "))) T = FCString::Atoi64(*X.Mid(6)); }
			UE_LOG(LogTemp, Display, TEXT("HZ atualizador: esta %s, publicada %s"), *Atual(), *V);
			if (V.IsEmpty() || U.IsEmpty() || H.IsEmpty() || T <= 0 || !MaisNova(V, Atual())) { IFileManager::Get().Delete(*Arquivo(), false, true, true); return; } // o instalador já usado não fica ocupando espaço
			Nova = V; Soma = H; Bytes = T; Url = FString::Printf(TEXT("https://github.com/Gustav4k/Horizonte/releases/download/v%s/%s"), *V, *U); if (IFileManager::Get().FileSize(*Arquivo()) == T) Confere(); else { Parte = -1; bAviso = true; if (FParse::Param(FCommandLine::Get(), TEXT("HzBaixa"))) Baixa(); }
		});
		R->ProcessRequest();
	}
	inline void Baixa()
	{
		TSharedPtr<FArchive> S = MakeShareable(IFileManager::Get().CreateFileWriter(*Arquivo())); if (!S) return; Parte = 0;
		auto R = FHttpModule::Get().CreateRequest(); R->SetURL(Url); R->SetHeader(TEXT("User-Agent"), TEXT("flight-sim/1.0")); R->SetResponseBodyReceiveStream(S.ToSharedRef());
		R->OnRequestProgress64().BindLambda([](FHttpRequestPtr, uint64, uint64 Veio) { if (Parte >= 0 && Parte < 100) Parte = FMath::Clamp(int32(Veio * 100 / Bytes), 0, 99); });
		R->OnProcessRequestComplete().BindLambda([S](FHttpRequestPtr, FHttpResponsePtr P, bool bOk)
		{
			S->Close(); const bool bBom = bOk && P && P->GetResponseCode() == 200 && IFileManager::Get().FileSize(*Arquivo()) == Bytes; if (bBom) return Confere();
			IFileManager::Get().Delete(*Arquivo(), false, true, true); Parte = -1; bAviso = true; UE_LOG(LogTemp, Display, TEXT("HZ atualizador: falhou ao baixar"));
		});
		R->ProcessRequest();
	}
	/** O instalador espera o jogo fechar; quem chama fecha o jogo. */
	inline bool Instala() { return FPlatformProcess::CreateProc(*Arquivo(), TEXT("--updated --force-run"), true, false, false, nullptr, 0, nullptr, nullptr).IsValid(); }
}

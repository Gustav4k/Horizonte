#include "Atualiza.h"
#include "Misc/Base64.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <bcrypt.h>
#include "Windows/HideWindowsPlatformTypes.h"

FString Atualiza::Sha512(const FString& Caminho)
{
	TUniquePtr<FArchive> A(IFileManager::Get().CreateFileReader(*Caminho)); if (!A) return FString();
	BCRYPT_ALG_HANDLE Alg = nullptr; BCRYPT_HASH_HANDLE H = nullptr; TArray<uint8> Bloco, Fim; Bloco.SetNumUninitialized(4 << 20); Fim.SetNumZeroed(64);
	bool bOk = BCryptOpenAlgorithmProvider(&Alg, BCRYPT_SHA512_ALGORITHM, nullptr, 0) == 0 && BCryptCreateHash(Alg, &H, nullptr, 0, nullptr, 0, 0) == 0;
	for (int64 Falta = A->TotalSize(); bOk && Falta > 0;) { const int64 N = FMath::Min<int64>(Falta, Bloco.Num()); A->Serialize(Bloco.GetData(), N); bOk = !A->IsError() && BCryptHashData(H, Bloco.GetData(), ULONG(N), 0) == 0; Falta -= N; }
	bOk = bOk && BCryptFinishHash(H, Fim.GetData(), Fim.Num(), 0) == 0;
	if (H) BCryptDestroyHash(H); if (Alg) BCryptCloseAlgorithmProvider(Alg, 0);
	return bOk ? FBase64::Encode(Fim) : FString();
}

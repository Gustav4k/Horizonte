#pragma once
#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "Containers/Queue.h"
#include <atomic>
#include "Som.generated.h"

/** Tudo menos raio e trovão (gravações de Ferramentas/sons.sh) é sintetizado, com a mesma receita do jogo antigo: serra (pistão, hélice, rotor), apito (turbina), ruído e vento. */
struct FSintese
{
	std::atomic<float> Rpm{ 0 }, Pot{ 0 }, Pos{ 0 }, Vel{ 0 }, Chuva{ 0 }, Agua{ 0 }, Vol{ .7f }, Cala{ 0 }; std::atomic<bool> bDentro{ false }, bBuzina{ false }, bAtivo{ false }; std::atomic<int32> Tipo{ 7 };
	struct FToque { float F, T, V, Q; int32 Onda; float F1 = 0, Espera = 0, Em = 0; }; // Onda: 0 ruído grave, 1 ruído em faixa, 2 tom, 10 em diante uma gravação (F corta o agudo)
	TQueue<FToque> Pedidos; int32 Taxa = 48000;
	void Gera(float* Sai, int32 Quadros);
private:
	struct FFiltro { float A = 0, B = 0; void Passa(float X, float G, float R, float& Baixo, float& Faixa); };
	struct FVoz { FToque T; FFiltro F; float Fase = 0; }; TArray<FVoz> Vozes; FFiltro Fs, Fn, Fr, Fv, Fc, Fb, Fh, Fa; float P1 = 0, P2 = 0, P3 = 0, Pt = 0, Pb = 0, G = 0, R = 0, Th = 0, Ab = 0, V = 0, Ch = 0, Bz = 0, Mudo = 0; uint32 Semente = 22222; double Tm = 0;
};

UCLASS()
class USom : public USynthComponent
{
	GENERATED_BODY()
public:
	USom(const FObjectInitializer& O) : Super(O) { NumChannels = 1; bAllowSpatialization = false; bAutoActivate = false; }
	FSintese S; bool bVoz = true;
	void Usa(const FString& Tipo);
	void Toca(const TCHAR* Qual);
	/** Raio: estalo seco. Trovão: ronco grave. Perto vai de 0 a 1; Espera em segundos. */
	void Estronda(bool bRaio, double Perto, double Espera);
	void Fala(const FString& Frase);
	/** Gera dois segundos de cada tipo sem tocar nada e confere que há som, sem estouro. */
	static bool Prova();
protected:
	virtual bool Init(int32& SampleRate) override { S.Taxa = SampleRate; return true; }
	virtual int32 OnGenerateAudio(float* Sai, int32 Quadros) override { S.Gera(Sai, Quadros); return Quadros; }
};

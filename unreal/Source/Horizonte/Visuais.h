#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Visuais.generated.h"

/** Pacote de visuais: cada um é uma linha da tabela em Visuais.cpp. A troca escurece a tela, muda tudo de uma vez e clareia. */
UCLASS()
class UVisuais : public UActorComponent
{
	GENERATED_BODY()
public:
	UVisuais();
	virtual void BeginPlay() override;
	virtual void TickComponent(float Dt, ELevelTick Tipo, FActorComponentTickFunction* Fn) override;
	/** Passa para o próximo e devolve o nome dele. */
	FString Proximo();
	/** O menu escolhe direto: visual, clima e hora. Clima e hora 0 deixam o que o visual já traz. */
	void Escolher(int32 V, int32 C, int32 H);
	static TArray<FString> Nomes(int32 Lista); // 0 visuais, 1 climas, 2 horas
	double Aurora = 0; /* 0 a 1,3: força da aurora aqui e agora */ bool CeuAberto() const { return Clima < 3 || Acima > .9; } double LuzCasco = 0, EvMin = 0, EvMax = 0; /* lux dos refletores da aeronave; 0 de dia */ double Chovendo() const { return Chuva * (1 - FMath::Max(0., Acima)); }
	int32 Qual = 0, Clima = 0, Hora = 0;
	/** Só para montar.py: o Python do editor não alcança a entrada de relevo do material. */
	UFUNCTION(BlueprintCallable, Category = "Horizonte") static bool LigaRelevo(class UMaterial* M, class UMaterialExpression* E);

private:
	void Aplicar(); void Boreal();
	/** Quem sobe acima do teto das nuvens sai da chuva e volta a ter sol. bJa: aplica mesmo sem ter mudado. */
	void Altura(bool bJa);
	double Noturno = 0, Acima = 0, EvBase = 0, SolBaixo = 0, SolCheio = 0, OlhoBaixo = 0, OlhoAlto = 0 /* EvMin abaixo e acima das nuvens */, EvAlto = 0, Tempesta = 0, Chuva = 0; bool bLente = false, bNoite = false; double Troveja = 5; // segundos até o próximo trovão sem raio à vista
	/** Raio de verdade: um dos modelos de Ferramentas/raios.py desce da nuvem, pisca algumas vezes e some. */
	void Raios(double Dt); void Cair();
	double Raio = -1 /* segundos desde que nasceu; negativo é a espera pelo próximo */, Ev = 0, Descida = .15, Perto = 0; TArray<double> Golpes; FLinearColor LuzNuvem = FLinearColor(0, 0, 0, 0); /* onde a nuvem acende por dentro, em metros, e quanto */ bool bRaios = false; double Troca = -1; // segundos desde o pedido; negativo é parado
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Lente;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Nuvem; UPROPERTY() TObjectPtr<class UVolumetricCloudComponent> Camada;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Feixe; UPROPERTY() TObjectPtr<UStaticMeshComponent> Abobada; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MatCeu; // abóbada da noite: estrelas e lua atrás das nuvens
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> MatFeixe;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Clarao;
};

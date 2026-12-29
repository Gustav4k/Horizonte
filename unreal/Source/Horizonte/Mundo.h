#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mundo.generated.h"

class UProceduralMeshComponent; class UTexture2D; class UMaterialInterface;

/** Pedaço quadrado do planeta (z, x, y do mapa da internet): relevo de 64 x 64 com a foto de satélite por cima. */
USTRUCT()
struct FPedaco
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Malha;
	UPROPERTY() TObjectPtr<UTexture2D> Foto;
	UPROPERTY() TObjectPtr<UTexture2D> Forma;
	TSharedPtr<TArray<FColor>> Cor; bool bRaso = false; // foto reduzida a 256, para saber o que plantar; alfa 255 água doce, 128 mar. bRaso: tem recife ou água rasa
	TArray<float> H; int32 Estado = 0; double Visto = 0, Tentar = 0; bool bPronto() const { return Estado == 2; } // 0 parado, 1 carregando, 2 pronto
};
USTRUCT()
struct FQuadroMapa { GENERATED_BODY() UPROPERTY() TObjectPtr<UTexture2D> Foto; int32 Estado = 0; double Visto = 0, Tentar = 0; };

/** Canteiro: as plantas de um quadradinho do mapa. Camada 0 árvores, 1 arbusto e capim. */
USTRUCT()
struct FCanteiro { GENERATED_BODY() UPROPERTY() TArray<TObjectPtr<class UInstancedStaticMeshComponent>> Malhas; int32 Estado = 0, Quantas = 0, De = 0; double Visto = 0; }; // De: zoom do relevo em que plantou
/** O que nasce num bioma; vem de mapa/flora.json, escrito por Ferramentas/biomas.py. */
struct FReceita { FString Nome; float Mata = 0, Esparsa = 0, Arb = 0, Cap = 0, Flor = 0, Soma = 0, Passo = 15, Sub = 0; TArray<TTuple<int32, float, float>> Arvores; int32 Arbusto = 0; FLinearColor Va, Vb, Vc, Casca; };

/** Beleza natural: de onde se começa a vê-la e para onde olhar. */
struct FBeleza { FString Nome; FVector Alvo, Ini; };

/** Aeroporto fora do Rio: a maior pista dele, em cm no mundo do jogo. */
struct FAeroporto { FString Sigla, Cidade, Pais; FVector Ini, Fim; double Largura = 45; int32 Tamanho = 3; TArray<FVector4> Plano, Partes; /* de mapa/aero.json: faixas de chão plano (x0, y0, x1, y1) e o que se repete (qual, x, y, giro), em metros a partir da cabeceira, y norte */ FString Obra; FVector ObraEm = FVector::ZeroVector; /* malha, e onde ela fica: x, y, giro */ };

/** O planeta em volta da aeronave. Perto do Rio existe um buraco, onde fica a cena detalhada. Quadros vêm do jogo, do disco ou da internet, nessa ordem. */
UCLASS()
class AMundo : public AActor
{
	GENERATED_BODY()
public:
	AMundo();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** Altura do chão em metros. Vazio dentro da cena do Rio ou se nada carregou ainda. */
	float Rugido = 0; // som da catarata, 0 longe, 1 em cima dela
	static constexpr double LadoRaso = 49152; // metros
	UPROPERTY() TObjectPtr<UTexture2D> TexRaso; FVector2D RasoEm = FVector2D::ZeroVector; uint32 RasoDe = 0; // recifes em volta; 0 = nenhum
	TOptional<double> Chao(const FVector& P, FVector* Normal = nullptr) const;
	/** Zoom do pedaço que está debaixo de P; 13 é o mais fino. */
	int32 Detalhe(const FVector& P) const;
	bool NoRio(const FVector& P) const;
	/** Foto de satélite para os mapas; se ainda não chegou, devolve a do nível de cima e o recorte dela em Uv. */
	UTexture2D* Imagem(int32 Z, int32 X, int32 Y, FBox2D& Uv);
	/** Posição no mapa-múndi, 0 a 1 nos dois eixos, e a volta. */
	static FVector2D Merc(const FVector& P);
	static FVector DeMerc(const FVector2D& M);
	static FVector2D LatLon(const FVector& P);
	/** Quantas plantas há em volta e o bioma de P. */
	FString Vegetacao(const FVector& P) const;
	TArray<FBeleza> Belezas; TArray<FAeroporto> Aeroportos; int32 DoMenu = 0; double Alcance = 2, BaseNuvem = 1.7 /* km */; FVector Foco = FVector::ZeroVector;

private:
	using FDados = TArray<uint8>;
	void Pegar(const FString& Nome, const FString& Url, TFunction<void(TSharedPtr<FDados>)> Fim);
	void Soltar();
	bool Visita(int32 Z, int32 X, int32 Y, bool bMostra);
	void Carregar(const FIntVector& K);
	void Pista(const FAeroporto& A);
	/** Terminais, pátios e aviões parados. */
	void Patio(int32 I);
	void LerFlora();
	void LerBelezas();
	/** Junta as fotos em volta num quadro só, para o mar mostrar recifes e águas rasas. */
	void Recifes();
	void Quedas();
	void Plantar();
	FPedaco* Acha(const FVector& P, FIntVector& K) const;
	UPROPERTY() TMap<FIntVector, FPedaco> Pedacos;
	UPROPERTY() TMap<FIntVector, FQuadroMapa> Quadros;
	UPROPERTY() TMap<FIntVector, FCanteiro> Canteiros;
	UPROPERTY() TArray<TObjectPtr<class UStaticMesh>> Plantas;
	UPROPERTY() TMap<int32, TObjectPtr<class UMaterialInstanceDynamic>> Tintas; // bioma * 64 + malha
	TSharedPtr<TArray<FReceita>> Flora; TSharedPtr<TArray<uint8>> Biomas;
	UPROPERTY() TObjectPtr<UMaterialInterface> Material;
	UPROPERTY() TMap<int32, TObjectPtr<UProceduralMeshComponent>> Pistas;
	UPROPERTY() TMap<int32, TObjectPtr<UProceduralMeshComponent>> Cachoeiras;
	double ProxRaso = 0; bool bRasoIndo = false;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Mar;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> MatMar;
	TArray<FIntVector> Quer; TSet<FIntVector> Mostra; TArray<TFunction<void()>> Fila; TArray<TFunction<void()>> Prontos; // Fila: pedidos à internet esperando vez; Prontos: malhas calculadas à espera de um quadro
	bool bSemRede = false; int32 Abertos = 0, Falta = -1; float ArEm = 1; double Agora = 0, Prox = 0; FVector2D CeuEm = FVector2D::ZeroVector;
};

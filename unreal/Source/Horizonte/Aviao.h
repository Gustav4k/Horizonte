#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "Aviao.generated.h"

class UCameraComponent; class UStaticMeshComponent; class UPointLightComponent; class UMaterialInstanceDynamic; class UInstancedStaticMeshComponent; class USpotLightComponent; class UProceduralMeshComponent;

/** Ficha de voo de uma aeronave, lida de Content/Dados/<id>.json (gerada por Ferramentas/aeronaves). */
struct FFicha
{
	FString Id, Nome, Tipo, Cat, Era, Desc; double Massa = 1, S = 1, CLa = 5, CL0 = 0, CLmax = 1.4, CD0 = .02, K = .05, Vs = 30, Vmax = 100, V0 = 100, NzMax = 3, NzMin = -1, RolMax = .5, Comp = 10, Env = 10, Apoio = 1, Cruzeiro = 0, Teto = 0, Largura = 10, Tamanho = 10, Sentado = 0, DCL = 0, Vsf = 30; // Apoio: metros do centro até o chão com o trem baixado
	double Vazio = 0, CombMax = 0, CargaMax = 0, MassaRef = 1, Vs0 = 30, Vsf0 = 30, Mul = 1; FVector Olho = FVector::ZeroVector; bool PodePairar = false; // Mul: potência escolhida no hangar
	bool Pos = false, Paira = false, TremFixo = false, TemFlap = false; TArray<double> Hs, Ms, Wave; TArray<TArray<double>> TSeco, TPos;
	bool Ler(const FString& Qual);
	double Empuxo(double H, double M, bool bPos) const;
	double Onda(double M) const;
	/** Quanto o nariz levanta na corrida (rad) e a velocidade em que isso já tira o avião do chão (m/s). */
	double NarizMax() const;
	double VRodar() const;
};

struct FPista { FString Nome; FVector Ini, Dir; double L = 0; FString Sigla; }; // cm, para onde aponta, metros

/** Tipo: 0 aula, 1 pouso, 2 anéis, 3 velocidade, 4 térmicas, 5 precisão, 6 distância. */
struct FDesafio { FString Id, Nome, Sub, Desc, Aeronave, Pista; int32 Tipo, Como, Hora; };
struct FEstadoDesafio { int32 Qual = -1, Etapa = 0, Cam0 = 1; double T = 0, Base = 0; FVector Toque = FVector::ZeroVector, Alvo = FVector::ZeroVector; bool bTocou = false, bFim = false; FString Meta; TArray<int32> Antes; }; // Antes: escolhas do jogador, devolvidas no fim
/** Modo: 0 mão, 1 automático (rumo, altitude, velocidade), 2 copiloto. Fase do copiloto: 0 decola, 1 rota, 2 final. */
struct FPiloto { int32 Modo = 0, Fase = 0, Alvo = -1, Sent = 1, Voltas = 0; double Rumo = 0, Alt = 1000, Vel = 100, VAntes = 0, Forte = 0, T = 0, Volta = 0, TPonta = 0, TPiso = 0, Piso = 0; bool bRota = false; };

/** Aeronave pilotável. Mundo da Unreal: X leste, Y sul, Z cima; o nariz é +X. */
UCLASS()
class AAviao : public APawn
{
	GENERATED_BODY()
	friend class APainel;
public:
	AAviao();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	/** Troca a aeronave mantendo o lugar e o rumo. */
	void Trocar(int32 Passo);
	void Recomecar() { Comecar(Comeco); }
	void Repetir() { if (Des.Qual >= 0) Desafiar(Des.Qual); else Recomecar(); } // depois de bater ou de Backspace
	/** 0 parado na cabeceira, 1 na reta final para pousar, 2 já voando. */
	void Comecar(int32 Como);
	void Hangar();
	/** Guia da reta final: pista, distância e se está alto, baixo ou de lado. Vazio quando não há pista à frente. */
	FString Guia() const;
	bool TremBaixado() const;
	double VsAgora() const { return FMath::Lerp(F.Vs, F.Vsf, FlapT); } // o flap baixa a velocidade de estol
	/** Uma linha do menu: escolhas lado a lado, ou um botão quando não há escolhas. */
	struct FItem { FString Nome; TArray<FString> Ops; int32 Atual = 0; TFunction<void(int32)> Muda; FString Nota; };
	TArray<FItem> Itens(); void Etiquetas();
	bool bMenu = false, bEstreia = false, bMetrico = false, bInverte = false, bFps = false, bPainel = true, bTeclasControle = false; int32 Aba = 0, Item = 0, Pista = 0, Destino = -1, Beleza = -1, Qualidade = 2, Limite = 0;
	struct FAlvo { FBox2D R; int32 Aba, Item, Op; }; mutable TArray<FAlvo> Alvos; // onde o mouse pode clicar: preenchido por quem desenha
	/** Um comando do jogo: a mesma tabela serve o teclado, o controle e a lista do menu. */
	struct FCmd { FKey T; const TCHAR* Tecla; FKey G; bool bView; const TCHAR *Botao, *Que; void (*Faz)(AAviao&); };
	static const TArray<FCmd>& Cmds();
	static const TArray<FDesafio>& Desafios();
	void Desafiar(int32 I);
	/** O que o piloto automático ou o copiloto está fazendo; vazio quando é você. */
	FString Situacao() const;
	/** Destino, distância, rumo e tempo que falta; vazio sem destino. */
	FString RotaTexto() const;
	const TCHAR* Alarme() const;
	/** Quantas vezes o tempo corre agora: acelera só longe do chão. */
	int32 Ritmo() const { return bSolo || Altura < 600 || Pil.Fase == 2 || Des.Qual >= 0 && Des.Etapa > 0 ? 1 : Acelera; }
	bool bEstac = false, bAero = false, bLuzes = true, bFarois = true, bFumaca = false, bPairar = false, bMapa = false, bLigado = true, bReverso = false, bNivela = false, bVoz = true, bVibra = true; int32 Acelera = 1, Volume = 3, Nitidez = 1, CorFumaca = 0, Combustivel = 2, Carga = 1, Potencia = 1, Tinta = 0, Acab = 0; double MapaKm = 60, Zoom = 1; FVector2D MapaD = FVector2D::ZeroVector;
	FPiloto Pil; FEstadoDesafio Des; TMap<FString, int32> Notas; TArray<FVector> Termicas; UPROPERTY() TObjectPtr<class AMundo> Mundo; int32 DoMenu = 2, Pousos = 0; double Espera = 0; // Espera: segundos que ainda aceita aguardar o terreno
	mutable FVector2D MapaM = FVector2D::ZeroVector, MapaCe = FVector2D::ZeroVector; mutable double MapaEs = 0; // última vista do mapa grande, para o clique
	/** Um passo da física. Puxar (cabrar +), Rolar (direita +), Pe (direita +): -1 a 1. */
	void Passo(double H, double Puxar, double Rolar, double Pe);

	UPROPERTY(EditAnywhere) FString Aeronave = TEXT("darkstar");
	FFicha F; FVector Vel = FVector::ZeroVector; // m/s
	double Motor = .75, Pos = 0, Nz = 1, Mach = 0;
	double Bateu = 0; // segundos até recomeçar
	FString Recado; double Aviso = 0; // frase no alto da tela e quantos segundos falta mostrar
	FVector Vento = FVector::ZeroVector; // m/s, o ar onde a aeronave está. Vel é em relação a ele.
	int32 NivelVento = 1;
	bool bHangar = false, bSolo = false, bControle = false;
	double Rola = 0, Altura = 1e9; // m/s no chão; metros das rodas até o chão
	struct FVaga { FString Id, Nome, Cat; }; TArray<FVaga> Frota; int32 Qual = 0; // em ordem de categoria
	FVector VSolo() const { return F.Paira ? Vel : Vel + Vento; } // em relação ao chão

private:
	bool Montar(const FString& Id);
	double Mot() const { return bLigado ? Motor : F.Paira ? .12 : 0; } // sem motor o rotor ainda segura a descida
	TOptional<double> Solo(const FVector& P) const; // altura do chão em metros, em qualquer lugar
	void Automatico(bool bLiga);
	void Copiloto(bool bLiga);
	void Pilotar(double H);
	void Guiar(double H, double Rumo, double Alt, double VAlvo, double Lim = .5);
	bool Final(double H, const FPista& Q, int32 S);
	void EscolherPonta();
	void Ajustar(int32 Ru, int32 Al, int32 Ve);
	void Pairar(bool bLiga);
	void TrocaCam(int32 N);
	void Flap(int32 S);
	void Rota();
	void Pesar();
	void Pintar();
	void Mapa(bool bAbre);
	void Anel(const FVector& P, const FVector& Dir, double Raio);
	void LimparDesafio();
	void Terminar(bool bOk, int32 Estrelas, const FString& Porque);
	void PassoDesafio(double Dt, const FVector& Antes);
	void Escolhe(int32 Clima, int32 Hora);
	void Fumaca(float Dt);
	void Sons(float Dt);
	void Vibra(float Forca, float Seg);
	static double Dens(double H);
	double Termica(const FVector& P) const; // m/s de ar subindo
	UPROPERTY() TObjectPtr<class USom> Caixa; UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Aneis; UPROPERTY() TObjectPtr<UProceduralMeshComponent> Rastro; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MatRastro;
	struct FLuzNav { UStaticMeshComponent* C; int32 Pisca; }; TArray<FLuzNav> Navs; UPROPERTY() TObjectPtr<USpotLightComponent> Farol; UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> LuzCasco; TArray<double> LuzDist; /* refletores que iluminam a própria aeronave à noite */ TMap<FString, FString> TiposSom;
	struct FNo { FVector P, D; double T; }; TArray<FNo> Trilha; FVector Fixo = FVector::ZeroVector; bool bFixo = false, bCombo = false, bSupersonico = false; FString UltAviso; TSet<int32> Falados;
	void Avisar(const FString& Frase, double Seg = 3) { Recado = Frase; Aviso = Seg; }
	void PassoPaira(double H, double Puxar, double Rolar, double Pe);
	void Comandos(float Dt);
	void ComandosHangar(APlayerController* C);
	void PassoSolo(double H, double Puxar, double Rolar, double Pe);
	void Simular(double Dt);
	void Bater();
	/** Se o terreno apareceu ou ficou mais nítido por cima do avião, põe o avião acima dele. */
	void Erguer();
	void EnsaioMorro(); int32 DetEm = -1;
	void Ceu(float Forca);
	void Robo(double Dt);
	double AlturaRodas(double Arfagem) const;
	void Animar(float Dt); void Mover(double Dt); bool bMoveu = false;
	void Teclas();
	void Menu(bool bAbre);
	void ComandosMenu(APlayerController* C);
	void Graficos();
	void Guardar(bool bLer);
	void Ventar(float Dt);
	FVector VentoEm(const FVector& P) const;
	void Camera(float Dt);
	bool Filmar(); // Filme.cpp
	void Teste(float Dt);
	double Inclinacao() const;
	UStaticMeshComponent* Peca(const FString& Caminho);

	struct FGiro { UStaticMeshComponent* C; FVector Eixo; double Vel, Ang = 0; };
	struct FMovel { USceneComponent* C; FName T; FVector Eixo, P; double S, Corda, Mul, R; bool b; }; // superfície, trem, perna, roda ou peça especial
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Corpo;
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Soltas; // tudo o que muda com a aeronave
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Chama;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Luz;
	UPROPERTY() TObjectPtr<UCameraComponent> Cam;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MatChama;
	UPROPERTY() TObjectPtr<class UVisuais> Visual;
	TArray<FMovel> Moveis; double Flaps = 0, FlapT = 0, TremT = 1, SplT = 0, Varre = 0, Mola = 0, MolaV = 0, RodaV = 0, RodaAng = 0, ViraT = 0; bool bTrem = true; // pedido e posição atual (0 a 1); Mola em metros
	TArray<FGiro> Giros; TArray<FVector2D> RaioChama;

	/** Cabine: malhas presas no olho do piloto, telas desenhadas por APainel::Telas. Medidas em cm. */
	struct FCab { FVector Man = FVector::ZeroVector, Pot = FVector::ZeroVector; bool bVolante = false, bPuxa = false, bRelogio = false, bHeli = false, bMadeira = false; double Casco = 0, Frente = 0; } Ck; bool bDentro = false; double Ponta = 0; FVector4 Borda = FVector4(0, 1, 0, 1); // Ponta: metros do centro até a ponta
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Cab; UPROPERTY() TObjectPtr<UStaticMeshComponent> Manche; UPROPERTY() TObjectPtr<UStaticMeshComponent> Manete; UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> TelaRT; UPROPERTY() TObjectPtr<UTextureRenderTarget2D> HudRT; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MatTela; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MatHud;
	void Entrar(bool bEntra);
	/** Barreira do som e calor do casco. */
	void Barreira(float Dt); UPROPERTY() TObjectPtr<UStaticMeshComponent> Vapor; UPROPERTY() TObjectPtr<UStaticMeshComponent> Plasma; UPROPERTY() TObjectPtr<UStaticMeshComponent> Onda; double Pele = 288, Nevoa = 0, OndaT = 9, Treme = 0; bool bCone = true, bVooNovo = true, bComBarra = false; // Pele em kelvins; OndaT: segundos desde Mach 1
	double Cabo = 0, Asa = 0, Leme = 0;       // comandos suavizados
	double RolVel = 0, Sobra = 0;
	double VentoForca = 8, VentoFixo = -1; FVector2D VentoDir = FVector2D(-.95, -.31), Desloc = FVector2D::ZeroVector; // m/s, para onde sopra, metros que o ar já andou
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> MpcVento;
	TOptional<double> SegurarSubida; double SegurarRol = 0;
	FQuat CamQ = FQuat::Identity; FVector2D Olhar = FVector2D::ZeroVector; int32 ModoCam = 1; // 0 cabine, 1 atrás, 2 asa, 3 passagem, 4 órbita, 5 torre
	FVector Inicio; FRotator InicioRot;
	void Cobre(float Seg);
	TArray<FPista> Pistas; FVector HangarP = FVector::ZeroVector; double HangarRumo = 0; UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Holofote;
	int32 Comeco = 2; double Chao = 0, RumoSolo = 0, Gira = 1; bool bAgua = false, bFreio = false, bPousou = false, bGuincho = false, bTemTrem = false;
	int32 Fase = -1, Ruins = 0; double TFase = 0, Usou = 0, Maior = 0; bool bRobo = false, bCopiloto = false;
	double T = 0; int32 Foto = 0; TArray<float> Quadros; bool bTeste = false, bVarrer = false, bParado = false; double Andou = 0;
};

/** Árvores e barcos: uma instância por posição, preenchida por Ferramentas/montar.py. */
UCLASS()
class ABosque : public AActor
{
	GENERATED_BODY()
public:
	ABosque();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Horizonte") TArray<TObjectPtr<UInstancedStaticMeshComponent>> Grupos;
};

UCLASS()
class AHorizonteModo : public AGameModeBase { GENERATED_BODY() public: AHorizonteModo(); };

UCLASS()
class APainel : public AHUD { GENERATED_BODY() public: virtual void DrawHUD() override; private: void DesenhaHangar(const AAviao* A); void DesenhaMenu(const AAviao* A, float E); void Instrumento(const AAviao* A, float E, float X0, float Y0, float H); void Telas(const AAviao* A); void Motores(const AAviao* A); void Relogios(const AAviao* A); void Mira(const AAviao* A); void Estado(const AAviao* A, float E); void Minimapa(const AAviao* A, float E); void MapaGrande(const AAviao* A, float E); void Carta(const AAviao* A, float E, float X0, float Y0, float L, float H, FVector2D Ce, double Km, bool bGrande); };

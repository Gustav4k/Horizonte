// Piloto automático e copiloto (decola, voa até a pista, desce e pousa) e os desafios. Só usam os comandos que o jogador tem.
#include "Aviao.h"
#include "Mundo.h"
#include "Som.h"
#include "Visuais.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

namespace
{
	constexpr double Gr = 9.80665, Kn = .514444, Ramp = .0524; // rampa de 3 graus
	double Yaw2(const FVector2D& D) { return FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)); }
	double Rad(double De, double Para) { return FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(De, Para)); }
}

TOptional<double> AAviao::Solo(const FVector& P) const
{
	if (!Mundo->NoRio(P)) return Mundo->Chao(P); FHitResult C; if (!GetWorld()->LineTraceSingleByChannel(C, FVector(P.X, P.Y, 300000), FVector(P.X, P.Y, -5000), ECC_Visibility)) return 0; return FMath::Max(0., C.ImpactPoint.Z / 100);
}

void AAviao::Automatico(bool bLiga)
{
	if (bLiga && (bSolo || bHangar)) return Avisar(TEXT("O piloto automático só liga no ar"), 2.5); Caixa->Toca(TEXT("piloto")); const FVector V = VSolo(); Pil = FPiloto(); Acelera = bLiga ? Acelera : 1; Cabo = Asa = Leme = 0; bAero = false;
	if (bLiga) { Pil.Modo = 1; Pil.Rumo = V.Size2D() > 3 ? V.Rotation().Yaw : GetActorRotation().Yaw; Pil.Alt = GetActorLocation().Z / 100; Pil.Vel = F.Paira ? V.Size2D() : FMath::Max(Vel.Size(), VsAgora() * 1.3); }
	Avisar(bLiga ? TEXT("Piloto automático ligado: setas mudam rumo e altitude") : TEXT("Você está no comando"), 3);
}

void AAviao::Copiloto(bool bLiga)
{
	if (!bLiga) return Automatico(false); if (bHangar || Pistas.IsEmpty()) return; const FVector P = GetActorLocation(); int32 M = Pistas.IsValidIndex(Destino) ? Destino : -1; double Dm = 1e30; const double Quer = F.Paira ? 0 : FMath::Max(400., F.Vsf * F.Vsf * .4);
	if (M < 0) for (int32 I = 0; I < Pistas.Num(); I++) { const double D = FVector::Dist2D(P, Pistas[I].Ini); if (D < Dm && Pistas[I].L > Quer) { Dm = D; M = I; } } if (M < 0) return Avisar(TEXT("Nenhuma pista por perto serve para esta aeronave"), 3);
	Caixa->Toca(TEXT("piloto")); Cabo = Asa = Leme = 0; Pil = FPiloto(); Pil.Modo = 2; Pil.Alvo = M; Pil.Fase = bSolo ? 0 : 1; Pil.Rumo = RumoSolo; if (F.Tipo == TEXT("plane") && F.Paira) Pairar(false); bLigado = true; bEstac = false; if (bSolo && Rola < 1 && F.Cat == TEXT("planador")) bGuincho = true;
	Avisar(FString::Printf(TEXT("O copiloto assume: %s"), *Pistas[M].Nome), 3);
}

/** De qual ponta chegar: a que tem caminho livre de morro; empatou, a que pede menos volta. */
void AAviao::EscolherPonta()
{
	const FPista& Q = Pistas[Pil.Alvo]; double Melhor = -1e30; const FVector P = GetActorLocation();
	for (int32 S : { 1, -1 })
	{
		const FVector Di = Q.Dir * S, Th = S > 0 ? Q.Ini : Q.Ini + Q.Dir * Q.L * 100; double Folga = 120; for (double D = 600; D < 9000; D += 150) if (const auto H = Solo(Th - Di * D * 100)) Folga = FMath::Min(Folga, Th.Z / 100 + (D + 300) * Ramp - *H - FMath::Min(60., D * .02));
		const double N = FMath::Min(0., Folga) * 100 + FVector::DotProduct((Th - P).GetSafeNormal2D(), Di) * 20 - FVector::DotProduct(Vento, Di) * 3; if (N > Melhor) { Melhor = N; Pil.Sent = S; }
	}
}

/** Mantém rumo (graus), altitude (m) e velocidade (m/s). */
void AAviao::Guiar(double H, double Rumo, double Alt, double VAlvo, double Lim)
{
	const FVector V = VSolo(); const double Z = GetActorLocation().Z / 100; Leme = 0;
	if (F.Paira)
	{
		const double Yw = GetActorRotation().Yaw, Vf = FVector::DotProduct(V, FRotator(0, Yw, 0).Vector()), Er = Rad(Yw, Rumo), Sobe = FMath::Clamp((Alt - Z) * .25, Altura < 40 ? -2.2 : -7., 8.); Asa = FMath::Abs(Vf) > 25 ? FMath::Clamp(Er * 1.2, -.7, .7) : 0; Leme = FMath::Abs(Vf) > 25 ? 0 : FMath::Clamp(Er * 2, -1., 1.); if (FMath::Abs(Er) > .7) VAlvo = FMath::Min(VAlvo, 20.);
		Motor = .5 + Sobe / (F.Tipo == TEXT("heli") ? 22 : 90); if (F.Tipo == TEXT("heli")) { Cabo = FMath::Clamp((Vf - VAlvo) * .06 - (VAlvo > 5 ? .2 * FMath::Square(VAlvo / F.Vmax) * 5 : 0), -1., .6); } else Cabo = FMath::Clamp((.35 - VAlvo / F.Vmax) / .65 + (Vf - VAlvo) * .02, -1., 1.); return;
	}
	const double Vt = FMath::Max(V.Size(), 10.), Er = Rad(V.Size2D() > 2 ? V.Rotation().Yaw : GetActorRotation().Yaw, Rumo), Rt = FMath::Clamp(FMath::Atan(FMath::Clamp(Er * FMath::Min(.35, 12 / Vt) * Vt / Gr, -1.2, 1.2)), -Lim, Lim), Gama = FMath::Atan2(V.Z, V.Size2D());
	Asa = FMath::Clamp((Rt - Inclinacao()) * 2.5, -1., 1.); if (FMath::Abs(Asa) < .035) Asa = 0;
	double Gt = FMath::Clamp((Alt - Z) * .09 / Vt, -.12, .2); const double Vs1 = VsAgora(); Gt = FMath::Min(Gt, FMath::Max(-.1, (Vel.Size() / FMath::Max(1., Vs1 * FMath::Sqrt(1.225 / Dens(Z))) - 1.2) * .8)); if (F.Cat == TEXT("planador") && !bGuincho) Gt = FMath::Min(Gt, FMath::Clamp((Vel.Size() / Vs1 - 1.6) * .3, -.1, .1)); // sem motor quem dá velocidade é o nariz
	const double Mx = FMath::Min(.6, 1.2 / FMath::Max(1., F.NzMax - 1)); Cabo = FMath::Clamp((Gt - Gama) * Vt * .1, -Mx, Mx); if (FMath::Abs(Cabo) < .035) Cabo = Cabo < 0 ? -.035 : .035;
	if (!bGuincho) { const double Ev = VAlvo - Vel.Size(); Motor = FMath::Clamp(Motor + (Ev * .05 - (Vel.Size() - Pil.VAntes) / FMath::Max(H, .001) * .12) * H, 0., 1.); if (F.Pos && VAlvo < 400) Motor = FMath::Min(Motor, .88); bAero = Ev < -.12 * VAlvo - 5; } Pil.VAntes = Vel.Size();
}

/** Reta final, arredondamento e freada. O robô de teste usa a mesma rotina. Verdadeiro quando parou. */
bool AAviao::Final(double H, const FPista& Q, int32 S)
{
	const FVector P = GetActorLocation(), Di = Q.Dir * S, Rel = (P - (S > 0 ? Q.Ini : Q.Ini + Q.Dir * Q.L * 100)) / 100, V = VSolo(); const double Ao = FVector::DotProduct(Rel, Di), La = FVector::DotProduct(Rel, FVector(-Di.Y, Di.X, 0)); const FRotator R = GetActorRotation(); // La > 0: à direita do eixo
	bTrem = true; if (F.Paira)
	{
		const double D = 300 - Ao; Asa = Leme = 0; Motor = Altura > 40 || D < 40 ? .2 : .5; const double Quer = FMath::Clamp(D * .06, 0., 18.), Vf = FVector::DotProduct(V, FRotator(0, R.Yaw, 0).Vector()); if (!bSolo) { Leme = FMath::Clamp(Rad(R.Yaw, Di.Rotation().Yaw - FMath::RadiansToDegrees(FMath::Clamp(La * .02, -.5, .5))) * 2, -1., 1.); }
		if (F.Tipo == TEXT("hover")) Cabo = FMath::Clamp((.35 - Quer / F.Vmax) / .65 + (Vf - Quer) * .02, -1., 1.); else Cabo = FMath::Clamp((Vf - Quer) * .12, -.6, .6); if (bSolo) { Motor = 0; return Rola == 0; } return false;
	}
	const double Perto = FMath::Max(125., -Ao * .22), Erro = Rad(bSolo || V.Size2D() < 2 ? RumoSolo : V.Rotation().Yaw, Di.Rotation().Yaw) - FMath::Clamp(FMath::Atan(La / Perto), -.5, .5), Rl = Inclinacao(), Gama = FMath::Atan2(V.Z, V.Size2D()); Leme = bSolo ? FMath::Clamp(Erro * 6, -1., 1.) : 0; Asa = bSolo ? 0 : FMath::Clamp((FMath::Clamp(Erro * 2.2, -.4, .4) - Rl) * 2.5, -1., 1.); if (FMath::Abs(Asa) < .035) Asa = 0;
	const double Alvo = FMath::Atan2(P.Z / 100 - Q.Ini.Z / 100 - F.Apoio, FMath::Max(60., 330 - Ao)), Sq = FMath::Max(1., V.Size() * Ramp); double Quer = Altura < Sq * 2.6 && Ao > -900 ? -FMath::Lerp(.008, .05, FMath::Clamp(Altura / (Sq * 2.6), 0., 1.)) : -FMath::Clamp(Alvo + (Alvo - Ramp) * 1.5, .0, .12); if (F.Cat == TEXT("planador") && Altura > Sq * 2.6) Quer = FMath::Min(Quer, FMath::Clamp((Vel.Size() / VsAgora() - 1.6) * .3, -.1, 0.)); // sem motor, nivelar abaixo da rampa só gasta a velocidade
	if (bSolo) { Cabo = Motor = 0; bFreio = true; return Rola == 0; }
	Cabo = FMath::Clamp((Quer - Gama) * V.Size() * .12, -.6, .6); if (FMath::Abs(Cabo) < .035) Cabo = Cabo < 0 ? -.035 : .035; const double Kv = FMath::Max(1.3, FMath::Sqrt((F.CLmax + F.DCL) / (F.CLa * .36))); /* asa em delta: a 1,3 do estol o nariz já passaria dos 20 graus */ Motor = FMath::Clamp(Motor + (VsAgora() * Kv - Vel.Size()) * .06 * H, 0., 1.); if (Altura < Sq * 1.5 && Vel.Size() > VsAgora() * (Kv - .15)) Motor = FMath::Max(0., Motor - .4 * H); /* lento demais o nariz sobe até bater a cauda */ bFreio = F.Cat == TEXT("planador") && (Alvo > .056 || Altura < 8 && Ao > -50); bAero = Vel.Size() > VsAgora() * 1.6; return false;
}

void AAviao::Pilotar(double H)
{
	if (Pil.Modo == 1) { if (Pil.bRota && Pistas.IsValidIndex(Destino)) Pil.Rumo = (Pistas[Destino].Ini - GetActorLocation()).Rotation().Yaw; if (bSolo) return Automatico(false); return Guiar(H, Pil.Rumo, Pil.Alt, Pil.Vel); }
	const FPista& Q = Pistas[Pil.Alvo]; const FVector P = GetActorLocation(); const double Z = P.Z / 100, V = FMath::Max(VSolo().Size(), 5.); bFreio = false; Pil.T += H;
	if (Pil.Fase == 0) // decolagem
	{
		if (!F.Paira) { Flaps = F.TemFlap && Rola < 5 && bSolo ? .25 : Flaps; } if (F.Paira) { Asa = Leme = Cabo = 0; Motor = FMath::Min(1., Motor + H * .45); if (Altura > 25 && !bSolo) { Pil.Fase = 1; bTrem = false; } return; }
		if (bSolo) { Motor = FMath::Min(1., Motor + H * .45); Leme = FMath::Clamp(Rad(RumoSolo, Pil.Rumo) * 6, -1., 1.); Asa = 0; Cabo = Rola > F.VRodar() ? .8 : 0; return; }
		Guiar(H, Pil.Rumo, Z + 200, FMath::Max(F.Vs * 1.6, 25.), .2); Motor = bGuincho ? 1 : F.Pos ? .88 : 1; if (Altura > 15) bTrem = false; if (Altura > (bGuincho ? 340 : FMath::Clamp(F.Vs * 4, 40., 200.))) { Pil.Fase = 1; Flaps = 0; } return;
	}
	if (Pil.Fase == 1 && (Pil.TPonta -= H) < 0) { EscolherPonta(); Pil.TPonta = 20; }
	const FVector Di = Q.Dir * Pil.Sent, Th = Pil.Sent > 0 ? Q.Ini : Q.Ini + Q.Dir * Q.L * 100, Dr(-Di.Y, Di.X, 0), Rel = (P - Th) / 100; const double Longe = -FVector::DotProduct(Rel, Di), La = FVector::DotProduct(Rel, Dr), D = Rel.Size2D(), Elev = Th.Z / 100, Vs1 = F.Vsf, Vap = Vs1 * 1.3;
	if (Pil.Fase == 1)
	{
		// chão mais alto pela frente: nunca passa a menos de 250 m dele
		if ((Pil.TPiso -= H) < 0) { Pil.TPiso = 1; const FVector Fr = VSolo().GetSafeNormal2D(); double M = 0; for (int32 I = 0; I < 14; I++) for (int32 K : { -1, 0, 1 }) if (const auto Hs2 = Solo(P + (Fr * I * FMath::Max(150., V * 5) + FVector(-Fr.Y, Fr.X, 0) * K * (80 + I * V * .8)) * 100)) M = FMath::Max(M, *Hs2); Pil.Piso = M + (F.Paira ? 80 : 250); }
		if (F.Paira)
		{
			const FVector Al = Th + Di * 5000; const double Da = FVector::Dist2D(P, Al) / 100; Flaps = 0; const double Vc = FMath::Min(F.Vmax * .8, FMath::Sqrt(2 * 1.1 * FMath::Max(0., Da - 250)) * .8 + 12), Top = FMath::Max(Da > 1200 ? Pil.Piso : 0, Elev + 30 + FMath::Max(0., Da - 300) * .12); Guiar(H, (Al - P).Rotation().Yaw, FMath::Min(Top, FMath::Max(Pil.Piso, Elev + 600)), Vc); bTrem = Da < 1500;
			if (Da < 450 && Altura < 90) { Pil.Fase = 2; Pil.VAntes = 0; } return;
		}
		const bool bPlan = F.Cat == TEXT("planador"); const double Alto = bPlan ? 140 : FMath::Clamp(Vap * 13, 60., 1100.), Df = bPlan ? 1200 : Alto / Ramp /* sem motor o circuito é curto; sobrou altura, o freio aerodinâmico gasta */, Rt = FMath::Max(250., Vap * Vap * 1.5 / (Gr * .36)); const FVector Iaf = Th - Di * Df * 100; const double Lado = La >= 0 ? 1 : -1, Dia = FVector::Dist2D(P, Iaf) / 100, Rc = Rt * 1.25;
		const FVector Ce = Iaf + Dr * Lado * Rc * 100, Vc3 = Ce - P; const double Dc = Vc3.Size2D() / 100, Bc = Yaw2(FVector2D(Vc3)); double Ru = Bc - Lado * FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Rc / FMath::Max(1., Dc), 0., 1.)) + (Dc < Rc ? (1 - Dc / Rc) * .9 : 0)); if (Dia > FMath::Max(Rt * 6, V * 90)) Ru = (Iaf - P).Rotation().Yaw; // tangente a um arco que termina alinhado
		const double Cz = Elev + Alto + FMath::Clamp((Dia - Rt) * .05, 0., FMath::Min(F.Teto * .3048 * .7, FMath::Max(300., F.Cruzeiro * 25))), Top = FMath::Max(Dia > Rt * 2.5 ? Pil.Piso : 0., Cz), Vq = FMath::Min(FMath::Max(Vap * 1.35, FMath::Min(F.V0 * 1.2, F.Vmax * .85)), FMath::Sqrt(FMath::Square(Vap * 1.35) + 2 * .4 * FMath::Max(0., Dia - Rt * 2)));
		Guiar(H, Ru, Top, Vq, F.Env > 25 ? .46 : .6); if (Vel.Size() < Vap * 1.6 && Dia < Rt * 3 && F.TemFlap && !bPlan) Flaps = .25; else if (Dia > Rt * 4) Flaps = 0; if (!bTrem || Dia > Df) bTrem = F.TremFixo;
		if (Pil.T > Pil.Volta && FMath::Abs(Rad(VSolo().Rotation().Yaw, Di.Rotation().Yaw)) < .5 && FMath::Abs(La) < Rt * .55 && Longe > Df * .35 && Longe < Df * 1.6 + Rt) { Pil.Fase = 2; Avisar(TEXT("Na final"), 2); }
		if (bPlan && Z - Elev < 60 && D > 2500) Avisar(TEXT("Sem altura para chegar à pista"), 1); return;
	}
	if (!bSolo && !F.Paira) // desalinhado perto da pista, ou passou do ponto: sobe e tenta de novo
	{
		if (F.TemFlap && F.Cat != TEXT("planador") && Longe < 6000) Flaps = .75; const bool bRuim = Longe < 900 && Longe > 150 && (FMath::Abs(La) > 45 || Altura > 140) || Longe < -Q.L * .55; if (bRuim && F.Cat != TEXT("planador")) { Pil.Fase = 1; Pil.Volta = Pil.T + 45; Pil.Voltas++; Flaps = .25; bTrem = F.TremFixo; Motor = F.Pos ? .88 : 1; Avisar(TEXT("Arremetendo"), 3); return; }
	}
	if (Final(H, Q, Pil.Sent)) { Pil = FPiloto(); Motor = 0; bFreio = false; bEstac = true; Pousos++; Cabo = Asa = Leme = 0; Avisar(TEXT("Pouso completo. Tab volta ao hangar"), 6); }
}

FString AAviao::Situacao() const
{
	if (Pil.Modo == 2) { const TCHAR* const Fs[] = { TEXT("decolando"), TEXT("a caminho"), TEXT("na final") }; return FString::Printf(TEXT("Copiloto %s: %s"), bSolo && Pil.Fase == 2 ? TEXT("freando") : Fs[Pil.Fase], *Pistas[Pil.Alvo].Nome); }
	if (Pil.Modo == 1) return FString::Printf(TEXT("Piloto automático: %s %03d°, %d %s, %d %s"), Pil.bRota ? TEXT("rota") : TEXT("rumo"), FMath::RoundToInt(FMath::Fmod(Pil.Rumo + 90 + 720, 360.)) % 360, FMath::RoundToInt(bMetrico ? Pil.Alt : Pil.Alt / .3048), bMetrico ? TEXT("m") : TEXT("ft"), FMath::RoundToInt(bMetrico ? Pil.Vel * 3.6 : Pil.Vel / Kn), bMetrico ? TEXT("km/h") : TEXT("kt"));
	return FString();
}

FString AAviao::RotaTexto() const
{
	if (!Pistas.IsValidIndex(Destino)) return FString(); const FVector D = Pistas[Destino].Ini - GetActorLocation(); const double Km = D.Size2D() / 1e5, V = VSolo().Size2D(); FString S = FString::Printf(TEXT("%s   %.0f %s   rumo %03d°"), *Pistas[Destino].Nome, bMetrico ? Km : Km / 1.852, bMetrico ? TEXT("km") : TEXT("NM"), (FMath::RoundToInt(D.Rotation().Yaw) + 90 + 360) % 360);
	if (V > 15) { const int32 Mi = FMath::RoundToInt(Km * 1000 / V / 60); S += Mi < 60 ? FString::Printf(TEXT("   %d min"), Mi) : FString::Printf(TEXT("   %d h %02d min"), Mi / 60, Mi % 60); } return S;
}

void AAviao::Ajustar(int32 Ru, int32 Al, int32 Ve) { if (Ru) { Pil.bRota = false; Pil.Rumo = FMath::GridSnap(Pil.Rumo + Ru * 5, 5.); } const double Pa = bMetrico ? 50 : 30.48; if (Al) Pil.Alt = FMath::Max(50., FMath::GridSnap(Pil.Alt + Al * Pa, Pa)); if (Ve) Pil.Vel = FMath::Clamp(Pil.Vel + Ve * 5 * Kn, F.Paira ? 0 : F.Vs * 1.25, F.Vmax * .95); }

// ---------------------------------------------------------------- desafios
const TArray<FDesafio>& AAviao::Desafios()
{
	static const TArray<FDesafio> L = {
		{ TEXT("primeiro"), TEXT("Primeiro voo"), TEXT("Cessna 172, Rio de Janeiro"), TEXT("O jogo ensina a decolar, curvar e nivelar sobre a Baía de Guanabara."), TEXT("c172"), TEXT("SDU"), 0, 0, 3 },
		{ TEXT("sdu"), TEXT("Ponte aérea"), TEXT("A320neo, Santos Dumont"), TEXT("Pista de 1.300 metros com água nas duas pontas. Pouse suave e freie logo."), TEXT("a320"), TEXT("SDU"), 1, 1, 4 },
		{ TEXT("rio"), TEXT("Anéis do Rio"), TEXT("Extra 300, Copacabana e Cristo"), TEXT("Nove anéis do Pão de Açúcar ao Corcovado. O relógio não para."), TEXT("extra"), TEXT("SDU"), 2, 2, 5 },
		{ TEXT("mach10"), TEXT("Mach 10"), TEXT("Darkstar, 24 km de altura"), TEXT("Você já está a Mach 2,5. Suba aos poucos até 33 km e passe de Mach 10."), TEXT("darkstar"), TEXT("LAS"), 3, 2, 2 },
		{ TEXT("butao"), TEXT("Vale de Paro"), TEXT("King Air 350, Butão"), TEXT("Pista a 2.245 metros de altitude, entre montanhas de 5 mil."), TEXT("kingair"), TEXT("PBH"), 1, 1, 3 },
		{ TEXT("madeira"), TEXT("Vento da Madeira"), TEXT("Embraer E195-E2, Funchal"), TEXT("Vento forte de través numa pista à beira do mar."), TEXT("e195"), TEXT("FNC"), 1, 1, 4 },
		{ TEXT("termicas"), TEXT("Só com o sol"), TEXT("Planador ASK 21, São José dos Campos"), TEXT("Sem motor. Ache as térmicas, gire dentro delas e ganhe 600 metros."), TEXT("ask21"), TEXT("SJK"), 4, 2, 4 },
		{ TEXT("resgate"), TEXT("Pouso de precisão"), TEXT("H125 Esquilo, Lagoa"), TEXT("Leve o helicóptero até o anel no chão e toque dentro dele, quase parado."), TEXT("h125"), TEXT("SDU"), 5, 2, 4 },
		{ TEXT("bagatelle"), TEXT("Os 220 metros"), TEXT("14-Bis, Paris"), TEXT("Repita o voo de Santos Dumont de 1906: 220 metros sem tocar o chão."), TEXT("bis14"), TEXT("LBG"), 6, 0, 5 },
	}; return L;
}

namespace
{
	FVector Lugar(double La, double Lo, double Al) { FVector P = AMundo::DeMerc(FVector2D((Lo + 180) / 360, (1 - FMath::Loge(FMath::Tan(PI / 4 + FMath::DegreesToRadians(La) / 2)) / PI) / 2)); P.Z = Al * 100; return P; }
	FString Relogio(double S) { return FString::Printf(TEXT("%d:%02d"), int32(S) / 60, int32(S) % 60); }
}

void AAviao::Anel(const FVector& P, const FVector& Dir, double Raio)
{
	auto* C = NewObject<UProceduralMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetWorldLocationAndRotation(P, Dir.Rotation()); C->RegisterComponent(); TArray<FVector> V, Nm; TArray<int32> Tr; TArray<FVector2D> U; const double Fi = Raio * .035; constexpr int32 A = 48, B = 8;
	for (int32 I = 0; I <= A; I++) for (int32 K = 0; K <= B; K++) { const double X = 2 * PI * I / A, Y = 2 * PI * K / B; const FVector D(0, FMath::Cos(X), FMath::Sin(X)), M = D * FMath::Cos(Y) + FVector(FMath::Sin(Y), 0, 0); V.Add((D * Raio + M * Fi) * 100); Nm.Add(M); U.Add(FVector2D(0, 0)); if (I < A && K < B) { const int32 P0 = I * (B + 1) + K; Tr.Append({ P0, P0 + 1, P0 + B + 2, P0, P0 + B + 2, P0 + B + 1 }); } }
	C->CreateMeshSection(0, V, Tr, Nm, U, {}, {}, false); auto* M = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiais/M_Brilho.M_Brilho")), C); M->SetVectorParameterValue(TEXT("Cor"), Aneis.Num() ? FLinearColor(1, .62f, .16f) : FLinearColor(.2f, 1, .5f)); C->SetMaterial(0, M); Aneis.Add(C);
}

void AAviao::LimparDesafio() { for (auto& C : Aneis) if (C) C->DestroyComponent(); Aneis.Reset(); if (const TArray<int32> V = Des.Antes; V.Num()) { Combustivel = V[0]; Carga = V[1]; Potencia = V[2]; NivelVento = V[3]; Pista = V[4]; Escolhe(V[5], V[6]); Pesar(); } Des = FEstadoDesafio(); }

void AAviao::Desafiar(int32 I)
{
	const FDesafio& X = Desafios()[I]; LimparDesafio(); const int32 A = Frota.IndexOfByPredicate([&](const FVaga& Y) { return Y.Id == X.Aeronave; }), Pi = Pistas.IndexOfByPredicate([&](const FPista& Q) { return Q.Sigla == X.Pista; }); if (A < 0 || Pi < 0) return Avisar(TEXT("Este desafio não está disponível"), 3);
	const TArray<int32> Antes = { Combustivel, Carga, Potencia, NivelVento, Pista, Visual->Clima, Visual->Hora }; bHangar = false; if (F.Id != X.Aeronave) { Qual = A; Montar(X.Aeronave); } Pista = Pi; Destino = -1; Combustivel = X.Tipo == 1 ? 1 : 2; Carga = 1; Potencia = X.Tipo == 3 ? 3 : 1; Pesar(); Comecar(X.Como); Escolhe(1, X.Hora); NivelVento = X.Pista == TEXT("FNC") ? 2 : X.Tipo == 6 ? 0 : 1; Des.Qual = I; Des.Antes = Antes; Des.Cam0 = ModoCam;
	auto Poe = [&](const FVector& P, double Rumo, double V) { SetActorLocationAndRotation(P, FRotator(0, Rumo, 0)); Vel = FRotator(0, Rumo, 0).Vector() * V; bSolo = false; CamQ = GetActorQuat(); Mundo->Foco = P; Espera = Mundo->NoRio(P) ? 0 : 15; bTrem = F.TremFixo; TremT = bTrem; Flaps = FlapT = 0; };
	if (X.Tipo == 2)
	{
		static const double R[][4] = { { -22.935, -43.158, 190, 45 }, { -22.9625, -43.158, 150, 45 }, { -22.976, -43.178, 130, 42 }, { -22.9885, -43.2, 130, 42 }, { -22.977, -43.222, 190, 42 }, { -22.963, -43.2105, 420, 45 }, { -22.948, -43.199, 640, 50 }, { -22.928, -43.19, 420, 45 }, { -22.9135, -43.172, 170, 42 } };
		TArray<FVector> P; for (const auto& Q : R) P.Add(Lugar(Q[0], Q[1], Q[2])); const FVector S = Lugar(-22.935 + .0225, -43.158, 230); for (int32 K = 0; K < P.Num(); K++) Anel(P[K], (K + 1 < P.Num() ? P[K + 1] - (K ? P[K - 1] : S) : P[K] - P[K - 1]).GetSafeNormal(), R[K][3]); Poe(S, (P[0] - S).Rotation().Yaw, 85); Motor = .8;
	}
	else if (X.Tipo == 3) { FVector P = GetActorLocation(); P.Z = 2400000; Poe(P, -15, 745); Motor = 1; }
	else if (X.Tipo == 4) { const FVector C = Pistas[Pi].Ini + Pistas[Pi].Dir * 80000; FVector P = C; P.Z += 60000; Poe(P, 0, F.V0); for (int32 K = 0; K < 4; K++) Termicas.Add(C + FRotator(0, 40 + K * 95, 0).Vector() * (170000 + K * 60000)); Des.Base = P.Z / 100; }
	else if (X.Tipo == 5) { FVector C = Lugar(-22.9732, -43.2172, 0); C.Z = (Solo(C).Get(2) + .6) * 100; Anel(C, FVector::UpVector, 11); FVector P = C + FVector(150000, -100000, 0); P.Z = 16000; Poe(P, (C - P).Rotation().Yaw, 22); Motor = .5; Des.Alvo = C; }
	Avisar(X.Nome, 3);
}

void AAviao::Terminar(bool bOk, int32 Estrelas, const FString& Porque)
{
	const FDesafio& X = Desafios()[Des.Qual]; Des.bFim = true; Des.Meta = FString::Printf(TEXT("%s   %s   (Backspace repete, Esc abre o menu)"), bOk ? *FString::Printf(TEXT("%d de 3 estrelas"), Estrelas) : TEXT("Não foi desta vez"), *Porque); Caixa->Toca(bOk ? TEXT("vitoria") : TEXT("trem")); if (!bTeste && Estrelas > Notas.FindRef(X.Id)) { Notas.Add(X.Id, Estrelas); Guardar(false); }
}

void AAviao::PassoDesafio(double Dt, const FVector& Antes)
{
	if (Des.Qual < 0 || Des.bFim || Espera > 0) return; const FDesafio& X = Desafios()[Des.Qual]; Des.T += Dt; const FVector P = GetActorLocation(); const double Kt = Vel.Size() / Kn;
	auto Dec1 = [](double V) { return FString::Printf(TEXT("%.1f"), V).Replace(TEXT("."), TEXT(",")); };
	if (X.Tipo == 0)
	{
		const bool Ok[] = { Motor > .95, Rola / Kn > 55 || !bSolo, !bSolo && Altura > 12, !bSolo && Altura > 300, FMath::Abs(Rad(Des.Base, GetActorRotation().Yaw)) > 1.3, Des.Base > 4, ModoCam != Des.Cam0, Pil.Modo == 2 };
		static const TCHAR* const Tx[] = { TEXT("Segure R até a potência chegar a 100%"), TEXT("Alinhe com Q e E. Passe de 55 nós"), TEXT("Puxe S de leve até sair do chão"), TEXT("Suba até 300 metros"), TEXT("Incline com D e vire 90° à direita"), TEXT("Nivele as asas com A e solte: o avião segue reto sozinho"), TEXT("Aperte C para trocar de câmera"), TEXT("Aperte V e veja o copiloto pousar para você") };
		if (Des.Etapa == 5) Des.Base = FMath::Abs(Inclinacao()) < .3 ? Des.Base + Dt : 0; if (Ok[Des.Etapa]) { Des.Etapa++; Caixa->Toca(TEXT("anel")); Des.Base = Des.Etapa == 4 ? GetActorRotation().Yaw : 0; Des.Cam0 = ModoCam; if (Des.Etapa > 7) return Terminar(true, 3, TEXT("Aula completa")); } Des.Meta = FString::Printf(TEXT("%d de 8   %s"), Des.Etapa + 1, Tx[Des.Etapa]);
	}
	else if (X.Tipo == 1)
	{
		const FPista& Q = Pistas[Pista]; const FVector Rel = (P - Q.Ini) / 100; if (!bSolo) { Des.Base = VSolo().Z; const double D = FVector::Dist2D(P, Q.Ini) / 100; Des.Meta = FString::Printf(TEXT("Pouse e pare na pista de %s, a %s km"), *Q.Nome, *Dec1(D / 1000)); Des.bTocou = false; }
		else { if (!Des.bTocou) { Des.bTocou = true; Des.Toque = Rel; } if (Rola < 2) { const double La = FMath::Abs(FVector::DotProduct(Des.Toque, FVector(-Q.Dir.Y, Q.Dir.X, 0))), Ao = FVector::DotProduct(Des.Toque, Q.Dir), Fp = -Des.Base * 196.85; const bool bNa = La < 27 && Ao > -20 && Ao < Q.L; Terminar(bNa, bNa ? 1 + (Fp < 320) + (Fp < 170 && La < 8) : 0, bNa ? FString::Printf(TEXT("Toque a %.0f pés por minuto, a %.0f m do eixo"), Fp, La) : FString(TEXT("O toque foi fora da pista"))); } }
	}
	else if (X.Tipo == 2)
	{
		if (Aneis.IsValidIndex(Des.Etapa))
		{
			const FTransform& Tr = Aneis[Des.Etapa]->GetComponentTransform(); const FVector A = Tr.InverseTransformPosition(Antes), B = Tr.InverseTransformPosition(P); if (A.X * B.X <= 0 && A.X != B.X) { const FVector M = FMath::Lerp(A, B, A.X / (A.X - B.X)); if (M.Size() < 5000) { Aneis[Des.Etapa]->SetVisibility(false); Des.Etapa++; Caixa->Toca(TEXT("anel")); if (Aneis.IsValidIndex(Des.Etapa)) if (auto* Mt = Cast<UMaterialInstanceDynamic>(Aneis[Des.Etapa]->GetMaterial(0))) Mt->SetVectorParameterValue(TEXT("Cor"), FLinearColor(.2f, 1, .5f)); } }
			if (!Aneis.IsValidIndex(Des.Etapa)) return Terminar(true, Des.T < 170 ? 3 : Des.T < 230 ? 2 : 1, FString::Printf(TEXT("Circuito em %s"), *Relogio(Des.T))); Des.Meta = FString::Printf(TEXT("Anel %d de %d   %s"), Des.Etapa + 1, Aneis.Num(), *Relogio(Des.T));
		}
	}
	else if (X.Tipo == 3) { const double Km = P.Z / 1e5; Des.Meta = FString::Printf(TEXT("Mach %s de 10   %s km   %s"), *Dec1(Mach), *Dec1(Km), Mach < 3.4 ? TEXT("acelere nivelado") : Km < FMath::Min(33., 24 + (Mach - 3.4) * 1.7) ? TEXT("suba") : Km > 35.5 ? TEXT("desça um pouco") : TEXT("nivele")); if (Mach >= 10) Terminar(true, Des.T < 330 ? 3 : Des.T < 480 ? 2 : 1, FString::Printf(TEXT("Mach 10 em %s"), *Relogio(Des.T))); }
	else if (X.Tipo == 4)
	{
		Des.Base = FMath::Min(Des.Base, P.Z / 100); const double Ga = P.Z / 100 - Des.Base; const FVector* M = &Termicas[0]; for (const FVector& C : Termicas) if (FVector::Dist2D(C, P) < FVector::Dist2D(*M, P)) M = &C; const double D = FVector::Dist2D(*M, P) / 100, An = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, (*M - P).Rotation().Yaw);
		Des.Meta = FString::Printf(TEXT("Ganho %.0f de 600 m   ar %s m/s   %s"), Ga, *Dec1(Vento.Z), D < 200 ? TEXT("na térmica: gire aqui") : *FString::Printf(TEXT("térmica a %.0f m, %s"), D, FMath::Abs(An) < 20 ? TEXT("à frente") : An > 0 ? TEXT("à direita") : TEXT("à esquerda"))); if (Ga > 600) Terminar(true, Des.T < 480 ? 3 : Des.T < 780 ? 2 : 1, FString::Printf(TEXT("600 metros ganhos em %s"), *Relogio(Des.T))); else if (bSolo && Des.T > 5) Terminar(false, 0, TEXT("Você voltou ao chão antes dos 600 metros"));
	}
	else if (X.Tipo == 5) { const double D = FVector::Dist2D(P, Des.Alvo) / 100; Des.Meta = D > 60 ? FString::Printf(TEXT("Alvo a %.0f m   %.0f m de altura"), D, Altura) : FString(TEXT("Desça devagar com F, dentro do anel")); if (bSolo && Rola < 1.5) { if (D < 14) Terminar(true, D < 4 ? 3 : D < 8 ? 2 : 1, FString::Printf(TEXT("Tocou a %s m do centro"), *Dec1(D))); else Des.Meta = FString::Printf(TEXT("Fora do anel por %.0f m: decole com R e tente de novo"), D - 11); } }
	else { if (bSolo) Des.Base = 0; else Des.Base += VSolo().Size2D() * Dt; Des.Meta = Des.Base > 1 ? FString::Printf(TEXT("No ar há %.0f de 220 m"), Des.Base) : FString(TEXT("Segure R, espere 37 km/h e puxe S de leve")); if (Des.Base > 220) Terminar(true, 3, TEXT("Recorde de 12 de novembro de 1906 repetido")); }
	if (Bateu > 0 && !Des.bFim) Terminar(false, 0, TEXT("Você bateu"));
}

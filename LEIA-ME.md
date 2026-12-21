# Horizonte

Simulador de voo no planeta real: 36 aeronaves, aeroportos do mundo todo, dia e noite de verdade, teclado ou controle.

## Rodar e gerar o instalador

```powershell
npm install
```
```powershell
npm start
```
```powershell
npm run dist
```

O instalador e a versão portátil saem em `release/`. Testes: `npm test`.

## Comandos

Estão no jogo, na aba **Comandos**. Ela mostra teclado ou controle (Xbox, PlayStation, Nintendo) conforme o que você está usando.

## Internet

As imagens de satélite e o relevo são baixados durante o voo e ficam guardados em disco. Sem internet, o jogo usa um mapa de reserva, bem menos detalhado.

## Créditos

- Imagens: Sentinel-2 cloudless – https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data)
- Relevo: Terrain Tiles (Mapzen/Tilezen) na AWS
- Aeroportos: OurAirports, domínio público
- Planeta visto de longe e luzes noturnas: NASA Blue Marble e Black Marble
- Motor gráfico: three.js (MIT)

Projeto de fã, sem vínculo com fabricantes, estúdios ou com a Microsoft. Nomes de aeronaves e de filmes pertencem aos seus donos.

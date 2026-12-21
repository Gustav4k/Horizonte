# Alvo visual do Horizonte

![Alvo aprovado](alvo-visual.png)

Imagem conceitual feita por IA e escolhida pelo usuário em 19/12/2026. Não é captura do jogo.

## O que copiar dela
- **Câmera:** 3ª pessoa, atrás e um pouco acima do avião, inclinado em curva.
- **Avião:** preto fosco, painéis e desgaste visíveis, luz quente do sol na borda das asas.
- **Propulsores:** chama violeta curta, saindo só dos dois bocais.
- **Luz:** sol baixo, nuvens laranja e rosa, névoa clareando os morros distantes.
- **Rio:** Cristo, Pão de Açúcar, enseada com barcos, prédios densos seguindo as ruas, orla curva.
- **Cidade:** janelas e postes começando a acender; mata fechada nos morros.
- **Mar:** faixa dourada do sol e ondas quebrando na areia.

## O que corrigir
- O avião da imagem tem bocais quadrados e asas diferentes. Manter a forma do Darkstar do jogo (`src/fleet.js`).
- O relevo e a posição dos marcos devem vir do mapa real, não da imagem.

## Teste na Unreal (no PC: Ryzen 5 5600XT, RX 7600)
1. Darkstar detalhado, uma pista e céu de pôr do sol, já voando em 3ª pessoa.
2. Rio visto do alto, com relevo, prédios e ruas nos lugares reais.
3. Medir o FPS em 1080p. Meta: 60.
4. Comparar com esta imagem e só então decidir se o resto do jogo migra.

O jogo atual (three.js, versão 1.0.0) continua guardado e funcionando.

## Parado
Ruas e prédios reais do Rio no jogo atual: nada foi baixado do OpenStreetMap ainda (o servidor estava cheio) e nenhum código mudou.

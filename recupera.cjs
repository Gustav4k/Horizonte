// Quanto esperar (ms) antes de reabrir a tela que caiu: 1, 2 e 4 s; na quarta queda em dois minutos, null = parar e avisar.
module.exports = (quedas, agora) => {
  while (quedas.length && agora - quedas[0] > 120000) quedas.shift();
  quedas.push(agora); return quedas.length > 3 ? null : 1000 * 2 ** (quedas.length - 1);
};

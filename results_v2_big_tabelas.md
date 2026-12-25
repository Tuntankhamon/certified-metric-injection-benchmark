# Rodada big: 116 perguntas, 5 bracos

| braco | acerto | IC 95% | erros de SQL | tokens/pergunta | latencia media (s) | chamadas |
|---|---|---|---|---|---|---|
| bare | 59.5% | 50.9 a 68.1 | 10 | 890 | 7.3 | 1.00 |
| certified_sem | 89.7% | 83.6 a 94.8 | 4 | 1939 | 16.6 | 2.00 |
| dail_clean | 89.7% | 83.6 a 94.8 | 1 | 1067 | 12.6 | 1.00 |
| din | 49.1% | 40.5 a 58.6 | 7 | 3453 | 71.7 | 3.00 |
| certified_dail | 86.2% | 79.3 a 92.2 | 0 | 1119 | 13.9 | 1.00 |

## Acerto por estilo

| braco | direct | generic | hardneg | indirect |
|---|---|---|---|---|
| bare | 34.4% (n=32) | 100.0% (n=36) | 50.0% (n=6) | 45.2% (n=42) |
| certified_sem | 100.0% (n=32) | 100.0% (n=36) | 100.0% (n=6) | 71.4% (n=42) |
| dail_clean | 90.6% (n=32) | 100.0% (n=36) | 100.0% (n=6) | 78.6% (n=42) |
| din | 25.0% (n=32) | 88.9% (n=36) | 33.3% (n=6) | 35.7% (n=42) |
| certified_dail | 100.0% (n=32) | 86.1% (n=36) | 66.7% (n=6) | 78.6% (n=42) |

## McNemar exato (com correcao de Holm)

| comparacao | so A acerta | so B acerta | diferenca (p.p.) e IC 95% | p | p Holm |
|---|---|---|---|---|---|
| certified_sem x din | 51 | 4 | +40.5 (+30.2 a +50.9) | 2e-11 | 1.4e-10 |
| certified_sem x bare | 35 | 0 | +30.2 (+22.4 a +38.8) | 5.8e-11 | 3.5e-10 |
| certified_dail x din | 52 | 9 | +37.1 (+25.9 a +48.3) | 1.8e-08 | 9e-08 |
| certified_dail x bare | 38 | 7 | +26.7 (+16.4 a +37.1) | 3.1e-06 | 1.2e-05 |
| certified_dail x certified_sem | 4 | 8 | -3.4 (-9.5 a +2.6) | 0.39 | 1 |
| certified_dail x dail_clean | 7 | 11 | -3.4 (-11.2 a +3.4) | 0.48 | 1 |
| certified_sem x dail_clean | 8 | 8 | +0.0 (-6.9 a +6.9) | 1 | 1 |

## Deteccao da metrica

| braco | detectou alguma | decisao certa (inclui nao detectar quando nao havia metrica) |
|---|---|---|
| certified_sem | 71 | 83 |
| certified_dail | 71 | 83 |

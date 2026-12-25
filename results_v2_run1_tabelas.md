# Rodada run1: 116 perguntas, 9 bracos

| braco | acerto | IC 95% | erros de SQL | tokens/pergunta | latencia media (s) | chamadas |
|---|---|---|---|---|---|---|
| bare | 69.0% | 60.3 a 77.6 | 11 | 391 | 7.8 | 1.00 |
| critique | 69.0% | 60.3 a 77.6 | 11 | 893 | 16.9 | 2.00 |
| certified_kw | 79.3% | 71.6 a 86.2 | 11 | 924 | 16.2 | 2.00 |
| certified_sem | 87.1% | 81.0 a 93.1 | 10 | 934 | 14.7 | 2.00 |
| dail | 92.2% | 87.1 a 96.6 | 2 | 564 | 13.4 | 1.00 |
| din | 67.2% | 58.6 a 75.9 | 3 | 1921 | 75.6 | 3.00 |
| dail_clean | 88.8% | 82.8 a 94.0 | 2 | 565 | 10.7 | 1.00 |
| dail_strict | 79.3% | 71.6 a 86.2 | 4 | 562 | 7.7 | 1.00 |
| certified_dail | 86.2% | 79.3 a 92.2 | 0 | 616 | 11.3 | 1.00 |

## Acerto por estilo

| braco | direct | generic | hardneg | indirect |
|---|---|---|---|---|
| bare | 62.5% (n=32) | 100.0% (n=36) | 50.0% (n=6) | 50.0% (n=42) |
| critique | 65.6% (n=32) | 100.0% (n=36) | 50.0% (n=6) | 47.6% (n=42) |
| certified_kw | 93.8% (n=32) | 100.0% (n=36) | 100.0% (n=6) | 47.6% (n=42) |
| certified_sem | 100.0% (n=32) | 100.0% (n=36) | 100.0% (n=6) | 64.3% (n=42) |
| dail | 100.0% (n=32) | 100.0% (n=36) | 83.3% (n=6) | 81.0% (n=42) |
| din | 59.4% (n=32) | 100.0% (n=36) | 33.3% (n=6) | 50.0% (n=42) |
| dail_clean | 90.6% (n=32) | 100.0% (n=36) | 83.3% (n=6) | 78.6% (n=42) |
| dail_strict | 62.5% (n=32) | 100.0% (n=36) | 83.3% (n=6) | 73.8% (n=42) |
| certified_dail | 100.0% (n=32) | 86.1% (n=36) | 66.7% (n=6) | 78.6% (n=42) |

## McNemar exato (com correcao de Holm)

| comparacao | so A acerta | so B acerta | diferenca (p.p.) e IC 95% | p | p Holm |
|---|---|---|---|---|---|
| certified_sem x critique | 21 | 0 | +18.1 (+11.2 a +25.0) | 9.5e-07 | 2e-05 |
| certified_sem x bare | 22 | 1 | +18.1 (+11.2 a +25.9) | 5.7e-06 | 0.00011 |
| certified_sem x din | 29 | 6 | +19.8 (+10.3 a +29.3) | 0.00012 | 0.0022 |
| certified_dail x din | 30 | 8 | +19.0 (+8.6 a +28.4) | 0.00047 | 0.0085 |
| certified_dail x bare | 28 | 8 | +17.2 (+7.8 a +26.7) | 0.0012 | 0.02 |
| certified_dail x critique | 28 | 8 | +17.2 (+7.8 a +26.7) | 0.0012 | 0.02 |
| certified_kw x dail | 3 | 18 | -12.9 (-20.7 a -6.0) | 0.0015 | 0.022 |
| certified_kw x certified_sem | 0 | 9 | -7.8 (-12.9 a -3.4) | 0.0039 | 0.055 |
| certified_kw x critique | 14 | 2 | +10.3 (+4.3 a +17.2) | 0.0042 | 0.055 |
| certified_kw x bare | 15 | 3 | +10.3 (+3.4 a +17.2) | 0.0075 | 0.09 |
| certified_kw x din | 21 | 7 | +12.1 (+3.4 a +20.7) | 0.013 | 0.14 |
| certified_kw x dail_clean | 5 | 16 | -9.5 (-17.2 a -1.7) | 0.027 | 0.27 |
| certified_dail x dail | 4 | 11 | -6.0 (-12.9 a +0.0) | 0.12 | 1 |
| certified_sem x dail_strict | 18 | 9 | +7.8 (-0.9 a +16.4) | 0.12 | 1 |
| certified_dail x certified_kw | 16 | 8 | +6.9 (-0.9 a +14.7) | 0.15 | 1 |
| certified_dail x dail_strict | 17 | 9 | +6.9 (-1.7 a +15.5) | 0.17 | 1 |
| certified_sem x dail | 5 | 11 | -5.2 (-12.1 a +1.7) | 0.21 | 1 |
| certified_dail x dail_clean | 8 | 11 | -2.6 (-10.3 a +4.3) | 0.65 | 1 |
| certified_sem x dail_clean | 9 | 11 | -1.7 (-9.5 a +6.0) | 0.82 | 1 |
| certified_kw x dail_strict | 13 | 13 | +0.0 (-8.6 a +8.6) | 1 | 1 |
| certified_dail x certified_sem | 7 | 8 | -0.9 (-6.9 a +5.2) | 1 | 1 |

## Deteccao da metrica

| braco | detectou alguma | decisao certa (inclui nao detectar quando nao havia metrica) |
|---|---|---|
| certified_kw | 38 | 66 |
| certified_sem | 71 | 83 |
| certified_dail | 71 | 83 |

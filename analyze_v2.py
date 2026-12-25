# Tabelas da rodada: acerto com IC 95% (bootstrap pareado por pergunta) e McNemar exato. python analyze_v2.py run1
import json, math, random, sys
rows = [json.loads(l) for l in open(f"results_v2_{sys.argv[1]}.jsonl", encoding="utf-8")]
arms = list(dict.fromkeys(r["arm"] for r in rows))
R = {(r["id"], r["arm"]): r for r in rows}
ids = sorted({r["id"] for r in rows})
assert len(R) == len(ids) * len(arms), "rodada incompleta"
rng = random.Random(42)
boot = [[rng.choice(ids) for _ in ids] for _ in range(10000)]
def ci(f):
    v = sorted(sum(f(i) for i in s) / len(s) for s in boot)
    return 100 * v[250], 100 * v[9749]
def mcnemar(a, b):
    x = sum(R[i, a]["correct"] and not R[i, b]["correct"] for i in ids)
    y = sum(R[i, b]["correct"] and not R[i, a]["correct"] for i in ids)
    n = x + y
    return x, y, 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n)
print(f"# Rodada {sys.argv[1]}: {len(ids)} perguntas, {len(arms)} bracos\n")
print("| braco | acerto | IC 95% | erros de SQL | tokens/pergunta | latencia media (s) | chamadas |\n|---|---|---|---|---|---|---|")
for a in arms:
    g = [R[i, a] for i in ids]; n = len(g); lo, hi = ci(lambda i: R[i, a]["correct"])
    print(f"| {a} | {100*sum(r['correct'] for r in g)/n:.1f}% | {lo:.1f} a {hi:.1f} | {sum(bool(r['error']) for r in g)} | {sum(r['pt']+r['ct'] for r in g)/n:.0f} | {sum(r['lat'] for r in g)/n:.1f} | {sum(r['calls'] for r in g)/n:.2f} |")
styles = sorted({R[i, arms[0]]["style"] for i in ids})
print("\n## Acerto por estilo\n\n| braco | " + " | ".join(styles) + " |\n|" + "---|" * (len(styles) + 1))
for a in arms:
    c = []
    for s in styles:
        g = [R[i, a]["correct"] for i in ids if R[i, a]["style"] == s]; c.append(f"{100*sum(g)/len(g):.1f}% (n={len(g)})")
    print(f"| {a} | " + " | ".join(c) + " |")
# Holm sobre os pares contra os dois bracos certificados
pairs = [(c, b) for c in arms if c.startswith("certified") for b in arms if b != c and not (b.startswith("certified") and b < c)]
res = sorted(((mcnemar(a, b), a, b) for a, b in pairs), key=lambda t: t[0][2])
print("\n## McNemar exato (com correcao de Holm)\n\n| comparacao | so A acerta | so B acerta | diferenca (p.p.) e IC 95% | p | p Holm |\n|---|---|---|---|---|---|")
prev = 0
for k, ((x, y, p), a, b) in enumerate(res):
    prev = max(prev, min(1.0, p * (len(res) - k))); lo, hi = ci(lambda i: R[i, a]["correct"] - R[i, b]["correct"])
    print(f"| {a} x {b} | {x} | {y} | {100*(x-y)/len(ids):+.1f} ({lo:+.1f} a {hi:+.1f}) | {p:.2g} | {prev:.2g} |")
det = [a for a in arms if any(R[i, a]["detected"] for i in ids)]
print("\n## Deteccao da metrica\n\n| braco | detectou alguma | decisao certa (inclui nao detectar quando nao havia metrica) |\n|---|---|---|")
for a in det:
    print(f"| {a} | {sum(bool(R[i,a]['detected']) for i in ids)} | {sum(R[i,a]['detected']==R[i,a]['metric'] for i in ids)} |")

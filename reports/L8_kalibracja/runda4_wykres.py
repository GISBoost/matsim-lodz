"""L8 runda 4: słupki %RMSE walidacji dla A (N1+CV, nowe przypięcie), B (nowe tło, 10%), C (25%). Dane: runda4_tabela.json. Użycie: uv run python -W ignore reports/L8_kalibracja/runda4_wykres.py"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = "reports/L8_kalibracja/"
d = json.load(open(R + "runda4_tabela.json", encoding="utf-8"))
keys = ["GPR walidacja, lekkie %RMSE (n=31)", "SMH walidacja, lekkie %RMSE (n=10)", "walidacja ciężkie %RMSE (n=41)",
        "liczniki dopasowania, lekkie %RMSE (n=83)", "tab. 3, p75 przekrojów %RMSE", "mapa 2018 %RMSE (n=2910)"]
lab = ["GPR walid.\n(31)", "SMH walid.\n(10)", "ciężkie walid.\n(41)", "lekkie dopasow.\n(83)", "tab. 3 p75", "mapa 2018"]
cols = [("A_s4711", "#8aa4c8"), ("A_s1", "#5b7aa8"), ("B_s4711", "#f0a35e"), ("B_s1", "#c47a2c"), ("C25_s4711", "#6fd08c")]
names = {"A_s4711": "A N1+CV, s4711", "A_s1": "A, s1", "B_s4711": "B nowe tło 10%, s4711", "B_s1": "B, s1", "C25_s4711": "C nowe tło 25%, s4711"}
plt.style.use("dark_background")
fig, ax = plt.subplots(figsize=(12, 6.6), facecolor="#14161a")
ax.set_facecolor("#14161a")
x, w = np.arange(len(keys)), 0.16
for i, (c, col) in enumerate(cols):
    v = [d[c][k] for k in keys]
    b = ax.bar(x + (i - 2) * w, v, w, color=col, label=names[c])
    for r, y in zip(b, v):
        ax.text(r.get_x() + r.get_width() / 2, y + 0.6, f"{y:.1f}", ha="center", fontsize=7, color="#ddd")
ax.set_xticks(x, lab)
ax.set_ylabel("%RMSE wg FHWA [%] (mniej = lepiej)")
ax.set_title("L8 runda 4: walidacja, efekt tła (A→B) i próbki (B→C)", color="w")
ax.legend(frameon=False, fontsize=8, ncol=2)
ax.grid(axis="y", alpha=.2)
fig.text(0.01, 0.01, "Jak czytać: słupki = %RMSE (RMSE/średnia pomiaru), niżej = lepiej. Pary jasny/ciemny = seedy 4711/1. A: istniejące runy N1+CV z nowym przypięciem liczników; "
         "B: tło przeliczone po audycie;\nC: to samo tło, próbka 25%. Rozrzut seedów w A i B: 0,1–1,2 pp (SMH n=10 do 2 pp). Źródło: runda4_tabela.json; skrypt: reports/L8_kalibracja/runda4_wykres.py.",
         fontsize=7.5, color="#aaa", va="bottom")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(R + "runda4_wykres.png", dpi=130)

// Repeat the first two deterministic orderings in online-gradient-descent.ipynb.
// A decision pays its cost before the update. The comparator is fixed on each prefix.
(() => {
  const figure = document.getElementById("routing");
  const slider = figure.querySelector("input");
  const marker = figure.querySelector("#marker");
  const toX = t => 52 + 356 * t / 400;
  const toY = regret => 40 - 0.9 * regret;

  function simulate(freeA) {
    let share = 0.5, paid = 0, costA = 0;
    const curve = [0];
    for (let t = 1; t <= 400; t++) {
      const a = freeA(t) ? 0 : 1;
      const b = 1 - a;
      paid += a * share + b * (1 - share);
      costA += a;
      curve.push(paid - Math.min(costA, t - costA));
      share = Math.min(1, Math.max(0, share - (a - b) / Math.sqrt(t)));
    }
    return curve;
  }

  const orders = {
    paired: simulate(t => t % 2 === 1 || t > 320),
    clustered: simulate(t => t <= 240)
  };
  for (const [name, values] of Object.entries(orders)) {
    const points = values.map((v, t) => toX(t) + " " + toY(v));
    figure.querySelector("#path-" + name).setAttribute("d", "M" + points.join(" L"));
  }

  function showRound() {
    const t = Number(slider.value);
    marker.setAttribute("transform", "translate(" + toX(t) + " 0)");
    for (const [name, values] of Object.entries(orders)) {
      const v = values[t];
      figure.querySelector("#point-" + name).setAttribute("cy", toY(v));
      figure.querySelector("#value-" + name).textContent =
        (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(2);
    }
    figure.querySelector("output").value = t;
    slider.setAttribute("aria-valuetext",
      "Round " + t + ". Paired regret " + orders.paired[t].toFixed(2) +
      ". Clustered regret " + orders.clustered[t].toFixed(2) + ".");
  }
  slider.addEventListener("input", showRound);
  showRound();
  marker.removeAttribute("visibility");
  slider.parentElement.hidden = false;
})();

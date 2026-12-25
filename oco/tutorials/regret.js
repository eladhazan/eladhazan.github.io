// The same experiment as blocked_costs() in online-gradient-descent.ipynb.
(() => {
  const figure = document.getElementById("routing");
  const slider = figure.querySelector("#block-length");
  if (!slider) return; // A cached copy of the old tutorial has a different control.
  const buttons = figure.querySelectorAll("[data-block]");
  const units = 80; // One unit supplies three cheap A rounds and two cheap B rounds.
  const toX = t => 52 + 356 * t / (5 * units);
  const toY = regret => 45 - 0.94 * regret;
  function line(values) {
    return "M" + values.map((v, t) => toX(t).toFixed(2) + " " + toY(v).toFixed(3)).join(" L");
  }

  function regrets(length) {
    let x = 0.5, paid = 0, costA = 0, t = 0;
    const curve = [0];
    for (let left = units; left > 0; left -= length) {
      const size = Math.min(length, left);
      for (let i = 0; i < 5 * size; ++i) {
        const a = i < 3 * size ? 0 : 1;
        const b = 1 - a;
        t++;
        // Pay before updating. The fixed comparator is optimized on this prefix.
        paid += x * a + (1 - x) * b;
        costA += a;
        curve.push(paid - Math.min(costA, t - costA));
        x = Math.max(0, Math.min(1, x - (a - b) / Math.sqrt(t)));
      }
    }
    return curve;
  }

  function redraw() {
    const length = Number(slider.value);
    const curve = regrets(length);
    const last = curve[curve.length - 1];
    const score = (last < 0 ? "−" : "+") + Math.abs(last).toFixed(2);
    figure.querySelector("#path-regret").setAttribute("d", line(curve));
    figure.querySelector("#endpoint").setAttribute("cy", toY(last));
    figure.querySelector("#value-regret").textContent = score;
    figure.querySelector("output").value = length;
    const pattern = "A is free for " + 3 * length + " rounds, then B for " + 2 * length + ".";
    const desc = pattern + " Final regret " + last.toFixed(2) + ". The upper bound is 30.";
    figure.querySelector("#pattern").textContent = pattern;
    figure.querySelector("#plot-desc").textContent = desc;
    slider.setAttribute("aria-valuetext", "Block length " + length + ". " + desc);
    for (const button of buttons) {
      button.setAttribute("aria-pressed", button.dataset.block === slider.value);
    }
  }

  const bound = Array.from({length: 5 * units + 1}, (_, t) => 1.5 * Math.sqrt(t));
  figure.querySelector("#path-bound").setAttribute("d", line(bound));
  slider.addEventListener("input", redraw);
  for (const button of buttons) {
    button.addEventListener("click", () => {
      slider.value = button.dataset.block;
      redraw();
    });
  }
  redraw();
  figure.querySelector(".controls").hidden = false;
})();

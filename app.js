const el = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });

fetch("data.json", { cache: "no-store" })
  .then(r => { if (!r.ok) throw new Error(); return r.json(); })
  .then(d => {
    const date = s => new Date(s).toLocaleString("fr-FR", { dateStyle: "medium", timeStyle: "short" });
    info.textContent = [`Mis à jour le ${date(d.updated)}.`, ...d.errors].join(" ");
    for (const p of d.picks) {
      const li = el("li", "");
      li.append(el("b", `Victoire : ${p.pick}`), el("strong", `${Math.round(p.prob)} %`),
                el("span", `${p.sport}, ${p.match}, ${date(p.date)}`));
      picks.append(li);
    }
    if (!d.picks.length) picks.append(el("li", "Aucun match exploitable dans les 48 h."));
    document.getElementById("history").textContent = Object.entries(d.history)
      .map(([s, h]) => h.tested ? `${s} : ${h.won} réussis sur ${h.tested} favoris nets cette saison.`
                                : `${s} : pas encore assez de matchs testés.`).join(" ");
  })
  .catch(() => { info.textContent = "data.json introuvable. Lancez d'abord : python update.py"; });
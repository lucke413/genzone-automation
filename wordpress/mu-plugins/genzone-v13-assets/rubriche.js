/* GENZONE v13: entirely local interactions — no analytics, remote calls or accounts. */
(function() {
  "use strict";
  const ready = () => {
    document.querySelectorAll(".gz13-quiz-form").forEach(form => {
      if (form.dataset.ready) return;
      form.dataset.ready = "1";
      form.addEventListener("submit", event => {
        event.preventDefault();
        const answers = Array.from(form.querySelectorAll("fieldset")).map(field =>
          field.querySelector("input[type=radio]:checked"));
        if (answers.some(x => !x)) {
          const first = form.querySelector("fieldset input[type=radio]");
          if (first) first.focus();
          return;
        }
        const scores = [0,0,0];
        answers.forEach(input => {
          const i = Number(input.value);
          if (Number.isInteger(i) && i>=0 && i<3) scores[i] += 1;
        });
        const winner = scores.indexOf(Math.max(...scores));
        let data = [];
        try { data = JSON.parse(form.dataset.results); } catch(e) { return; }
        const result = form.querySelector(".gz13-result");
        if (!result || typeof data[winner] !== "string") return;
        result.textContent = "";
        const title = document.createElement("h3");
        title.textContent = "La tua vibe GENZONE ✦";
        const p = document.createElement("p");
        p.textContent = data[winner];
        result.append(title,p);
        result.hidden = false;
        result.scrollIntoView({behavior:"auto",block:"nearest"});
      });
    });

    document.querySelectorAll(".gz13-astro-form").forEach(panel => {
      if (panel.dataset.ready) return;
      panel.dataset.ready = "1";
      panel.querySelector(".gz13-astro-go")?.addEventListener("click", () => {
        let signs,focus;
        try {
          signs = JSON.parse(panel.dataset.signs);
          focus = JSON.parse(panel.dataset.focus);
        } catch(e) { return; }
        const sign = panel.querySelector("[name=sign]")?.value;
        const topic = panel.querySelector("[name=focus]")?.value;
        if (!Object.prototype.hasOwnProperty.call(signs,sign) ||
            !Object.prototype.hasOwnProperty.call(focus,topic)) return;
        const result = panel.querySelector(".gz13-result");
        if (!result) return;
        result.textContent = "";
        const title=document.createElement("h3");
        title.textContent = sign+" ✧ "+topic;
        const desc=document.createElement("p");
        desc.textContent = signs[sign]+" "+focus[topic];
        result.append(title,desc);
        result.hidden=false;
      });
    });

    document.querySelectorAll(".gz13-compleanni").forEach(section => {
      if (section.dataset.ready) return;
      section.dataset.ready = "1";
      const search = section.querySelector('input[name="search"]');
      const day = section.querySelector('input[name="day"]');
      const items = Array.from(section.querySelectorAll(".gz13-birthday"));
      const empty = section.querySelector(".gz13-birthday-empty");
      if (!search || !day || !empty) return;
      const refresh = () => {
        const query = search.value.trim().toLocaleLowerCase("it-IT");
        const date = (day.value||"").slice(5);
        let visible=0;
        items.forEach(item => {
          const match = query ? (item.dataset.name || "").includes(query)
                              : (item.dataset.date === date);
          item.hidden = !match;
          if (match) visible++;
        });
        empty.hidden = visible>0;
      };
      search.addEventListener("input",refresh);
      day.addEventListener("change",refresh);
      refresh();
    });
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded",ready,{once:true});
  } else {
    ready();
  }
})();
